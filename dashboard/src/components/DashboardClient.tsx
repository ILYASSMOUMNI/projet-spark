"use client";

import React, { useMemo, useState } from "react";
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Database,
  Layers,
  Network,
  Server,
  ShieldCheck,
} from "lucide-react";
import type { AnalyticsPayload } from "@/lib/analytics";
import {
  BenchmarkComparisonChart,
  GoldWindowsChart,
  KafkaRecoveryChart,
  formatInt,
  formatMad,
} from "./Charts";
import { TenantGraphCard } from "./TenantGraphCard";

type TabId = "overview" | "batch" | "streaming" | "graph";

const NAV_ITEMS: { id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "overview", label: "Vue d'ensemble", icon: Activity },
  { id: "batch", label: "Batch & performances", icon: BarChart3 },
  { id: "streaming", label: "Streaming & Delta Lake", icon: Layers },
  { id: "graph", label: "Graphe multi-tenant", icon: Network },
];

export function DashboardClient({ data }: { data: AnalyticsPayload }) {
  const [tab, setTab] = useState<TabId>("overview");
  const [selectedCity, setSelectedCity] = useState<string>("all");
  const [selectedTenant, setSelectedTenant] = useState<string>("tenant_a");

  const filteredCityCategories = useMemo(() => {
    const base =
      selectedCity === "all"
        ? data.batch.cityCategories
        : data.batch.cityCategories.filter((r) => r.city === selectedCity);
    return [...base].sort((a, b) => b.revenueMad - a.revenueMad).slice(0, 10);
  }, [data.batch.cityCategories, selectedCity]);

  const filteredSliding = useMemo(() => {
    const base =
      selectedCity === "all"
        ? data.streaming.slidingRows
        : data.streaming.slidingRows.filter((r) => r.city === selectedCity);
    return [...base].sort((a, b) => b.cancellationRate - a.cancellationRate).slice(0, 10);
  }, [data.streaming.slidingRows, selectedCity]);

  const pageMeta: Record<TabId, { title: string; subtitle: string }> = {
    overview: {
      title: "Vue d'ensemble analytique",
      subtitle: `Campagne vérifiée ${data.campaignId} · ${data.campaignDate}`,
    },
    batch: {
      title: "Traitement batch RDD & Spark SQL",
      subtitle: "50 000 commandes historiques · 200 restaurants · Couche Silver Parquet",
    },
    streaming: {
      title: "Structured Streaming, fenêtrage et Delta Lake",
      subtitle: "Topic Kafka orders (3 partitions · 20 evt/s) · Watermark 10 min · Reprise checkpoint",
    },
    graph: {
      title: "Sécurité RBAC & graphes multi-tenant",
      subtitle: "GraphFrames (PySpark) et GraphX (Scala) · Isolation stricte sur 3 tenants",
    },
  };

  return (
    <div className="min-h-screen flex bg-[#f5f7fa] text-[#111827]">
      {/* Quiet Sidebar */}
      <aside className="hidden lg:flex w-[256px] shrink-0 flex-col justify-between bg-white border-r border-[rgba(17,24,39,0.08)] p-4">
        <div>
          {/* Product Wordmark */}
          <div className="flex items-center gap-2.5 px-2 py-2 mb-6">
            <div className="w-7 h-7 rounded-[7px] bg-[#0f766e] text-white flex items-center justify-center font-mono-num text-[13px] font-medium">
              MT
            </div>
            <div>
              <div className="text-[15px] font-medium leading-tight text-[#111827]">
                PulseLake SaaS
              </div>
              <div className="text-[11.5px] text-[#6b7487]">EMSI · 5IASD 3</div>
            </div>
          </div>

          {/* Primary Navigation */}
          <div className="text-[12px] text-[#6b7487] px-2.5 mb-2">Navigation</div>
          <nav className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  className={`w-full h-9 px-2.5 rounded-[8px] flex items-center gap-2.5 text-[13.5px] transition-colors ${
                    active
                      ? "bg-[#eceff4] text-[#111827] font-medium"
                      : "text-[#4b5565] hover:bg-[#f5f7fa] hover:text-[#111827]"
                  }`}
                >
                  <Icon
                    className={`w-4 h-4 shrink-0 ${
                      active ? "text-[#0f766e]" : "text-[#6b7487]"
                    }`}
                  />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Medallion Layers Status */}
          <div className="text-[12px] text-[#6b7487] px-2.5 mt-6 mb-2">Couches MinIO (lake)</div>
          <div className="space-y-1 px-2.5 text-[12.5px] text-[#4b5565]">
            {[
              { name: "Bronze JSON", detail: "52 000 evt", dot: "#b45309" },
              { name: "Silver Parquet", detail: "4 302 uniques", dot: "#0284c7" },
              { name: "Gold Delta", detail: "15 fen. · v3", dot: "#0f766e" },
              { name: "Gold Graphes", detail: "3 tenants", dot: "#16a34a" },
            ].map((layer) => (
              <div key={layer.name} className="h-8 flex items-center justify-between gap-2 whitespace-nowrap">
                <span className="inline-flex items-center gap-2">
                  <span
                    className="w-2 h-2 rounded-full shrink-0"
                    style={{ backgroundColor: layer.dot }}
                  />
                  <span>{layer.name}</span>
                </span>
                <span className="font-mono-num text-[11.5px] text-[#6b7487]">{layer.detail}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Cluster Footprint */}
        <div className="rounded-[10px] bg-[#f5f7fa] border border-[rgba(17,24,39,0.06)] p-3 text-[12px]">
          <div className="flex items-center justify-between text-[#111827] font-medium mb-1.5">
            <span className="inline-flex items-center gap-1.5">
              <Server className="w-3.5 h-3.5 text-[#0f766e]" />
              Cluster Spark {data.cluster.sparkVersion}
            </span>
            <span className="text-[#16a34a] font-mono-num text-[11px]">ALIVE</span>
          </div>
          <div className="space-y-0.5 text-[#6b7487] font-mono-num text-[11.5px]">
            <div className="flex justify-between">
              <span>Workers</span>
              <span className="text-[#111827]">{data.cluster.aliveWorkers} actifs</span>
            </div>
            <div className="flex justify-between">
              <span>Ressources</span>
              <span className="text-[#111827]">
                {data.cluster.totalCores} cœurs · {data.cluster.totalMemoryGib} Gio
              </span>
            </div>
            <div className="flex justify-between">
              <span>Kafka KRaft</span>
              <span className="text-[#111827]">{data.cluster.kafkaPartitions} partitions</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Bar */}
        <header className="h-16 bg-white border-b border-[rgba(17,24,39,0.08)] px-6 flex items-center justify-between gap-4 sticky top-0 z-10">
          <div className="min-w-0">
            <h1 className="text-[18px] font-medium text-[#111827] truncate">
              {pageMeta[tab].title}
            </h1>
            <p className="text-[12.5px] text-[#6b7487] truncate">{pageMeta[tab].subtitle}</p>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            {/* Mobile tab switcher */}
            <select
              aria-label="Section"
              value={tab}
              onChange={(e) => setTab(e.target.value as TabId)}
              className="lg:hidden h-9 px-2.5 rounded-[8px] border border-[rgba(17,24,39,0.12)] bg-white text-[13px] text-[#111827]"
            >
              {NAV_ITEMS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>

            {/* Context Filter: Tenant on Graph tab, City on Order tabs */}
            {tab === "graph" ? (
              <div className="inline-flex items-center gap-1 rounded-[8px] bg-[#eceff4] p-0.5">
                {data.graph.tenants.map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setSelectedTenant(t)}
                    className={`px-3 py-1 rounded-[6px] text-[12.5px] font-mono-num transition-colors ${
                      selectedTenant === t
                        ? "bg-white text-[#0f766e] font-medium shadow-[0_1px_2px_rgba(0,0,0,0.06)]"
                        : "text-[#4b5565] hover:text-[#111827]"
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>
            ) : (
              <select
                aria-label="Filtrer par ville"
                value={selectedCity}
                onChange={(e) => setSelectedCity(e.target.value)}
                className="h-9 px-3 rounded-[8px] border border-[rgba(17,24,39,0.12)] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#0f766e]"
              >
                <option value="all">Toutes les villes (5)</option>
                {data.batch.cities.map((c) => (
                  <option key={c.city} value={c.city}>
                    {c.city}
                  </option>
                ))}
              </select>
            )}

            {/* Signature multi-tenant isolation readout */}
            <div className="hidden md:inline-flex items-center gap-1.5 h-9 px-3 rounded-[8px] bg-[#f5f7fa] border border-[rgba(17,24,39,0.08)] text-[12px] text-[#4b5565]">
              <ShieldCheck className="w-4 h-4 text-[#0f766e]" />
              <span className="font-mono-num text-[#111827]">
                {data.graph.crossTenantViolations} fuite inter-tenant
              </span>
            </div>
          </div>
        </header>

        {/* Fluid Capped Body */}
        <main className="flex-1 w-full max-w-[1480px] mx-auto p-6 space-y-6 animate-enter">
          {tab === "overview" && (
            <>
              {/* Row 1: 4 Pure-number Stat Cards */}
              <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <StatCard
                  label="CA batch livré"
                  value="2 350 829 MAD"
                  comparison="12 426 livraisons sur 50 000 événements"
                  accent
                />
                <StatCard
                  label="Flux Silver unique"
                  value={formatInt(data.streaming.silverUniqueRows)}
                  comparison="0 clé manquante après reprise 121,5 s"
                />
                <StatCard
                  label="Fenêtres Delta Gold"
                  value={`${data.streaming.goldWindowsCount} finalisées`}
                  comparison="4 commits ACID · 0 écart vs batch"
                />
                <StatCard
                  label="Isolation multi-tenant"
                  value="3 tenants · 0 fuite"
                  comparison="36 sommets · 42 motifs · 6 alertes"
                />
              </section>

              {/* Row 2: Primary Wide Chart (8 cols) + Narrower Ranked City List (4 cols) */}
              <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-8">
                  <GoldWindowsChart rows={data.streaming.goldRows} selectedCity={selectedCity} />
                </div>
                <div className="xl:col-span-4 card-surface p-5 flex flex-col justify-between">
                  <div>
                    <div className="flex items-baseline justify-between pb-3 border-b border-[rgba(17,24,39,0.08)]">
                      <h3 className="text-[15px] font-medium text-[#111827]">CA batch par ville</h3>
                      <span className="font-mono-num text-[12px] text-[#6b7487]">RDD = SQL</span>
                    </div>
                    <div className="mt-4 space-y-3.5">
                      {data.batch.cities.map((c, idx) => {
                        const pct = (c.revenueMad / data.batch.cities[0].revenueMad) * 100;
                        const active = selectedCity === "all" ? idx === 0 : selectedCity === c.city;
                        return (
                          <div key={c.city}>
                            <div className="flex items-baseline justify-between text-[13px] mb-1">
                              <span className={active ? "font-medium text-[#111827]" : "text-[#4b5565]"}>
                                {c.city}
                              </span>
                              <span className="font-mono-num text-[#111827]">
                                {formatMad(c.revenueMad)}
                              </span>
                            </div>
                            <div className="h-1.5 rounded-full bg-[#eceff4] overflow-hidden">
                              <div
                                className="h-full rounded-full"
                                style={{
                                  width: `${pct}%`,
                                  backgroundColor: active ? "#0f766e" : "#94a3b8",
                                }}
                              />
                            </div>
                            <div className="flex justify-between text-[11.5px] text-[#6b7487] font-mono-num mt-1">
                              <span>{formatInt(c.deliveredOrders)} livrées</span>
                              <span>Panier {c.averageBasketMad.toFixed(2).replace(".", ",")} MAD</span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </section>

              {/* Row 3: Interactive Tenant Graph Preview + Verified Checks */}
              <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-8">
                  <TenantGraphCard
                    tenant={selectedTenant}
                    vertices={data.graph.vertices}
                    edges={data.graph.edges}
                    motifs={data.graph.motifs}
                    compact
                  />
                </div>
                <div className="xl:col-span-4 card-surface p-5">
                  <div className="flex items-center justify-between pb-3 border-b border-[rgba(17,24,39,0.08)]">
                    <h3 className="text-[15px] font-medium text-[#111827]">Contrôles validés</h3>
                    <button
                      type="button"
                      onClick={() => setTab("graph")}
                      className="text-[12.5px] text-[#0f766e] hover:underline font-medium"
                    >
                      Ouvrir le graphe
                    </button>
                  </div>
                  <div className="mt-3 divide-y divide-[rgba(17,24,39,0.06)] text-[13px]">
                    {[
                      ["Jointure physique SQL", "BroadcastHashJoin"],
                      ["Accélération DataFrame vs RDD", `×${data.batch.benchmarks.rddDfSpeedup.toFixed(2).replace(".", ",")}`],
                      ["Accélération Natif vs UDF", `×${data.batch.benchmarks.udfNativeSpeedup.toFixed(2).replace(".", ",")}`],
                      ["Reprise backlog Kafka", "2 268 / 2 268 clés"],
                      ["Événement retard 900 s", "Rejeté (watermark)"],
                      ["Concordance GraphFrames / GraphX", "100 % (3 tenants)"],
                    ].map(([k, v]) => (
                      <div key={k} className="py-2.5 flex items-center justify-between gap-2">
                        <span className="text-[#4b5565] inline-flex items-center gap-2">
                          <CheckCircle2 className="w-3.5 h-3.5 text-[#16a34a] shrink-0" />
                          {k}
                        </span>
                        <span className="font-mono-num text-[12px] text-[#111827]">{v}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </section>
            </>
          )}

          {tab === "batch" && (
            <>
              <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <StatCard
                  label="Événements historiques"
                  value={formatInt(data.batch.totalEvents)}
                  comparison="0 ligne rejetée · 200 restaurants"
                />
                <StatCard
                  label="Panier moyen global"
                  value={`${data.batch.globalAverageBasketMad.toFixed(2).replace(".", ",")} MAD`}
                  comparison="Max Rabat 191,14 · Min Marrakech 187,25"
                />
                <StatCard
                  label="Gain DataFrame vs RDD"
                  value={`×${data.batch.benchmarks.rddDfSpeedup.toFixed(2).replace(".", ",")}`}
                  comparison="0,975 s vs 2,341 s (moy. 3 essais)"
                  accent
                />
                <StatCard
                  label="Gain Natif vs UDF"
                  value={`×${data.batch.benchmarks.udfNativeSpeedup.toFixed(2).replace(".", ",")}`}
                  comparison="0,930 s vs 2,199 s (when/otherwise)"
                />
              </section>

              <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-8">
                  <BenchmarkComparisonChart {...data.batch.benchmarks} />
                </div>
                <div className="xl:col-span-4 card-surface p-5">
                  <h3 className="text-[15px] font-medium text-[#111827] pb-3 border-b border-[rgba(17,24,39,0.08)]">
                    Top 5 restaurants · takeOrdered
                  </h3>
                  <div className="mt-4 space-y-3">
                    {data.batch.topRestaurants.map((r, i) => (
                      <div key={r.restaurantId} className="flex items-center justify-between text-[13px]">
                        <div className="flex items-center gap-2.5">
                          <span className="w-5 text-[#6b7487] font-mono-num">{i + 1}.</span>
                          <span className="font-mono-num font-medium text-[#111827]">
                            {r.restaurantId}
                          </span>
                        </div>
                        <div className="flex items-center gap-3 flex-1 max-w-[170px] ml-4">
                          <div className="h-1.5 flex-1 rounded-full bg-[#eceff4] overflow-hidden">
                            <div
                              className="h-full rounded-full"
                              style={{
                                width: `${(r.deliveredOrders / 86) * 100}%`,
                                backgroundColor: i === 0 ? "#0f766e" : "#94a3b8",
                              }}
                            />
                          </div>
                          <span className="font-mono-num text-[12.5px] text-[#111827] w-14 text-right">
                            {r.deliveredOrders} livr.
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="mt-6 pt-4 border-t border-[rgba(17,24,39,0.08)]">
                    <div className="text-[13px] font-medium text-[#111827] mb-2.5">
                      Répartition distance_band (50 000)
                    </div>
                    <div className="space-y-2 text-[12.5px]">
                      {data.batch.distanceBands.map((b) => (
                        <div key={b.band} className="flex items-center justify-between">
                          <span className="text-[#4b5565]">{b.label}</span>
                          <span className="font-mono-num text-[#111827]">
                            {formatInt(b.count)}{" "}
                            <span className="text-[#6b7487]">({b.sharePct.toFixed(1).replace(".", ",")} %)</span>
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </section>

              {/* Category Breakdown Table */}
              <section className="card-surface p-5">
                <div className="flex items-baseline justify-between pb-3 border-b border-[rgba(17,24,39,0.08)]">
                  <div>
                    <h3 className="text-[15px] font-medium text-[#111827]">
                      CA livré par ville et catégorie (jointure broadcastée)
                    </h3>
                    <p className="text-[12.5px] text-[#6b7487] mt-0.5">
                      {selectedCity === "all"
                        ? "Top 10 sur 35 combinaisons ville × catégorie"
                        : `Toutes les catégories pour ${selectedCity}`}
                    </p>
                  </div>
                  <span className="font-mono-num text-[12px] text-[#6b7487]">
                    silver/orders_history/ (Parquet Snappy · 1 320,5 KiB)
                  </span>
                </div>
                <div className="overflow-x-auto mt-3">
                  <table className="w-full text-[13px] border-collapse">
                    <thead>
                      <tr className="border-b border-[rgba(17,24,39,0.08)] text-[#6b7487] text-left">
                        <th className="py-2 font-medium">Ville</th>
                        <th className="py-2 font-medium">Catégorie</th>
                        <th className="py-2 font-medium text-right">Livraisons</th>
                        <th className="py-2 font-medium text-right">Chiffre d&apos;affaires</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[rgba(17,24,39,0.06)]">
                      {filteredCityCategories.map((row) => (
                        <tr
                          key={`${row.city}-${row.category}`}
                          className="hover:bg-[#f5f7fa] transition-colors"
                        >
                          <td className="py-2.5 text-[#111827] font-medium">{row.city}</td>
                          <td className="py-2.5 text-[#4b5565]">{row.category}</td>
                          <td className="py-2.5 text-right font-mono-num text-[#4b5565]">
                            {formatInt(row.deliveredOrders)}
                          </td>
                          <td className="py-2.5 text-right font-mono-num font-medium text-[#111827]">
                            {formatMad(row.revenueMad)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}

          {tab === "streaming" && (
            <>
              <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <StatCard
                  label="Débit producteur Kafka"
                  value="20,0 evt/s"
                  comparison="2 000 messages en 100,0 s (acks=all)"
                />
                <StatCard
                  label="Lignes Silver uniques"
                  value={formatInt(data.streaming.silverUniqueRows)}
                  comparison="dropDuplicatesWithinWatermark · 0 doublon"
                  accent
                />
                <StatCard
                  label="Reprise backlog (2 min)"
                  value="0 perte"
                  comparison="2 268 clés attendues · 0 absente"
                />
                <StatCard
                  label="Commits Delta Gold"
                  value={`v0 → v${data.streaming.deltaHistory[0]?.version ?? 3}`}
                  comparison="15 fenêtres finalisées · 0 écart batch"
                />
              </section>

              <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-7">
                  <KafkaRecoveryChart partitions={data.streaming.recovery.offsetsByPartition} />
                </div>
                <div className="xl:col-span-5 card-surface p-5">
                  <div className="flex items-baseline justify-between pb-3 border-b border-[rgba(17,24,39,0.08)]">
                    <h3 className="text-[15px] font-medium text-[#111827]">
                      Historique Delta Lake (DESCRIBE HISTORY)
                    </h3>
                    <span className="font-mono-num text-[11.5px] text-[#6b7487]">Delta 3.3.0</span>
                  </div>
                  <table className="w-full text-[12.5px] mt-3 border-collapse">
                    <thead>
                      <tr className="border-b border-[rgba(17,24,39,0.08)] text-[#6b7487] text-left">
                        <th className="py-2 font-medium">Ver.</th>
                        <th className="py-2 font-medium">Heure UTC</th>
                        <th className="py-2 font-medium">Opération</th>
                        <th className="py-2 font-medium text-right">Lignes</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[rgba(17,24,39,0.06)] font-mono-num">
                      {data.streaming.deltaHistory.map((d) => (
                        <tr key={d.version} className="hover:bg-[#f5f7fa] transition-colors">
                          <td className="py-2.5 text-[#0f766e] font-medium">v{d.version}</td>
                          <td className="py-2.5 text-[#4b5565]">{d.timestamp.split(" ")[1]}</td>
                          <td className="py-2.5 text-[#111827]">{d.operation}</td>
                          <td className="py-2.5 text-right text-[#111827]">{d.numOutputRows}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  <div className="mt-4 pt-3 border-t border-[rgba(17,24,39,0.08)]">
                    <div className="text-[12.5px] font-medium text-[#111827] mb-1.5">
                      Preuve Watermark 10 min · Événements tardifs rejetés
                    </div>
                    <div className="space-y-1.5">
                      {data.streaming.lateExamples.slice(0, 3).map((e) => (
                        <div
                          key={e.orderId}
                          className="flex items-center justify-between text-[11.5px] font-mono-num bg-[#f5f7fa] rounded-[6px] px-2.5 py-1.5"
                        >
                          <span className="text-[#111827]">{e.orderId}</span>
                          <span className="text-[#4b5565]">
                            {e.eventTime} → {e.kafkaTimestamp}
                          </span>
                          <span className="text-[#dc2626]">+{e.latenessSeconds}s · hors Silver</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </section>

              {/* Sliding Cancellation Rate + Courier Sessions */}
              <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-7 card-surface p-5">
                  <h3 className="text-[15px] font-medium text-[#111827] pb-3 border-b border-[rgba(17,24,39,0.08)]">
                    Fenêtre Sliding (10 min / pas 5 min) · Taux d&apos;annulation
                  </h3>
                  <div className="overflow-x-auto mt-3">
                    <table className="w-full text-[13px] border-collapse">
                      <thead>
                        <tr className="border-b border-[rgba(17,24,39,0.08)] text-[#6b7487] text-left">
                          <th className="py-2 font-medium">Fenêtre UTC</th>
                          <th className="py-2 font-medium">Ville</th>
                          <th className="py-2 font-medium text-right">Annulées / Total</th>
                          <th className="py-2 font-medium text-right">Taux</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[rgba(17,24,39,0.06)]">
                        {filteredSliding.map((r, idx) => (
                          <tr
                            key={`${r.slot}-${r.city}-${idx}`}
                            className="hover:bg-[#f5f7fa] transition-colors"
                          >
                            <td className="py-2 font-mono-num text-[#4b5565]">{r.slot}</td>
                            <td className="py-2 text-[#111827] font-medium">{r.city}</td>
                            <td className="py-2 text-right font-mono-num text-[#4b5565]">
                              {r.cancelled} / {r.orders}
                            </td>
                            <td className="py-2 text-right font-mono-num font-medium text-[#111827]">
                              {r.cancellationRate.toFixed(2).replace(".", ",")} %
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="xl:col-span-5 card-surface p-5">
                  <h3 className="text-[15px] font-medium text-[#111827] pb-3 border-b border-[rgba(17,24,39,0.08)]">
                    Sessions livreurs (inactivité 5 min)
                  </h3>
                  <div className="overflow-x-auto mt-3">
                    <table className="w-full text-[13px] border-collapse">
                      <thead>
                        <tr className="border-b border-[rgba(17,24,39,0.08)] text-[#6b7487] text-left">
                          <th className="py-2 font-medium">Livreur</th>
                          <th className="py-2 font-medium">Plage UTC</th>
                          <th className="py-2 font-medium text-right">Événements</th>
                          <th className="py-2 font-medium text-right">Durée</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[rgba(17,24,39,0.06)] font-mono-num">
                        {data.streaming.topSessions.slice(0, 10).map((s, idx) => (
                          <tr key={`${s.courierId}-${idx}`} className="hover:bg-[#f5f7fa] transition-colors">
                            <td className="py-2 text-[#111827] font-medium">{s.courierId}</td>
                            <td className="py-2 text-[#4b5565]">
                              {s.start}–{s.end}
                            </td>
                            <td className="py-2 text-right text-[#111827]">{s.events}</td>
                            <td className="py-2 text-right text-[#0f766e]">{s.durationSeconds} s</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </section>
            </>
          )}

          {tab === "graph" && (
            <>
              <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <StatCard
                  label="Sommets / Arêtes"
                  value={`${data.graph.totalVertices} / ${data.graph.totalEdges}`}
                  comparison="12 sommets et 13 arêtes par tenant"
                />
                <StatCard
                  label="Motifs détectés"
                  value={formatInt(data.graph.totalMotifs)}
                  comparison="14 chemins user → role → resource / tenant"
                />
                <StatCard
                  label="Relations inter-tenant"
                  value="0 violation"
                  comparison="IDs préfixés (tenant:type:n) · isolés"
                  accent
                />
                <StatCard
                  label="Alertes structurelles"
                  value={`${data.graph.anomalies.length} alertes`}
                  comparison="user:0 (≥ 3 rôles) et resource:0 (≥ 3 accès)"
                />
              </section>

              <TenantGraphCard
                tenant={selectedTenant}
                vertices={data.graph.vertices}
                edges={data.graph.edges}
                motifs={data.graph.motifs}
              />

              <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                <div className="xl:col-span-7 card-surface p-5">
                  <div className="flex items-baseline justify-between pb-3 border-b border-[rgba(17,24,39,0.08)]">
                    <h3 className="text-[15px] font-medium text-[#111827]">
                      Centralité PageRank &amp; degrés ({selectedTenant})
                    </h3>
                    <span className="font-mono-num text-[12px] text-[#6b7487]">
                      GraphX Scala · 10 itérations
                    </span>
                  </div>
                  <div className="overflow-x-auto mt-3">
                    <table className="w-full text-[13px] border-collapse">
                      <thead>
                        <tr className="border-b border-[rgba(17,24,39,0.08)] text-[#6b7487] text-left">
                          <th className="py-2 font-medium">Sommet</th>
                          <th className="py-2 font-medium">Type</th>
                          <th className="py-2 font-medium text-right">In / Out</th>
                          <th className="py-2 font-medium text-right">PageRank</th>
                          <th className="py-2 font-medium text-right">Statut</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[rgba(17,24,39,0.06)]">
                        {data.graph.vertices
                          .filter((v) => v.tenantId === selectedTenant)
                          .sort((a, b) => b.pagerank - a.pagerank)
                          .map((v) => (
                            <tr key={v.id} className="hover:bg-[#f5f7fa] transition-colors">
                              <td className="py-2 font-mono-num font-medium text-[#111827]">
                                {v.label}
                              </td>
                              <td className="py-2 text-[#4b5565]">{v.type}</td>
                              <td className="py-2 text-right font-mono-num text-[#4b5565]">
                                {v.inDegree} / {v.outDegree}
                              </td>
                              <td className="py-2 text-right font-mono-num font-medium text-[#0f766e]">
                                {v.pagerank.toFixed(4)}
                              </td>
                              <td className="py-2 text-right">
                                {v.isAnomaly ? (
                                  <span className="font-mono-num text-[11.5px] text-[#dc2626]">
                                    {v.anomalyReason}
                                  </span>
                                ) : (
                                  <span className="text-[12px] text-[#6b7487]">Normal</span>
                                )}
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="xl:col-span-5 card-surface p-5 flex flex-col justify-between">
                  <div>
                    <h3 className="text-[15px] font-medium text-[#111827] pb-3 border-b border-[rgba(17,24,39,0.08)]">
                      Concordance GraphFrames vs GraphX
                    </h3>
                    <table className="w-full text-[13px] mt-3 border-collapse">
                      <thead>
                        <tr className="border-b border-[rgba(17,24,39,0.08)] text-[#6b7487] text-left">
                          <th className="py-2 font-medium">Tenant</th>
                          <th className="py-2 font-medium text-right">Degrés (s)</th>
                          <th className="py-2 font-medium text-right">CC + PR (s)</th>
                          <th className="py-2 font-medium text-right">Accord</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[rgba(17,24,39,0.06)] font-mono-num">
                        {data.graph.graphxComparison.map((row) => (
                          <tr key={row.tenantId} className="hover:bg-[#f5f7fa]">
                            <td className="py-2.5 text-[#111827] font-medium">{row.tenantId}</td>
                            <td className="py-2.5 text-right text-[#4b5565]">
                              {row.degreeSeconds.toFixed(3).replace(".", ",")}
                            </td>
                            <td className="py-2.5 text-right text-[#4b5565]">
                              {row.algorithmsSeconds.toFixed(3).replace(".", ",")}
                            </td>
                            <td className="py-2.5 text-right text-[#16a34a] font-medium">
                              {row.degreeMatch ? "Oui" : "Non"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="mt-4 pt-3 border-t border-[rgba(17,24,39,0.08)] text-[12.5px] text-[#4b5565] space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span>GraphFrames (3 tenants · degrés)</span>
                      <span className="font-mono-num text-[#111827]">
                        {data.graph.graphFramesDegreeSec.toFixed(3).replace(".", ",")} s
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span>GraphFrames (3 tenants · 42 motifs)</span>
                      <span className="font-mono-num text-[#111827]">
                        {data.graph.graphFramesMotifSec.toFixed(3).replace(".", ",")} s
                      </span>
                    </div>
                    <p className="text-[12px] text-[#6b7487] pt-2 leading-relaxed">
                      Exports Parquet partitionnés par tenant dans{" "}
                      <span className="font-mono-num text-[#111827]">lake/gold/graph_analysis/</span>.
                      La centralité PageRank mesure une concentration structurelle et non une preuve automatique de fraude.
                    </p>
                  </div>
                </div>
              </section>
            </>
          )}
        </main>

        <footer className="px-6 py-3.5 border-t border-[rgba(17,24,39,0.08)] bg-white text-[12px] text-[#6b7487] flex flex-wrap items-center justify-between gap-2">
          <div className="inline-flex items-center gap-2">
            <Database className="w-3.5 h-3.5 text-[#0f766e]" />
            <span>
              Source : preuves locales <span className="font-mono-num">report/evidence/</span> · Campagne{" "}
              <span className="font-mono-num">{data.campaignId}</span>
            </span>
          </div>
          <div>Iliass Moumni · Houda Lamrabet — EMSI 5IASD 3 (2026–2027)</div>
        </footer>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  comparison,
  accent = false,
}: {
  label: string;
  value: string;
  comparison: string;
  accent?: boolean;
}) {
  return (
    <div className="card-surface p-5 flex flex-col justify-between">
      <div className="text-[13px] text-[#6b7487]">{label}</div>
      <div
        className={`text-[28px] leading-[1.1] font-medium tabular-nums mt-2.5 ${
          accent ? "text-[#0f766e]" : "text-[#111827]"
        }`}
      >
        {value}
      </div>
      <div className="text-[12px] text-[#4b5565] mt-2">{comparison}</div>
    </div>
  );
}
