"""Part 5: bounded dedup -> durable Silver -> independent window queries.

Do not chain deduplication state and window aggregation state into one query.
Keep --run unchanged on recovery. A new checkpoint is a new query, not recovery.
"""
import argparse
from platform_common import *


def locations(run):
    return (ROOT + '/silver/orders_clean/' + run,
            ROOT + '/checkpoints/part5/' + run,
            ROOT + '/gold/kpi_city_10min/' + run)


def start_silver(spark, run, bounded=True):
    silver, checkpoints, _ = locations(run)
    frame = valid(parsed(kafka_source(spark))).withWatermark('event_time', '10 minutes')
    # The assignment API is available for comparison. Without event_time in the
    # key, legacy dropDuplicates cannot evict keys by watermark in Spark 3.5.
    frame = (frame.dropDuplicatesWithinWatermark(['order_id', 'status']) if bounded
             else frame.dropDuplicates(['order_id', 'status']))
    ref = reference(spark).select('restaurant_id', F.col('city').alias('restaurant_city'),
                                  F.col('name').alias('restaurant_name'), 'category')
    enriched = (frame.join(F.broadcast(ref), 'restaurant_id', 'left')
        .withColumn('distance_band', distance_band())
        .withColumn('date', F.to_date('event_time')))
    enriched.explain(True)
    return (enriched.writeStream.format('parquet').outputMode('append')
        .partitionBy('city', 'date').option('path', silver)
        .option('checkpointLocation', checkpoints + '/silver')
        .queryName('silver_' + run).trigger(processingTime='10 seconds').start())


def start_windows(spark, run):
    silver, checkpoints, gold = locations(run)
    schema = spark.read.parquet(silver).schema
    events = spark.readStream.schema(schema).parquet(silver).withWatermark('event_time', '10 minutes')
    revenue = F.sum(F.when(F.col('status') == 'DELIVERED', F.col('amount_mad')).otherwise(0)).alias('revenue_mad')
    tumbling = events.groupBy(F.window('event_time', '10 minutes'), 'city').agg(F.count('*').alias('orders'), revenue)
    sliding = (events.groupBy(F.window('event_time', '10 minutes', '5 minutes'), 'city')
        .agg(F.count('*').alias('orders'), F.sum(F.when(F.col('status') == 'CANCELLED', 1).otherwise(0)).alias('cancelled'))
        .withColumn('cancellation_rate', F.col('cancelled') / F.col('orders')))
    sessions = (events.groupBy(F.session_window('event_time', '5 minutes').alias('session'), 'courier_id')
        .agg(F.count('*').alias('events'))
        .withColumn('duration_seconds', F.col('session.end').cast('long') - F.col('session.start').cast('long')))
    queries = []
    try:
        queries.append(tumbling.writeStream.format('delta').outputMode('append')
            .option('path', gold).option('checkpointLocation', checkpoints + '/tumbling')
            .queryName('gold_' + run).trigger(processingTime='10 seconds').start())
        for name, df in [('sliding', sliding), ('sessions', sessions)]:
            # File sinks preserve results after the console UI disappears.
            queries.append(df.writeStream.format('parquet').outputMode('append')
                .option('path', ROOT + '/gold/' + name + '/' + run)
                .option('checkpointLocation', checkpoints + '/' + name)
                .queryName(name + '_' + run).trigger(processingTime='10 seconds').start())
        return queries
    except BaseException:
        for q in queries:
            q.stop()
        raise


def run(args):
    spark = session('SaaS_Part5_' + args.phase, kafka=True, delta=True)
    queries = []
    silver, checkpoints, gold = locations(args.run)
    try:
        queries = ([start_silver(spark, args.run, not args.legacy_dedup)] if args.phase == 'silver'
                   else start_windows(spark, args.run))
        save_json('part5_' + args.run + '_' + args.phase + '_queries.json',
                  [{'id': str(q.id), 'runId': str(q.runId), 'name': q.name} for q in queries])
        monitor(queries, args.seconds, 'part5_' + args.run + '_' + args.phase)
        if args.phase == 'windows' or args.drain:
            # Silver is finite during this experiment; finish all pending files
            # and watermark-only batches before asserting Gold results.
            for q in queries:
                q.processAllAvailable()
            monitor(queries, 2, 'part5_' + args.run + '_' + args.phase)
    finally:
        for q in queries:
            q.stop()
        save_json('part5_' + args.run + '_' + args.phase + '_objects.json', objects(spark, checkpoints))
        save_json('part5_' + args.run + '_' + args.phase + '_checkpoint_contents.json', checkpoint_contents(spark, checkpoints))
        if objects(spark, silver):
            batch = spark.read.parquet(silver)
            counts = {'rows': batch.count(), 'unique_order_status': batch.select('order_id', 'status').distinct().count(),
                      'unmatched': batch.filter(F.col('restaurant_name').isNull()).count(),
                      'city_mismatch': batch.filter(F.col('city') != F.col('restaurant_city')).count()}
            save_json('part5_' + args.run + '_' + args.phase + '_counts.json', counts)
            print('SILVER COUNTS', counts, flush=True)
            assert counts['rows'] == counts['unique_order_status']
            assert counts['unmatched'] == counts['city_mismatch'] == 0
        if args.phase == 'windows':
            result = spark.read.format('delta').load(gold)
            assert result.count() > 0, 'No finalized Gold windows; inspect event-time watermark progress'
            result.show(100, truncate=False)
            history = spark.sql(f"DESCRIBE HISTORY delta.`{gold}`")
            history.show(truncate=False)
            save_json('part5_' + args.run + '_delta_history.json', [r.asDict(recursive=True) for r in history.collect()])
            save_json('part5_' + args.run + '_gold_rows.json', [r.asDict(recursive=True) for r in result.collect()])
            for name in ('sliding', 'sessions'):
                df = spark.read.parquet(ROOT + '/gold/' + name + '/' + args.run)
                df.show(100, truncate=False)
                save_json('part5_' + args.run + '_' + name + '_rows.json', [r.asDict(recursive=True) for r in df.collect()])
        if args.legacy_dedup and args.run.endswith('_legacy'):
            original_run = args.run.removesuffix('_legacy')
            kafka_batch = (spark.read.format('kafka').option('kafka.bootstrap.servers', 'kafka:29092')
                .option('subscribe', 'orders').option('startingOffsets', 'earliest').option('endingOffsets', 'latest').load())
            late = (parsed(kafka_batch).filter(F.col('order_id').startswith(original_run + '_producer_recovery_backlog-ORD-'))
                .withColumn('lateness_seconds', F.col('kafka_timestamp').cast('long') - F.col('event_time').cast('long'))
                .filter(F.col('lateness_seconds').between(899, 901)))
            production_keys = spark.read.parquet(locations(original_run)[0]).select('order_id', 'status').withColumn('present_in_silver', F.lit(True))
            duplicate_id = original_run + '_current_anchor'
            duplicate_raw = parsed(kafka_batch).filter(F.col('order_id') == duplicate_id).count()
            duplicate_clean = production_keys.filter(F.col('order_id') == duplicate_id).count()
            assert duplicate_raw >= 2 and duplicate_clean == 1
            save_json('dedup_fixture_validation.json', {'order_id': duplicate_id, 'raw_occurrences': duplicate_raw, 'silver_occurrences': duplicate_clean})
            examples = (late.join(production_keys, ['order_id', 'status'], 'left')
                .fillna(False, subset=['present_in_silver'])
                .select('order_id', 'event_time', 'kafka_timestamp', 'lateness_seconds', 'present_in_silver')
                .limit(5).collect())
            assert examples and all(not r['present_in_silver'] for r in examples), examples
            save_json('late_15min_examples.json', [r.asDict() for r in examples])
            print('ACTUAL 15-MINUTE-LATE EXAMPLES', examples, flush=True)
            verify_finalized_gold(spark, original_run)
        snapshot(spark, 'part5_' + args.run + '_' + args.phase + '_ui.json')
        spark.stop()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--phase', choices=['silver', 'windows'], required=True)
    p.add_argument('--seconds', type=int, default=90)
    p.add_argument('--run', default='demo')
    p.add_argument('--legacy-dedup', action='store_true')
    p.add_argument('--drain', action='store_true', help='Finish pending input before stopping; use with a finite/stopped producer')
    run(p.parse_args())
