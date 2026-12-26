# SaaS Multi-Tenant Big Data Platform

EMSI engineering project: Spark standalone, Kafka KRaft, MinIO, PySpark batch/streaming and tenant-isolated access graphs.

Authors: Iliass Moumni and Houda Lamrabet. Class: 5IASD 3.

This repository contains the source-code deliverables. Reports, PDFs, screenshots, execution evidence, backups and development helpers are kept outside the Git submission through `.gitignore`.

## Assignment files

| Part | Source |
|---|---|
| 1 - Cluster | `docker-compose.yml`, `Dockerfile.spark`, `Dockerfile.jupyter`, `notebooks/validate_cluster.py` |
| 2 - RDD batch | `notebooks/02_spark_rdd.ipynb` |
| 3 - DataFrames / SQL | `notebooks/03_spark_dataframe.ipynb` |
| 4 - Structured Streaming | `producer.py`, `notebooks/04_structured_streaming.py` |
| 5 - Production pipeline | `notebooks/05_production_pipeline.py` |
| 6 - Graphs | `notebooks/06_graphframes.py`, `notebooks/06_graphx.scala` |
| Dashboard | `dashboard/` (Next.js 15 App Router analytics UI + `/api/analytics`) |
| Presentation & Report | `presentation/soutenance_saas_multitenant.tex`, `output/pdf/` |

`platform_common.py`, `cluster_guard.py` and `benchmark_distance.py` are required shared modules. The two input datasets are included under `data/`. `.env.example`, `requirements.txt` and `.dockerignore` support deployment.

## Versions and resources

Spark/PySpark 3.5.3; Scala 2.12.18; Hadoop + hadoop-aws 3.3.4; AWS SDK bundle 1.12.262; Kafka broker 3.9.1; Kafka Spark connector 3.5.3; Delta 3.3.0; GraphFrames JVM/Python 0.9.3; kafka-python 2.2.15. Driver Python 3.11.10, worker Python 3.11.9. JVM dependency coordinates are defined in `notebooks/platform_common.py`; Python packages are pinned in `requirements.txt`.

Two workers advertise 2 cores/2 GiB each. Each notebook/application is capped at 2 cores and a 1 GiB executor. Run milestones sequentially on a small laptop and call `spark.stop()` after saving UI evidence. `cluster_guard.py` refuses to queue behind applications that have exhausted available executors. SparkSession `getOrCreate()` does not release resources owned by a different Jupyter kernel.

## Fresh deployment

1. Copy `.env.example` to `.env` and set private MinIO username/password and Jupyter token. Keep the same MinIO credentials when reusing an existing volume. Set `MINIO_IMAGE` to a tested immutable image digest (the inspected deployment's digest is retained privately in `.env`).
2. `docker compose config --quiet`
3. `docker compose build spark-worker-1 jupyter`
4. For a fresh stack, `docker compose up -d`.
5. `docker compose --profile history up -d spark-history`

The worker Dockerfile compiles Python inside Spark's own Ubuntu image to avoid GLIBC mismatch. It can take time. The Jupyter Dockerfile installs only the pinned client libraries; PySpark is bundled under SPARK_HOME, so do not install/upgrade it via pip. Existing containers were validated in place; a clean full-image rebuild is not implied by those results. Updating Compose does not update already-running containers.

Kafka stores its logs in the persistent volume at `/var/lib/kafka/data`; MinIO persists its objects in `minio_data`. These fresh-start instructions do not migrate data from a different existing deployment. The recorded tests used the existing environment; a clean full-stack deployment was not rerun. Save notebook state before recreating an existing Jupyter service.

Create the orders topic (three partitions) once:

```powershell
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:29092 --create --if-not-exists --topic orders --partitions 3 --replication-factor 1
```

Open the MinIO console, create bucket `lake`, and upload the existing `data/orders_history.jsonl` to `bronze/history/orders_history.jsonl` and `data/restaurants.json` to `bronze/reference/restaurants.json`. Preserve the supplied files; the current pair has 50,000 events, 200 references and consistent cities. Only generate a new pair into new paths when needed:

```powershell
docker exec jupyter python /home/jovyan/producer.py --mode file --n 50000 --output /home/jovyan/data/new_orders.jsonl --restaurants /home/jovyan/data/new_restaurants.json
```

## Batch execution

Open `notebooks/02_spark_rdd.ipynb` in Jupyter and run from a fresh kernel, then run its final release cell. Run `03_spark_dataframe.ipynb` from a fresh kernel. Credentials come from the environment or secure prompts. Silver writes refuse existing destinations to prevent accidental replacement; choose a new destination when repeating an existing write.

`benchmark_distance.py` rebuilds each timed query plan and alternates trial order, avoiding reuse of an earlier adaptive query stage. Runtime logs, event logs and results created by the scripts are ignored by Git.

## Streaming and recovery

In separate terminals, run the producer and Part 4. Outside Docker use `localhost:9092`; inside Docker use `kafka:29092`:

```powershell
docker exec jupyter python /home/jovyan/producer.py --mode kafka --rate 20 --duration 180 --bootstrap-servers kafka:29092 --restaurants /home/jovyan/data/restaurants.json
docker exec --env-file .env jupyter python /home/jovyan/work/04_structured_streaming.py --run demo1 --seconds 120
docker exec --env-file .env jupyter python /home/jovyan/work/05_production_pipeline.py --phase silver --run demo1 --seconds 90
```

Keep the producer running for two minutes after Silver's bounded run stops, then restart the exact Silver command with the same `--run`. Add `--drain` when the producer has stopped to finish every pending batch before validation. A short wall-clock run may otherwise stop while executors are still downloading their JARs; successful process exit alone does not prove all backlog was consumed. This retains query identity, checkpoint offsets and sink metadata. Do not change deduplication mode or schema on that checkpoint. Once Silver has data:

```powershell
docker exec --env-file .env jupyter python /home/jovyan/work/05_production_pipeline.py --phase windows --run demo1 --seconds 90
```

Append-mode Gold rows appear only after the event-time watermark closes a window. A bounded run returning no rows does not prove that windows have finalized: inspect progress and watermarks. Normal commands process the full topic; the optional `ORDER_PREFIX` variable filters experiment payloads. Use a different run ID for independent experiments, but retain the same run ID and checkpoint for a recovery test.

The default deduplication uses `dropDuplicatesWithinWatermark`; `--legacy-dedup` exercises the assignment's `dropDuplicates` API. With the latter's `(order_id, status)` key, state cannot be evicted by event time. A business key can recur beyond the bounded deduplication horizon. Spark recovery uses checkpoint offsets rather than Kafka group commits. Parquet readers must honor `_spark_metadata`; Delta uses `S3SingleDriverLogStore` here, requiring one writer driver per table. Console output is diagnostic and is not exactly-once.

## Graphs

```powershell
docker exec --env-file .env jupyter python /home/jovyan/work/06_graphframes.py --run graph1
```

GraphX reads those exact exported Parquet inputs. Set `GRAPH_RUN=graph1` in the container process and launch:

```powershell
docker exec --env-file .env -e GRAPH_RUN=graph1 jupyter /usr/local/spark/bin/spark-shell --master spark://spark-master:7077 --driver-memory 1g --conf spark.driver.host=jupyter --conf spark.driver.bindAddress=0.0.0.0 --conf spark.cores.max=2 --conf spark.executor.cores=2 --conf spark.executor.memory=1g --conf spark.sql.shuffle.partitions=2 --packages org.apache.hadoop:hadoop-aws:3.3.4 -i /home/jovyan/work/06_graphx.scala
```

GraphFrames validates tenant isolation, motifs, degrees and explicit anomaly thresholds. GraphX compares the same degrees and calculates connected components and ten-iteration PageRank per tenant. Outputs are partitioned by tenant under `gold/graph_analysis/<run>/`. The generated Mermaid file is a diagram from the actual synthetic inputs, not a screenshot or evidence of real customer access behavior.

## Interfaces

| Interface | Windows URL | Docker endpoint |
|---|---|---|
| Master | http://localhost:8081 | spark-master:8080 / spark-master:7077 |
| Live Spark app | http://localhost:4040 | jupyter:4040 (or next free UI port) |
| History | http://localhost:18080 | spark-history:18080 |
| Jupyter | http://localhost:8888 | jupyter:8888 |
| MinIO console/API | http://localhost:9001 / http://localhost:9000 | minio:9000 |
| Kafka | localhost:9092 | kafka:29092 |
| Next.js Dashboard | http://localhost:3000 | `cd dashboard && npm install && npm run dev` |

History events remain under `notebooks/spark-events/` after an application stops. The History Server uses Spark's existing UID with Jupyter's file group to read mode-660 event logs through a read-only mount. Locally generated evidence is not part of the source-code submission.

Never run `docker compose down -v`, prune volumes or overwrite the lake to repeat an experiment. No Git commit or push is performed automatically.
