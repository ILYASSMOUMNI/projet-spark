// Run with the bundled Spark 3.5.3 spark-shell (Scala 2.12.18), not a new Scala install.
import org.apache.spark.graphx.{Graph, Edge}
import org.apache.spark.sql.functions._
import spark.implicits._

try {
  sc.setLogLevel("WARN")
  val hc = sc.hadoopConfiguration
  hc.set("fs.s3a.endpoint", "http://minio:9000")
  hc.set("fs.s3a.path.style.access", "true")
  hc.set("fs.s3a.connection.ssl.enabled", "false")
  hc.set("fs.s3a.aws.credentials.provider", "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider")
  hc.set("fs.s3a.access.key", sys.env.getOrElse("MINIO_ACCESS_KEY", sys.env.getOrElse("MINIO_ROOT_USER", "")))
  hc.set("fs.s3a.secret.key", sys.env.getOrElse("MINIO_SECRET_KEY", sys.env.getOrElse("MINIO_ROOT_PASSWORD", "")))
  val root = sys.env.getOrElse("LAKE_ROOT", "s3a://lake")
  val run = sys.env.getOrElse("GRAPH_RUN", "demo")
  val base = s"$root/gold/graph_analysis/$run"
  val vertices = spark.read.parquet(base + "/input/vertices").cache()
  val edges = spark.read.parquet(base + "/input/edges").cache()
  val mapped = edges.alias("e")
    .join(vertices.alias("s"), $"e.src" === $"s.id")
    .join(vertices.alias("d"), $"e.dst" === $"d.id")
    .select($"s.numeric_id".as("src_id"), $"d.numeric_id".as("dst_id"),
            $"e.tenant_id", $"s.tenant_id".as("src_tenant"), $"d.tenant_id".as("dst_tenant"))
  require(mapped.count == edges.count, "Dangling endpoints")
  require(mapped.filter($"tenant_id" =!= $"src_tenant" || $"tenant_id" =!= $"dst_tenant").count == 0, "Cross-tenant edge")
  vertices.select("tenant_id").distinct.collect().map(_.getString(0)).sorted.foreach { tenant =>
    val v = vertices.filter($"tenant_id" === tenant)
    val vrdd = v.select("numeric_id", "id").rdd.map(r => (r.getLong(0), r.getString(1)))
    val erdd = mapped.filter($"tenant_id" === tenant).select("src_id", "dst_id").rdd.map(r => Edge(r.getLong(0), r.getLong(1), 1))
    val g = Graph(vrdd, erdd).cache()
    val started = System.nanoTime()
    val incoming = g.inDegrees.toDF("numeric_id", "inDegree")
    val outgoing = g.outDegrees.toDF("numeric_id", "outDegree")
    val degrees = v.join(incoming, Seq("numeric_id"), "left")
      .join(outgoing, Seq("numeric_id"), "left")
      .na.fill(0, Seq("inDegree", "outDegree"))
      .withColumn("degree", $"inDegree" + $"outDegree").cache()
    degrees.count()
    val degreeSeconds = (System.nanoTime() - started) / 1e9
    val algorithmsStarted = System.nanoTime()
    val components = g.connectedComponents().vertices.toDF("numeric_id", "component")
    val ranks = g.staticPageRank(10).vertices.toDF("numeric_id", "pagerank")
    val metrics = degrees.join(components, Seq("numeric_id")).join(ranks, Seq("numeric_id")).cache()
    metrics.count()
    val algorithmSeconds = (System.nanoTime() - algorithmsStarted) / 1e9
    val expected = spark.read.parquet(base + "/graphframes/degrees").filter($"tenant_id" === tenant)
      .select("id", "inDegree", "outDegree", "degree")
    val actual = metrics.select("id", "inDegree", "outDegree", "degree")
    require(actual.exceptAll(expected).count == 0 && expected.exceptAll(actual).count == 0, "GraphX/GraphFrames degree mismatch")
    metrics.show(50, false)
    metrics.write.mode("errorifexists").partitionBy("tenant_id").parquet(base + s"/graphx/metrics_$tenant")
    Seq((tenant, degreeSeconds, algorithmSeconds, true)).toDF("tenant_id", "degree_seconds", "algorithms_seconds", "degree_match")
      .write.mode("errorifexists").partitionBy("tenant_id").parquet(base + s"/graphx/comparison_$tenant")
    println(s"GRAPHX PASS tenant=$tenant degree_seconds=$degreeSeconds algorithms_seconds=$algorithmSeconds app=${sc.applicationId}")
    metrics.unpersist(); degrees.unpersist(); g.unpersist()
  }
  spark.stop()
  System.exit(0)
} catch {
  case e: Throwable => e.printStackTrace(); spark.stop(); System.exit(1)
}
