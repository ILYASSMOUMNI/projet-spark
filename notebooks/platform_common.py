"""Shared typed input, resource limits, MinIO and evidence for Parts 4-6."""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
# This image bundles PySpark under SPARK_HOME rather than as a pip distribution.
spark_home = Path(os.getenv('SPARK_HOME', '/usr/local/spark'))
sys.path.insert(0, str(spark_home / 'python'))
sys.path.extend(str(p) for p in (spark_home / 'python/lib').glob('py4j-*-src.zip'))
from pyspark import SparkContext
from pyspark.sql import SparkSession, functions as F, types as T
from cluster_guard import check_resources

ROOT = os.getenv('LAKE_ROOT', 's3a://lake').rstrip('/')
EVIDENCE = Path(os.getenv('EVIDENCE_DIR', '/home/jovyan/work/executed'))
EVIDENCE.mkdir(parents=True, exist_ok=True)

ORDER_SCHEMA = T.StructType([
    T.StructField(k, typ, True) for k, typ in [
        ('order_id', T.StringType()), ('restaurant_id', T.StringType()),
        ('customer_id', T.StringType()), ('city', T.StringType()),
        ('status', T.StringType()), ('amount_mad', T.DoubleType()),
        ('items_count', T.IntegerType()), ('distance_km', T.DoubleType()),
        ('courier_id', T.StringType()), ('event_time', T.TimestampType())]])
RESTAURANT_SCHEMA = T.StructType([
    T.StructField(k, typ, True) for k, typ in [
        ('restaurant_id', T.StringType()), ('name', T.StringType()),
        ('city', T.StringType()), ('category', T.StringType()),
        ('latitude', T.DoubleType()), ('longitude', T.DoubleType())]])


def session(name, kafka=False, delta=False, graph=False):
    if SparkContext._active_spark_context is not None:
        raise RuntimeError('Use a fresh process/kernel for this application')
    check_resources()
    packages = ['org.apache.hadoop:hadoop-aws:3.3.4']
    if kafka:
        packages.append('org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3')
    if delta:
        packages.append('io.delta:delta-spark_2.12:3.3.0')
    if graph:
        packages.append('io.graphframes:graphframes-spark3_2.12:0.9.3')
    os.environ['PYSPARK_PYTHON'] = '/opt/python311/bin/python3.11'
    logs = Path('/home/jovyan/work/spark-events')
    logs.mkdir(exist_ok=True)
    builder = (SparkSession.builder.master('spark://spark-master:7077').appName(name)
        .config('spark.jars.packages', ','.join(packages))
        .config('spark.driver.host', 'jupyter').config('spark.driver.bindAddress', '0.0.0.0')
        .config('spark.pyspark.python', os.environ['PYSPARK_PYTHON'])
        .config('spark.executorEnv.PYSPARK_PYTHON', os.environ['PYSPARK_PYTHON'])
        .config('spark.cores.max', '2').config('spark.executor.cores', '2')
        .config('spark.executor.memory', '1g').config('spark.sql.shuffle.partitions', '2')
        .config('spark.sql.session.timeZone', 'UTC')
        .config('spark.eventLog.enabled', 'true').config('spark.eventLog.dir', logs.as_uri())
        .config('spark.redaction.regex', '(?i)secret|password|token|access[.]?key'))
    if delta:
        builder = (builder.config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
            .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
            .config('spark.delta.logStore.class', 'org.apache.spark.sql.delta.storage.S3SingleDriverLogStore')
            .config('spark.databricks.delta.snapshotPartitions', '2'))
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel('WARN')
    conf = spark.sparkContext._jsc.hadoopConfiguration()
    user = os.getenv('MINIO_ACCESS_KEY') or os.environ['MINIO_ROOT_USER']
    secret = os.getenv('MINIO_SECRET_KEY') or os.environ['MINIO_ROOT_PASSWORD']
    for key, value in {
        'fs.s3a.endpoint': 'http://minio:9000', 'fs.s3a.access.key': user,
        'fs.s3a.secret.key': secret, 'fs.s3a.path.style.access': 'true',
        'fs.s3a.connection.ssl.enabled': 'false',
        'fs.s3a.aws.credentials.provider': 'org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider'
    }.items():
        conf.set(key, value)
    print('APPLICATION', spark.sparkContext.applicationId, spark.version, flush=True)
    return spark


def reference(spark):
    return spark.read.schema(RESTAURANT_SCHEMA).option('multiLine', True).json(
        ROOT + '/bronze/reference/restaurants.json')


def distance_band():
    return (F.when(F.col('distance_km').isNull(), F.lit(None).cast('string'))
        .when(F.col('distance_km') < 2, 'court')
        .when(F.col('distance_km') <= 5, 'moyen').otherwise('long'))


def kafka_source(spark, starting='earliest'):
    raw = (spark.readStream.format('kafka')
        .option('kafka.bootstrap.servers', os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092'))
        .option('subscribe', os.getenv('KAFKA_TOPIC', 'orders'))
        .option('startingOffsets', starting).option('failOnDataLoss', 'true')
        .option('maxOffsetsPerTrigger', '1000').load())
    prefix = os.getenv('ORDER_PREFIX')
    if prefix:
        raw = raw.filter(F.get_json_object(F.col('value').cast('string'), '$.order_id').startswith(prefix))
    return raw


def parsed(raw):
    return raw.select(F.from_json(F.col('value').cast('string'), ORDER_SCHEMA).alias('event'),
        'topic', 'partition', 'offset', F.col('timestamp').alias('kafka_timestamp')).select('event.*', 'topic', 'partition', 'offset', 'kafka_timestamp')


def valid(frame):
    return frame.filter(F.col('order_id').isNotNull() & F.col('event_time').isNotNull()
        & F.col('restaurant_id').isNotNull() & F.col('city').isNotNull()
        & F.col('amount_mad').isNotNull() & (~F.isnan('amount_mad'))
        & (F.col('amount_mad') >= 0)
        & F.col('status').isin('CREATED', 'PICKED_UP', 'DELIVERED', 'CANCELLED'))


def save_json(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, indent=2, default=str))


def snapshot(spark, name):
    sc = spark.sparkContext
    base = sc.uiWebUrl + '/api/v1/applications/' + sc.applicationId + '/'
    value = {key: json.load(urllib.request.urlopen(base + key, timeout=30))
             for key in ('jobs', 'stages', 'executors')}
    value['application_id'] = sc.applicationId
    save_json(name, value)


def monitor(queries, seconds, name):
    seen = set()
    deadline = time.monotonic() + seconds
    with (EVIDENCE / (name + '_progress.jsonl')).open('a') as log:
        while time.monotonic() < deadline:
            for q in queries:
                if q.exception() is not None:
                    raise q.exception()
                for p in q.recentProgress:
                    key = (p['runId'], p['batchId'])
                    if key not in seen:
                        seen.add(key)
                        log.write(json.dumps(p, default=str) + '\n')
                        log.flush()
                        print('MICROBATCH', q.name, p['batchId'], p['numInputRows'], p.get('eventTime'), flush=True)
            time.sleep(2)


def objects(spark, prefix):
    path = spark._jvm.org.apache.hadoop.fs.Path(prefix)
    fs = path.getFileSystem(spark.sparkContext._jsc.hadoopConfiguration())
    if not fs.exists(path):
        return []
    it = fs.listFiles(path, True)
    result = []
    while it.hasNext():
        item = it.next()
        result.append({'path': item.getPath().toString(), 'bytes': item.getLen()})
    return result


def checkpoint_contents(spark, prefix):
    result = {}
    for item in objects(spark, prefix):
        uri = item['path']
        # Preserve Spark checkpoint offset/commit records, not serialized state.
        if '/offsets/' not in uri and '/commits/' not in uri:
            continue
        if uri.rsplit('/', 1)[-1].isdigit():
            path = spark._jvm.org.apache.hadoop.fs.Path(uri)
            fs = path.getFileSystem(spark.sparkContext._jsc.hadoopConfiguration())
            reader = spark._jvm.java.io.BufferedReader(spark._jvm.java.io.InputStreamReader(fs.open(path), 'UTF-8'))
            try:
                lines = []
                while True:
                    line = reader.readLine()
                    if line is None:
                        break
                    lines.append(line)
                result[uri] = '\n'.join(lines)
            finally:
                reader.close()
    return result


def verify_finalized_gold(spark, run):
    progress = [json.loads(line) for line in (EVIDENCE / ('part5_' + run + '_windows_progress.jsonl')).read_text().splitlines()]
    watermark = max(p['eventTime']['watermark'] for p in progress
                    if p.get('name') == 'gold_' + run and 'watermark' in p.get('eventTime', {}))
    silver = spark.read.parquet(ROOT + '/silver/orders_clean/' + run)
    gold = spark.read.format('delta').load(ROOT + '/gold/kpi_city_10min/' + run)
    expected = (silver.groupBy(F.window('event_time', '10 minutes'), 'city')
        .agg(F.count('*').alias('orders'), F.sum(F.when(F.col('status') == 'DELIVERED', F.col('amount_mad')).otherwise(0)).alias('revenue_mad'))
        .filter(F.col('window.end') <= F.to_timestamp(F.lit(watermark))))
    bad = (expected.alias('e').join(gold.alias('g'), ['window', 'city'], 'full')
        .filter(F.col('e.orders').isNull() | F.col('g.orders').isNull()
                | (F.col('e.orders') != F.col('g.orders'))
                | (F.abs(F.col('e.revenue_mad') - F.col('g.revenue_mad')) > 0.000001)).count())
    result = {'run': run, 'watermark': watermark, 'gold_rows': gold.count(),
              'expected_finalized_windows': expected.count(), 'mismatched_windows': bad}
    assert bad == 0 and result['gold_rows'] > 0, result
    save_json('gold_validation.json', result)
    print('FINALIZED GOLD VALIDATED', result, flush=True)
