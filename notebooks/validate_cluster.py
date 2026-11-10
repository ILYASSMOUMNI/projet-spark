"""Run in Jupyter with %run /home/jovyan/work/validate_cluster.py.

Stop any existing SparkContext first. This script leaves Spark running so its
application and stages can be inspected in the UI; call spark.stop() when done.
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

# Use PySpark bundled with this image, including its matching Py4J library.
spark_home = Path(os.environ.get("SPARK_HOME", "/usr/local/spark"))
sys.path.insert(0, str(spark_home / "python"))
sys.path.extend(str(p) for p in (spark_home / "python/lib").glob("py4j-*-src.zip"))
os.environ["PYSPARK_PYTHON"] = "/opt/python311/bin/python3.11"
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession

assert sys.version_info[:2] == (3, 11), sys.version
spark = (
    SparkSession.builder.appName("SaaS_MultiTenant_Validation")
    .master("spark://spark-master:7077")
    .config("spark.driver.host", "jupyter")
    .config("spark.driver.bindAddress", "0.0.0.0")
    .config("spark.pyspark.python", os.environ["PYSPARK_PYTHON"])
    .config("spark.pyspark.driver.python", sys.executable)
    .config("spark.executorEnv.PYSPARK_PYTHON", os.environ["PYSPARK_PYTHON"])
    .config("spark.cores.max", "4")
    .config("spark.executor.cores", "2")
    .config("spark.executor.memory", "1g")
    .getOrCreate()
)
sc = spark.sparkContext
assert spark.version == "3.5.3", spark.version
assert sc.master == "spark://spark-master:7077", sc.master
print("Driver Python:", sys.version, sys.executable)
print("Spark:", spark.version, "Master:", sc.master)
print("Application:", sc.appName, sc.applicationId)
print("Default parallelism:", sc.defaultParallelism)

with urllib.request.urlopen("http://spark-master:8080/json/", timeout=10) as response:
    master = json.load(response)
workers = [w for w in master["workers"] if w["state"] == "ALIVE"]
assert len(workers) == 2, workers
print("ALIVE workers:", [(w["host"], w["cores"]) for w in workers])

def identify_partition(values):
    import socket
    import sys
    import time
    # Give both executors time to receive tasks, and return actual task evidence.
    time.sleep(1)
    yield (socket.gethostbyname(socket.gethostname()), sys.version.split()[0],
           sys.executable, len(list(values)))

deadline = time.monotonic() + 60
seen = set()
while time.monotonic() < deadline:
    evidence = sc.parallelize(range(32), 8).mapPartitions(identify_partition).collect()
    print("Executor evidence:", evidence)
    assert all(row[1].startswith("3.11.") for row in evidence), evidence
    seen.update(row[0] for row in evidence)
    if seen == {w["host"] for w in workers}:
        break
assert seen == {w["host"] for w in workers}, seen

rdd = sc.parallelize(range(1, 101), 4)
result = rdd.map(lambda x: x * 2).reduce(lambda a, b: a + b)
print("Partitions:", rdd.getNumPartitions())
print(result)
assert result == 10100, result
print("PASS: two workers executed Python tasks; distributed result = 10100")
