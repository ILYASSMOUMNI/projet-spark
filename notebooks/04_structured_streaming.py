"""Part 4: separate checkpoints for raw console, Bronze and complete city/status counts."""
import argparse
from platform_common import *


def run(seconds=90, run='demo', drain=False):
    spark = session('SaaS_Part4_Streaming', kafka=True)
    raw = kafka_source(spark)
    events = parsed(raw)
    checkpoints = ROOT + '/checkpoints/part4/' + run
    queries = []
    try:
        queries.append(raw.select(F.col('value').cast('string').alias('value'), 'topic', 'partition', 'offset', 'timestamp')
            .writeStream.format('console').outputMode('append').option('truncate', False)
            .option('numRows', 5).option('checkpointLocation', checkpoints + '/console')
            .queryName('raw_console').trigger(processingTime='10 seconds').start())
        queries.append(raw.select(F.col('value').cast('string').alias('value'), 'topic', 'partition', 'offset', 'timestamp')
            .writeStream.format('json').outputMode('append')
            .option('path', ROOT + '/bronze/orders_raw/' + run)
            .option('checkpointLocation', checkpoints + '/bronze')
            .queryName('bronze').trigger(processingTime='10 seconds').start())
        queries.append(valid(events).withWatermark('event_time', '10 minutes')
            .groupBy('city', 'status').count().writeStream.format('console')
            .outputMode('complete').option('numRows', 30)
            .option('checkpointLocation', checkpoints + '/city_status')
            .queryName('city_status').trigger(processingTime='10 seconds').start())
        monitor(queries, seconds, 'part4_' + run)
        if drain:
            for q in queries:
                q.processAllAvailable()
            monitor(queries, 2, 'part4_' + run)
    finally:
        for q in queries:
            q.stop()
        save_json('part4_' + run + '_objects.json', objects(spark, ROOT + '/bronze/orders_raw/' + run))
        snapshot(spark, 'part4_' + run + '_ui.json')
        spark.stop()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--seconds', type=int, default=90)
    p.add_argument('--run', default='demo')
    p.add_argument('--drain', action='store_true', help='Finish finite/stopped producer input before shutdown')
    a = p.parse_args()
    run(a.seconds, a.run, a.drain)
