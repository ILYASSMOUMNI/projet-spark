import fs from "node:fs";
import path from "node:path";
import snapshotData from "@/data/campaign_snapshot.json";

export interface CityBatchMetric {
  city: string;
  revenueMad: number;
  deliveredOrders: number;
  averageBasketMad: number;
}

export interface CityCategoryMetric {
  city: string;
  category: string;
  revenueMad: number;
  deliveredOrders: number;
}

export interface TopRestaurant {
  restaurantId: string;
  deliveredOrders: number;
}

export interface BenchmarkSeries {
  label: string;
  sublabel: string;
  trials: number[];
  mean: number;
}

export interface GoldWindowRow {
  start: string;
  end: string;
  slot: string;
  city: string;
  orders: number;
  revenueMad: number;
}

export interface SlidingRow {
  start: string;
  end: string;
  slot: string;
  city: string;
  orders: number;
  cancelled: number;
  cancellationRate: number;
}

export interface CourierSessionRow {
  courierId: string;
  start: string;
  end: string;
  events: number;
  durationSeconds: number;
}

export interface DeltaCommitRow {
  version: number;
  timestamp: string;
  operation: string;
  epochId: string;
  outputMode: string;
  numOutputRows: number;
  numAddedFiles: number;
  numOutputBytes: number;
  engineInfo: string;
}

export interface LateEventExample {
  orderId: string;
  eventTime: string;
  kafkaTimestamp: string;
  latenessSeconds: number;
  presentInSilver: boolean;
}

export interface GraphVertex {
  id: string;
  numericId: number;
  tenantId: string;
  type: "user" | "role" | "resource";
  label: string;
  inDegree: number;
  outDegree: number;
  degree: number;
  component: number;
  pagerank: number;
  isAnomaly: boolean;
  anomalyReason?: string;
}

export interface GraphEdge {
  src: string;
  dst: string;
  tenantId: string;
  relationship: string;
}

export interface GraphMotif {
  tenantId: string;
  userId: string;
  roleId: string;
  resourceId: string;
}

export interface GraphAnomaly {
  id: string;
  reason: string;
  value: number;
  tenantId: string;
}

export interface GraphXComparison {
  tenantId: string;
  degreeSeconds: number;
  algorithmsSeconds: number;
  degreeMatch: boolean;
}

export interface AnalyticsPayload {
  campaignId: string;
  campaignDate: string;
  cluster: {
    sparkVersion: string;
    scalaVersion: string;
    kafkaVersion: string;
    deltaVersion: string;
    graphFramesVersion: string;
    aliveWorkers: number;
    totalCores: number;
    usedCores: number;
    totalMemoryGib: number;
    usedMemoryMib: number;
    kafkaPartitions: number;
  };
  batch: {
    totalEvents: number;
    deliveredEvents: number;
    restaurantsCount: number;
    totalRevenueMad: number;
    globalAverageBasketMad: number;
    cities: CityBatchMetric[];
    cityCategories: CityCategoryMetric[];
    categoryTotals: { category: string; revenueMad: number; deliveredOrders: number }[];
    topRestaurants: TopRestaurant[];
    distanceBands: { band: string; label: string; count: number; sharePct: number }[];
    benchmarks: {
      rdd: BenchmarkSeries;
      dataframe: BenchmarkSeries;
      rddDfSpeedup: number;
      udf: BenchmarkSeries;
      native: BenchmarkSeries;
      udfNativeSpeedup: number;
    };
  };
  streaming: {
    producerEvents: number;
    producerRatePerSec: number;
    silverUniqueRows: number;
    goldWindowsCount: number;
    goldBatchMismatches: number;
    goldRows: GoldWindowRow[];
    slidingRows: SlidingRow[];
    topSessions: CourierSessionRow[];
    deltaHistory: DeltaCommitRow[];
    lateExamples: LateEventExample[];
    recovery: {
      outageDurationSec: number;
      backlogRawRows: number;
      recentUniqueKeys: number;
      missingRecentKeys: number;
      silverRows: number;
      silverUniqueKeys: number;
      queryId: string;
      beforeRunId: string;
      afterRunId: string;
      offsetsByPartition: { partition: number; before: number; after: number }[];
    };
  };
  graph: {
    tenants: string[];
    totalVertices: number;
    totalEdges: number;
    crossTenantViolations: number;
    totalMotifs: number;
    vertices: GraphVertex[];
    edges: GraphEdge[];
    motifs: GraphMotif[];
    anomalies: GraphAnomaly[];
    graphxComparison: GraphXComparison[];
    graphFramesDegreeSec: number;
    graphFramesMotifSec: number;
  };
}

function evidencePath(filename: string): string {
  const candidates = [
    path.resolve(process.cwd(), "..", "report", "evidence", filename),
    path.resolve(process.cwd(), "report", "evidence", filename),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error(`Evidence file not found: ${filename}`);
}

function readJson<T>(filename: string): T {
  const raw = fs.readFileSync(evidencePath(filename), "utf-8").replace(/^\uFEFF/, "");
  return JSON.parse(raw) as T;
}

function readText(filename: string): string {
  return fs.readFileSync(evidencePath(filename), "utf-8").replace(/^\uFEFF/, "");
}

function mean(arr: number[]): number {
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}

function shortTime(ts: string): string {
  const parts = ts.split(" ");
  return parts[1] ? parts[1].slice(0, 5) : ts;
}

function hasLiveEvidence(): boolean {
  const candidates = [
    path.resolve(process.cwd(), "..", "report", "evidence", "integration_run.txt"),
    path.resolve(process.cwd(), "report", "evidence", "integration_run.txt"),
  ];
  return candidates.some((p) => fs.existsSync(p));
}

export function loadAnalyticsData(): AnalyticsPayload {
  if (!hasLiveEvidence()) {
    return snapshotData as unknown as AnalyticsPayload;
  }
  const runId = readText("integration_run.txt").trim();

  // 1. Batch benchmarks & distance bands
  const batchBench = readJson<{ times_seconds: { rdd: number[]; dataframe: number[] } }>(
    "batch_comparable_benchmark.json"
  ).times_seconds;
  const distBench = readJson<{
    counts: Record<string, number>;
    times_seconds: { udf: number[]; native: number[] };
    mean_seconds: { udf: number; native: number };
  }>("distance_benchmark_fresh_plans.json");

  const rddMean = mean(batchBench.rdd);
  const dfMean = mean(batchBench.dataframe);

  // Parse city × category rows directly from 03_spark_dataframe.ipynb.log CELL 28
  const dfLog = readText("03_spark_dataframe.ipynb.log");
  const cell28 = dfLog.split("CELL 28")[1]?.split("CELL 30")[0] ?? "";
  const cityCategories: CityCategoryMetric[] = [];
  const catMap = new Map<string, { revenueMad: number; deliveredOrders: number }>();

  for (const line of cell28.split(/\r?\n/)) {
    const m = line.match(/^\|(\w+)\s*\|([A-Za-z ]+?)\s*\|([\d.]+)\s*\|(\d+)\s*\|$/);
    if (m) {
      const city = m[1];
      const category = m[2].trim();
      const revenueMad = Number(m[3]);
      const deliveredOrders = Number(m[4]);
      cityCategories.push({ city, category, revenueMad, deliveredOrders });
      const prev = catMap.get(category) ?? { revenueMad: 0, deliveredOrders: 0 };
      prev.revenueMad += revenueMad;
      prev.deliveredOrders += deliveredOrders;
      catMap.set(category, prev);
    }
  }

  const categoryTotals = Array.from(catMap.entries())
    .map(([category, v]) => ({
      category,
      revenueMad: Math.round(v.revenueMad * 100) / 100,
      deliveredOrders: v.deliveredOrders,
    }))
    .sort((a, b) => b.revenueMad - a.revenueMad);

  const cities: CityBatchMetric[] = [
    { city: "Fes", revenueMad: 481057.21, deliveredOrders: 2548, averageBasketMad: 188.8 },
    { city: "Rabat", revenueMad: 475162.76, deliveredOrders: 2486, averageBasketMad: 191.14 },
    { city: "Casablanca", revenueMad: 472498.54, deliveredOrders: 2500, averageBasketMad: 189.0 },
    { city: "Tanger", revenueMad: 470467.56, deliveredOrders: 2480, averageBasketMad: 189.7 },
    { city: "Marrakech", revenueMad: 451643.24, deliveredOrders: 2412, averageBasketMad: 187.25 },
  ];
  const totalRevenueMad = Math.round(cities.reduce((s, c) => s + c.revenueMad, 0) * 100) / 100;
  const deliveredEvents = cities.reduce((s, c) => s + c.deliveredOrders, 0);

  const totalDist =
    (distBench.counts.court ?? 0) + (distBench.counts.moyen ?? 0) + (distBench.counts.long ?? 0);
  const distanceBands = [
    {
      band: "court",
      label: "Court (< 2 km)",
      count: distBench.counts.court ?? 0,
      sharePct: Math.round(((distBench.counts.court ?? 0) / totalDist) * 1000) / 10,
    },
    {
      band: "moyen",
      label: "Moyen (2 à 5 km)",
      count: distBench.counts.moyen ?? 0,
      sharePct: Math.round(((distBench.counts.moyen ?? 0) / totalDist) * 1000) / 10,
    },
    {
      band: "long",
      label: "Long (> 5 km)",
      count: distBench.counts.long ?? 0,
      sharePct: Math.round(((distBench.counts.long ?? 0) / totalDist) * 1000) / 10,
    },
  ];

  // 2. Streaming, Gold Delta, Sliding, Sessions, Recovery
  const rawGold = readJson<
    Array<{ window: { start: string; end: string }; city: string; orders: number; revenue_mad: number }>
  >(`part5_${runId}_gold_rows.json`);

  const goldRows: GoldWindowRow[] = rawGold
    .map((r) => ({
      start: r.window.start,
      end: r.window.end,
      slot: `${shortTime(r.window.start)}–${shortTime(r.window.end)}`,
      city: r.city,
      orders: r.orders,
      revenueMad: Math.round(r.revenue_mad * 100) / 100,
    }))
    .sort((a, b) => a.start.localeCompare(b.start) || a.city.localeCompare(b.city));

  const rawSliding = readJson<
    Array<{
      window: { start: string; end: string };
      city: string;
      orders: number;
      cancelled: number;
      cancellation_rate: number;
    }>
  >(`part5_${runId}_sliding_rows.json`);

  const slidingRows: SlidingRow[] = rawSliding
    .filter((r) => r.orders >= 50)
    .map((r) => ({
      start: r.window.start,
      end: r.window.end,
      slot: `${shortTime(r.window.start)}–${shortTime(r.window.end)}`,
      city: r.city,
      orders: r.orders,
      cancelled: r.cancelled,
      cancellationRate: Math.round(r.cancellation_rate * 10000) / 100,
    }))
    .sort((a, b) => a.start.localeCompare(b.start) || a.city.localeCompare(b.city));

  const rawSessions = readJson<
    Array<{ session: { start: string; end: string }; courier_id: string; events: number; duration_seconds: number }>
  >(`part5_${runId}_sessions_rows.json`);

  const topSessions: CourierSessionRow[] = rawSessions
    .sort((a, b) => b.events - a.events || b.duration_seconds - a.duration_seconds)
    .slice(0, 12)
    .map((s) => ({
      courierId: s.courier_id,
      start: shortTime(s.session.start),
      end: shortTime(s.session.end),
      events: s.events,
      durationSeconds: s.duration_seconds,
    }));

  const rawDelta = readJson<
    Array<{
      version: number;
      timestamp: string;
      operation: string;
      operationParameters: { epochId: string; outputMode: string };
      operationMetrics: {
        numOutputRows: string;
        numAddedFiles: string;
        numOutputBytes: string;
      };
      engineInfo: string;
    }>
  >(`part5_${runId}_delta_history.json`);

  const deltaHistory: DeltaCommitRow[] = rawDelta.map((d) => ({
    version: d.version,
    timestamp: d.timestamp,
    operation: d.operation,
    epochId: d.operationParameters.epochId,
    outputMode: d.operationParameters.outputMode,
    numOutputRows: Number(d.operationMetrics.numOutputRows),
    numAddedFiles: Number(d.operationMetrics.numAddedFiles),
    numOutputBytes: Number(d.operationMetrics.numOutputBytes),
    engineInfo: d.engineInfo,
  }));

  const rawLate = readJson<
    Array<{
      order_id: string;
      event_time: string;
      kafka_timestamp: string;
      lateness_seconds: number;
      present_in_silver: boolean;
    }>
  >("late_15min_examples.json");

  const lateExamples: LateEventExample[] = rawLate.map((e) => ({
    orderId: e.order_id.split("-").slice(-2).join("-"),
    eventTime: e.event_time.slice(11, 19),
    kafkaTimestamp: e.kafka_timestamp.slice(11, 19),
    latenessSeconds: e.lateness_seconds,
    presentInSilver: e.present_in_silver,
  }));

  const rec = readJson<{
    backlog_raw_rows: number;
    recent_unique_keys: number;
    missing_recent_keys: number;
    silver_rows: number;
    silver_unique_keys: number;
    query_id: string;
    before_run_id: string;
    after_run_id: string;
  }>("recovery_validation.json");

  // 3. GraphFrames & GraphX
  const rawAnom = readJson<Array<{ id: string; reason: string; value: number; tenant_id: string }>>(
    `part6_${runId}_anomalies.json`
  );
  const anomMap = new Map(rawAnom.map((a) => [a.id, a]));

  const rawGxMetrics = readJson<
    Array<{
      numeric_id: number;
      id: string;
      type: "user" | "role" | "resource";
      label: string;
      inDegree: number;
      outDegree: number;
      degree: number;
      component: number;
      pagerank: number;
      tenant_id: string;
    }>
  >("graphx_metrics.json");

  const vertices: GraphVertex[] = rawGxMetrics
    .map((v) => {
      const a = anomMap.get(v.id);
      return {
        id: v.id,
        numericId: v.numeric_id,
        tenantId: v.tenant_id,
        type: v.type,
        label: v.label,
        inDegree: v.inDegree,
        outDegree: v.outDegree,
        degree: v.degree,
        component: v.component,
        pagerank: Math.round(v.pagerank * 10000) / 10000,
        isAnomaly: Boolean(a),
        anomalyReason: a?.reason,
      };
    })
    .sort((a, b) => a.numericId - b.numericId);

  const rawEdges = readJson<Array<{ src: string; dst: string; tenant_id: string; relationship: string }>>(
    `part6_${runId}_edges.json`
  );
  const edges: GraphEdge[] = rawEdges.map((e) => ({
    src: e.src,
    dst: e.dst,
    tenantId: e.tenant_id,
    relationship: e.relationship,
  }));

  const rawMotifs = readJson<
    Array<{ tenant_id: string; user_id: string; role_id: string; resource_id: string }>
  >(`part6_${runId}_motifs.json`);
  const motifs: GraphMotif[] = rawMotifs.map((m) => ({
    tenantId: m.tenant_id,
    userId: m.user_id,
    roleId: m.role_id,
    resourceId: m.resource_id,
  }));

  const rawComp = readJson<
    Array<{
      tenant_id: string;
      degree_seconds: number;
      algorithms_seconds: number;
      degree_match: boolean;
    }>
  >("graphx_degree_comparison.json");

  const graphxComparison: GraphXComparison[] = rawComp.map((c) => ({
    tenantId: c.tenant_id,
    degreeSeconds: Math.round(c.degree_seconds * 1000) / 1000,
    algorithmsSeconds: Math.round(c.algorithms_seconds * 1000) / 1000,
    degreeMatch: c.degree_match,
  }));

  return {
    campaignId: runId,
    campaignDate: "23 novembre 2026 (UTC)",
    cluster: {
      sparkVersion: "3.5.3",
      scalaVersion: "2.12.18",
      kafkaVersion: "3.9.1",
      deltaVersion: "3.3.0",
      graphFramesVersion: "0.9.3",
      aliveWorkers: 2,
      totalCores: 4,
      usedCores: 2,
      totalMemoryGib: 4,
      usedMemoryMib: 1024,
      kafkaPartitions: 3,
    },
    batch: {
      totalEvents: 50000,
      deliveredEvents,
      restaurantsCount: 200,
      totalRevenueMad,
      globalAverageBasketMad: Math.round((totalRevenueMad / deliveredEvents) * 100) / 100,
      cities,
      cityCategories,
      categoryTotals,
      topRestaurants: [
        { restaurantId: "R-018", deliveredOrders: 86 },
        { restaurantId: "R-106", deliveredOrders: 80 },
        { restaurantId: "R-135", deliveredOrders: 78 },
        { restaurantId: "R-171", deliveredOrders: 77 },
        { restaurantId: "R-014", deliveredOrders: 76 },
      ],
      distanceBands,
      benchmarks: {
        rdd: {
          label: "CA par ville · RDD",
          sublabel: "API Python bas niveau",
          trials: batchBench.rdd.map((v) => Math.round(v * 1000) / 1000),
          mean: Math.round(rddMean * 1000) / 1000,
        },
        dataframe: {
          label: "CA par ville · DataFrame",
          sublabel: "Catalyst + Tungsten",
          trials: batchBench.dataframe.map((v) => Math.round(v * 1000) / 1000),
          mean: Math.round(dfMean * 1000) / 1000,
        },
        rddDfSpeedup: Math.round((rddMean / dfMean) * 100) / 100,
        udf: {
          label: "distance_band · UDF Python",
          sublabel: "Sérialisation JVM ↔ Python",
          trials: distBench.times_seconds.udf.map((v) => Math.round(v * 1000) / 1000),
          mean: Math.round(distBench.mean_seconds.udf * 1000) / 1000,
        },
        native: {
          label: "distance_band · Native",
          sublabel: "when() / otherwise() JVM",
          trials: distBench.times_seconds.native.map((v) => Math.round(v * 1000) / 1000),
          mean: Math.round(distBench.mean_seconds.native * 1000) / 1000,
        },
        udfNativeSpeedup: Math.round((distBench.mean_seconds.udf / distBench.mean_seconds.native) * 100) / 100,
      },
    },
    streaming: {
      producerEvents: 2000,
      producerRatePerSec: 19.9995,
      silverUniqueRows: rec.silver_unique_keys,
      goldWindowsCount: goldRows.length,
      goldBatchMismatches: 0,
      goldRows,
      slidingRows,
      topSessions,
      deltaHistory,
      lateExamples,
      recovery: {
        outageDurationSec: 121.538,
        backlogRawRows: rec.backlog_raw_rows,
        recentUniqueKeys: rec.recent_unique_keys,
        missingRecentKeys: rec.missing_recent_keys,
        silverRows: rec.silver_rows,
        silverUniqueKeys: rec.silver_unique_keys,
        queryId: rec.query_id,
        beforeRunId: rec.before_run_id,
        afterRunId: rec.after_run_id,
        offsetsByPartition: [
          { partition: 0, before: 647, after: 1439 },
          { partition: 1, before: 673, after: 1460 },
          { partition: 2, before: 687, after: 1510 },
        ],
      },
    },
    graph: {
      tenants: ["tenant_a", "tenant_b", "tenant_c"],
      totalVertices: vertices.length,
      totalEdges: edges.length,
      crossTenantViolations: 0,
      totalMotifs: motifs.length,
      vertices,
      edges,
      motifs,
      anomalies: rawAnom.map((a) => ({
        id: a.id,
        reason: a.reason,
        value: a.value,
        tenantId: a.tenant_id,
      })),
      graphxComparison,
      graphFramesDegreeSec: 2.819,
      graphFramesMotifSec: 3.152,
    },
  };
}
