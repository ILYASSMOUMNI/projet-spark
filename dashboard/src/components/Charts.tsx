"use client";

import React, { useMemo, useState } from "react";
import type { BenchmarkSeries, GoldWindowRow } from "@/lib/analytics";

export function formatMad(val: number): string {
  return (
    new Intl.NumberFormat("fr-FR", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(val) + " MAD"
  );
}

export function formatInt(val: number): string {
  return new Intl.NumberFormat("fr-FR").format(val);
}

interface GoldChartProps {
  rows: GoldWindowRow[];
  selectedCity: string;
}

const CITIES = ["Fes", "Rabat", "Casablanca", "Tanger", "Marrakech"];

export function GoldWindowsChart({ rows, selectedCity }: GoldChartProps) {
  const [metric, setMetric] = useState<"revenue" | "orders">("revenue");
  const [activeSlot, setActiveSlot] = useState<string>("14:20–14:30");

  const slots = useMemo(() => {
    const uniq = Array.from(new Set(rows.map((r) => r.slot)));
    return uniq;
  }, [rows]);

  const currentSlot = slots.includes(activeSlot) ? activeSlot : slots[slots.length - 1] ?? "";

  const slotRows = useMemo(() => {
    const filtered = rows.filter((r) => r.slot === currentSlot);
    return CITIES.map((city) => {
      const found = filtered.find((r) => r.city === city);
      return {
        city,
        orders: found?.orders ?? 0,
        revenueMad: found?.revenueMad ?? 0,
      };
    }).sort((a, b) => (metric === "revenue" ? b.revenueMad - a.revenueMad : b.orders - a.orders));
  }, [rows, currentSlot, metric]);

  const maxVal = useMemo(() => {
    const vals = slotRows.map((r) => (metric === "revenue" ? r.revenueMad : r.orders));
    const m = Math.max(...vals, 1);
    return metric === "revenue" ? Math.ceil(m / 5000) * 5000 : Math.ceil(m / 100) * 100;
  }, [slotRows, metric]);

  const slotTotalRev = slotRows.reduce((s, r) => s + r.revenueMad, 0);
  const slotTotalOrders = slotRows.reduce((s, r) => s + r.orders, 0);

  return (
    <div className="card-surface p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[rgba(17,24,39,0.08)]">
        <div>
          <h3 className="text-[15px] font-medium text-[#111827]">
            Fenêtres Tumbling 10 min · Table Gold Delta Lake
          </h3>
          <p className="text-[13px] text-[#6b7487] mt-0.5">
            {formatInt(slotTotalOrders)} événements · {formatMad(slotTotalRev)} sur la fenêtre {currentSlot} UTC
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-[8px] bg-[#eceff4] p-0.5">
            {slots.map((slot) => (
              <button
                key={slot}
                type="button"
                onClick={() => setActiveSlot(slot)}
                className={`px-2.5 py-1 rounded-[6px] text-[12px] font-mono-num transition-colors ${
                  currentSlot === slot
                    ? "bg-white text-[#111827] shadow-[0_1px_2px_rgba(0,0,0,0.06)] font-medium"
                    : "text-[#4b5565] hover:text-[#111827]"
                }`}
              >
                {slot}
              </button>
            ))}
          </div>

          <div className="inline-flex rounded-[8px] bg-[#eceff4] p-0.5">
            <button
              type="button"
              onClick={() => setMetric("revenue")}
              className={`px-2.5 py-1 rounded-[6px] text-[12px] transition-colors ${
                metric === "revenue"
                  ? "bg-white text-[#111827] shadow-[0_1px_2px_rgba(0,0,0,0.06)] font-medium"
                  : "text-[#4b5565] hover:text-[#111827]"
              }`}
            >
              CA (MAD)
            </button>
            <button
              type="button"
              onClick={() => setMetric("orders")}
              className={`px-2.5 py-1 rounded-[6px] text-[12px] transition-colors ${
                metric === "orders"
                  ? "bg-white text-[#111827] shadow-[0_1px_2px_rgba(0,0,0,0.06)] font-medium"
                  : "text-[#4b5565] hover:text-[#111827]"
              }`}
            >
              Volume
            </button>
          </div>
        </div>
      </div>

      <div className="mt-4">
        <svg viewBox="0 0 640 250" className="w-full h-[250px]">
          {/* Horizontal muted grid lines */}
          {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
            const y = 212 - frac * 176;
            const tickVal = Math.round(maxVal * frac);
            return (
              <g key={frac}>
                <line
                  x1={58}
                  y1={y}
                  x2={624}
                  y2={y}
                  stroke="rgba(17,24,39,0.07)"
                  strokeDasharray={frac === 0 ? undefined : "3 3"}
                />
                <text
                  x={50}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#6b7487"
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {metric === "revenue"
                    ? tickVal >= 1000
                      ? `${Math.round(tickVal / 1000)}k`
                      : tickVal
                    : tickVal}
                </text>
              </g>
            );
          })}

          {slotRows.map((row, idx) => {
            const val = metric === "revenue" ? row.revenueMad : row.orders;
            const barH = Math.max((val / maxVal) * 176, 3);
            const colW = 112;
            const x = 78 + idx * colW;
            const y = 212 - barH;
            const isHighlighted =
              selectedCity === "all" ? idx === 0 : selectedCity === row.city;
            return (
              <g key={row.city}>
                <rect
                  x={x}
                  y={y}
                  width={56}
                  height={barH}
                  rx={6}
                  fill={isHighlighted ? "#0f766e" : "#cbd5e1"}
                  style={{ transition: "fill 160ms ease" }}
                />
                <text
                  x={x + 28}
                  y={y - 7}
                  textAnchor="middle"
                  fontSize="11.5"
                  fontWeight={isHighlighted ? "600" : "500"}
                  fill={isHighlighted ? "#0f766e" : "#4b5565"}
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {metric === "revenue"
                    ? `${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(row.revenueMad)}`
                    : formatInt(row.orders)}
                </text>
                <text
                  x={x + 28}
                  y={232}
                  textAnchor="middle"
                  fontSize="12"
                  fontWeight={isHighlighted ? "500" : "400"}
                  fill={isHighlighted ? "#111827" : "#4b5565"}
                >
                  {row.city}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

interface BenchProps {
  rdd: BenchmarkSeries;
  dataframe: BenchmarkSeries;
  rddDfSpeedup: number;
  udf: BenchmarkSeries;
  native: BenchmarkSeries;
  udfNativeSpeedup: number;
}

export function BenchmarkComparisonChart({
  rdd,
  dataframe,
  rddDfSpeedup,
  udf,
  native,
  udfNativeSpeedup,
}: BenchProps) {
  const maxSec = 3.1;
  const trackX = 186;
  const trackW = 310;
  const scale = trackW / maxSec;

  const items = [
    { series: rdd, color: "#94a3b8", badge: "Référence", highlight: false },
    { series: dataframe, color: "#0f766e", badge: `×${rddDfSpeedup.toFixed(2).replace(".", ",")}`, highlight: true },
    { series: udf, color: "#94a3b8", badge: "Référence", highlight: false },
    { series: native, color: "#0f766e", badge: `×${udfNativeSpeedup.toFixed(2).replace(".", ",")}`, highlight: true },
  ];

  return (
    <div className="card-surface p-5">
      <div className="pb-4 border-b border-[rgba(17,24,39,0.08)]">
        <h3 className="text-[15px] font-medium text-[#111827]">
          Benchmarks comparables · Catalyst &amp; expressions natives
        </h3>
        <p className="text-[13px] text-[#6b7487] mt-0.5">
          Moyenne de 3 essais alternés sur entrées en cache identiques (1 Executor · 2 cœurs · points ○ = essais)
        </p>
      </div>

      <div className="mt-4 overflow-x-auto">
        <svg viewBox="0 0 660 200" className="w-full h-auto min-w-[520px]">
          {[0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0].map((s) => {
            const x = trackX + s * scale;
            return (
              <g key={s}>
                <line x1={x} y1={14} x2={x} y2={172} stroke="rgba(17,24,39,0.07)" strokeDasharray="3 3" />
                <text
                  x={x}
                  y={190}
                  textAnchor="middle"
                  fontSize="10.5"
                  fill="#6b7487"
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {s.toFixed(1).replace(".", ",")} s
                </text>
              </g>
            );
          })}

          {items.map((item, idx) => {
            const y = 20 + idx * 38 + (idx >= 2 ? 12 : 0);
            const bw = item.series.mean * scale;
            return (
              <g key={item.series.label}>
                {idx === 2 && (
                  <line x1={8} y1={y - 10} x2={650} y2={y - 10} stroke="rgba(17,24,39,0.08)" />
                )}
                <text x={8} y={y + 11} fontSize="12" fontWeight="500" fill="#111827">
                  {item.series.label}
                </text>
                <text x={8} y={y + 24} fontSize="10.5" fill="#6b7487">
                  {item.series.sublabel}
                </text>
                <rect x={trackX} y={y + 3} width={trackW} height={20} rx={5} fill="#eceff4" />
                <rect x={trackX} y={y + 3} width={bw} height={20} rx={5} fill={item.color} />
                {item.series.trials.map((t, i) => (
                  <circle
                    key={i}
                    cx={trackX + t * scale}
                    cy={y + 13}
                    r={3.5}
                    fill="#ffffff"
                    stroke="#111827"
                    strokeWidth={1.3}
                  />
                ))}
                <text
                  x={560}
                  y={y + 17}
                  textAnchor="end"
                  fontSize="12"
                  fontWeight={item.highlight ? "600" : "500"}
                  fill={item.highlight ? "#0f766e" : "#111827"}
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {item.series.mean.toFixed(3).replace(".", ",")} s
                </text>
                <text
                  x={646}
                  y={y + 17}
                  textAnchor="end"
                  fontSize="11.5"
                  fontWeight={item.highlight ? "600" : "400"}
                  fill={item.highlight ? "#0f766e" : "#6b7487"}
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {item.badge}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

interface RecoveryChartProps {
  partitions: { partition: number; before: number; after: number }[];
}

export function KafkaRecoveryChart({ partitions }: RecoveryChartProps) {
  const maxVal = 1700;

  return (
    <div className="card-surface p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2 pb-4 border-b border-[rgba(17,24,39,0.08)]">
        <div>
          <h3 className="text-[15px] font-medium text-[#111827]">
            Reprise par checkpoint · Progression des offsets Kafka
          </h3>
          <p className="text-[13px] text-[#6b7487] mt-0.5">
            Arrêt de 121,5 s (2 400 messages accumulés) · 2 007 → 4 409 positions lues · 0 clé récente manquante
          </p>
        </div>
        <div className="flex items-center gap-4 text-[12px] text-[#4b5565]">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-[3px] bg-[#cbd5e1]" />
            Avant (offsets/3)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-[3px] bg-[#0f766e]" />
            Après reprise (offsets/7)
          </span>
        </div>
      </div>

      <div className="mt-4">
        <svg viewBox="0 0 600 220" className="w-full h-[220px]">
          {[0, 500, 1000, 1500].map((v) => {
            const y = 186 - (v / maxVal) * 155;
            return (
              <g key={v}>
                <line
                  x1={52}
                  y1={y}
                  x2={580}
                  y2={y}
                  stroke="rgba(17,24,39,0.07)"
                  strokeDasharray={v === 0 ? undefined : "3 3"}
                />
                <text
                  x={44}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#6b7487"
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {v}
                </text>
              </g>
            );
          })}

          {partitions.map((p, idx) => {
            const gx = 105 + idx * 170;
            const h1 = (p.before / maxVal) * 155;
            const h2 = (p.after / maxVal) * 155;
            return (
              <g key={p.partition}>
                <rect x={gx} y={186 - h1} width={44} height={h1} rx={5} fill="#cbd5e1" />
                <text
                  x={gx + 22}
                  y={186 - h1 - 6}
                  textAnchor="middle"
                  fontSize="11"
                  fill="#4b5565"
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {p.before}
                </text>

                <rect x={gx + 52} y={186 - h2} width={44} height={h2} rx={5} fill="#0f766e" />
                <text
                  x={gx + 74}
                  y={186 - h2 - 6}
                  textAnchor="middle"
                  fontSize="11.5"
                  fontWeight="600"
                  fill="#0f766e"
                  fontFamily="var(--font-mono), Consolas, monospace"
                >
                  {p.after}
                </text>

                <text x={gx + 48} y={206} textAnchor="middle" fontSize="12" fill="#111827">
                  Partition {p.partition}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
