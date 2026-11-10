# Environment verification and EMSI roadmap

## Verified on 7 November 2026

- Spark 3.5.3, with two ALIVE workers (2 cores and 2 GiB advertised each).
- Jupyter driver: Python 3.11.10 at `/opt/conda/bin/python`.
- Both executors: Python 3.11.9 at `/opt/python311/bin/python3.11`.
- Actual Python tasks ran on both worker addresses, 172.22.0.6 and 172.22.0.7.
  These addresses are diagnostic evidence, not configuration; Docker may change them.
- Four-partition map/reduce returned **10100**.
- Each executor completed six tasks with zero failed tasks.
- Kafka `orders` exists with three partitions, all led by broker 1.
- MinIO `lake` exists and currently contains zero objects.
- Compose syntax validation and the updated Docker image build passed.
- No existing containers, volumes, or project datasets were deleted or replaced.

## Cause and fix

The source build already worked. Building Python inside the Spark Ubuntu image
links it against that image's native libraries, avoiding the Debian GLIBC problem.
Compose incorrectly selected `/usr/bin/python3.11`, which did not exist.
The old notebook also selected `python3.11` by name, rather than the installed path.
Use `/opt/python311/bin/python3.11` explicitly for executor Python.
The driver and executors must agree on Python major/minor (3.11); their patch
versions can differ. The master schedules resources and does not run Python tasks.

The notebook's SparkContext was stopped and recreated with the corrected settings.
Its kernel and notebook file were preserved. Changing environment variables after
creating a SparkContext does not reliably reconfigure its Python workers.
`spark.pyspark.python` takes precedence over `PYSPARK_PYTHON`.

The running containers retain their original container-level environment.
The verified application overrides it explicitly. The updated Compose environment
will take effect on future container creation; container recreation was deliberately
not performed because it replaces existing containers and requires your approval.
The image has been rebuilt, but the existing workers were not replaced.

## Repeat the validation

In the existing notebook, stop its current context before rerunning:

```python
from pyspark import SparkContext
if SparkContext._active_spark_context is not None:
    SparkContext._active_spark_context.stop()
```

Then run this in a separate notebook cell:

```python
%run /home/jovyan/work/validate_cluster.py
```

The script leaves `spark`, `sc`, and `result` available for learning and UI inspection.
It also makes the image's bundled PySpark and Py4J available without installing a
different PySpark version with pip. Avoid running a second notebook application
while this application owns all four cores; release them with `spark.stop()` first.
`sc.defaultParallelism` can initially show 2 while executors register; the master
advertises four cores, and the task probe verifies both executors actually work.

- Master UI: http://localhost:8081 (host 8081 maps to container 8080).
- Spark application UI: http://localhost:4040 while this context remains alive.
- Jupyter: http://localhost:8888.
- MinIO console: http://localhost:9001.
- Within Compose, Spark uses `spark://spark-master:7077` and Kafka uses `kafka:29092`.
  Host ports are for applications running on Windows, not container-to-container traffic.

For a future fresh deployment, `docker compose build spark-worker-1` builds the
shared worker image. `docker compose config --quiet` checks the configuration.
Do not blindly run `docker compose up` against the current environment: it may
recreate changed services. Never use `down -v` or prune commands for this procedure.

## Concepts for the presentation

The driver in Jupyter builds the execution plan. SparkContext connects it to the
standalone master (cluster manager). Worker daemons launch executor JVMs, which
start Python processes for your RDD functions. A live worker therefore does not
prove that the Python executable is valid.

`parallelize(..., 4)` divides the input into four partitions. `map` is lazy: it
describes work. `reduce` is an action that executes the tasks and combines their
partial sums. The result is twice the sum of 1 through 100: 2 * 5050 = 10100.

Kafka retains an ordered event log within each partition. KRaft manages Kafka
metadata without ZooKeeper. MinIO provides shared S3-compatible object storage;
local files inside Jupyter alone are not automatically visible to Spark executors.

## Six-part learning plan from the assignment

1. **Cluster and positioning.** The `lake` bucket and `orders` topic with three
   partitions are verified. Save the two-worker UI evidence and SparkSession metadata.
   Write at most one page on Driver/Executor/Cluster Manager/SparkContext, and two
   relevant MapReduce limitations (disk-heavy intermediate processing and poor fit
   for low-latency iterative/streaming workloads). Infrastructure checks pass;
   the report and presentation evidence remain to be prepared.
2. **RDD batch.** Obtain the supplied `producer.py` and `restaurants.json` (200
   rows); neither was found in this workspace during inspection. Generate 50,000
   historical events, upload to `lake/bronze/history/`, and use `sc.textFile`.
   Filter DELIVERED, calculate revenue and average basket by city using
   `reduceByKey`, and find the top five restaurants. Capture lineage, DAG, stages,
   and explain shuffles and recomputation after failure.
3. **DataFrames and SQL.** Declare explicit schemas, reproduce the RDD revenue
   results in DataFrames and SQL, join restaurants, compare a distance-band UDF
   with `when/otherwise`, and write Parquet partitioned by city under
   `lake/silver/orders_history/`. Annotate `explain(True)` and measure runtimes.
4. **Structured Streaming.** Produce 20 events/second into Kafka. Parse typed JSON,
   inspect console micro-batches, and write raw JSON to `lake/bronze/orders_raw/`
   with its own checkpoint. Count city/status and investigate a 10-minute
   watermark using deliberately late events. A watermark alone is not a general
   row filter: observe its effect in the stateful operation being tested.
5. **Production pipeline.** Deduplicate order/status events with watermarking,
   enrich from restaurants, write Silver Parquet by city/date, and calculate
   tumbling (10 min), sliding (10 min / 5 min), and courier session (5 min) windows.
   Write Gold Delta at `lake/gold/kpi_city_10min/`, inspect table history, and
   demonstrate checkpoint recovery after a two-minute producer backlog. Explain
   exactly-once with respect to the chosen source, checkpoint, and sink; do not
   equate it with Kafka consumer-group committed offsets alone.
6. **Graphs.** Generate tenant-scoped users, roles, resources and edges. Use
   GraphFrames in PySpark for motifs/degrees, and **GraphX in Scala** for degrees,
   connected components and PageRank. Use the same graph in both, verify tenant
   isolation, compare results and timings, define explicit anomaly thresholds,
   and export per-tenant Parquet to `lake/gold/graph_analysis/` with a visualization.

Before Part 2, configure and verify matching Hadoop S3A/AWS libraries for MinIO.
Before Part 4, verify the Spark Kafka connector. Before Parts 5 and 6, verify
compatible Delta and GraphFrames packages against Spark 3.5.3 / Scala 2.12.18.
Add only the dependencies needed for the next stage, then test them.

The PDF uses orders for Parts 2-5 and a separate access-control graph for Part 6;
do not assume order events already contain a tenant-aware user/role graph.

Milestone 1: Parts 1-3, **29 November 2026**.
Milestone 2: Parts 4-6 and presentation, **20 December 2026**.
Deliver a reproducible repository, a report of at most 10 pages, the required
screenshots, and a 10-minute demonstration with individual questions.

Source: `Projet SaaS Multi Tenant.pdf`, sections 3.1-3.6 and 4.
