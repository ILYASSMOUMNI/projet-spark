"use client";

import React, { useMemo, useState } from "react";
import type { GraphEdge, GraphMotif, GraphVertex } from "@/lib/analytics";

interface Props {
  tenant: string;
  vertices: GraphVertex[];
  edges: GraphEdge[];
  motifs: GraphMotif[];
  compact?: boolean;
}

const COLS: Record<GraphVertex["type"], number> = {
  user: 92,
  role: 310,
  resource: 528,
};

export function TenantGraphCard({ tenant, vertices, edges, motifs, compact = false }: Props) {
  const tenantVertices = useMemo(
    () => vertices.filter((v) => v.tenantId === tenant),
    [vertices, tenant]
  );
  const tenantEdges = useMemo(
    () => edges.filter((e) => e.tenantId === tenant),
    [edges, tenant]
  );
  const tenantMotifs = useMemo(
    () => motifs.filter((m) => m.tenantId === tenant),
    [motifs, tenant]
  );

  const defaultSelected = `${tenant}:user:0`;
  const [selectedId, setSelectedId] = useState<string>(defaultSelected);

  const activeId = tenantVertices.some((v) => v.id === selectedId) ? selectedId : defaultSelected;
  const activeNode = tenantVertices.find((v) => v.id === activeId) ?? tenantVertices[0];

  const positions = useMemo(() => {
    const map = new Map<string, { x: number; y: number }>();
    const height = 270;
    const topY = 48;
    (["user", "role", "resource"] as const).forEach((kind) => {
      const group = tenantVertices
        .filter((v) => v.type === kind)
        .sort((a, b) => a.label.localeCompare(b.label));
      const step = group.length > 1 ? (height - 24) / (group.length - 1) : 0;
      const offsetY = kind === "role" ? 36 : kind === "resource" ? 18 : 0;
      const span = kind === "role" ? height - 96 : kind === "resource" ? height - 60 : height - 24;
      const localStep = group.length > 1 ? span / (group.length - 1) : 0;
      group.forEach((v, idx) => {
        map.set(v.id, { x: COLS[kind], y: topY + offsetY + idx * (localStep || step) });
      });
    });
    return map;
  }, [tenantVertices]);

  const connectedEdgeSet = useMemo(() => {
    const set = new Set<string>();
    if (!activeNode) return set;
    // Highlight direct edges and motif paths passing through activeNode
    tenantMotifs.forEach((m) => {
      if (m.userId === activeNode.id || m.roleId === activeNode.id || m.resourceId === activeNode.id) {
        set.add(`${m.userId}->${m.roleId}`);
        set.add(`${m.roleId}->${m.resourceId}`);
      }
    });
    tenantEdges.forEach((e) => {
      if (e.src === activeNode.id || e.dst === activeNode.id) {
        set.add(`${e.src}->${e.dst}`);
      }
    });
    return set;
  }, [activeNode, tenantEdges, tenantMotifs]);

  const activeMotifs = useMemo(() => {
    if (!activeNode) return [];
    return tenantMotifs.filter(
      (m) => m.userId === activeNode.id || m.roleId === activeNode.id || m.resourceId === activeNode.id
    );
  }, [activeNode, tenantMotifs]);

  return (
    <div className="card-surface p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-3 pb-4 border-b border-[rgba(17,24,39,0.08)]">
        <div>
          <h3 className="text-[15px] font-medium text-[#111827]">
            Graphe d&apos;accès isolé · <span className="font-mono-num text-[#0f766e]">{tenant}</span>
          </h3>
          <p className="text-[13px] text-[#6b7487] mt-0.5">
            Cliquez sur un sommet pour inspecter ses chemins HAS_ROLE → CAN_ACCESS et son score PageRank
          </p>
        </div>
        <div className="flex items-center gap-4 text-[12px] text-[#4b5565]">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-[#0f766e]" />
            Chemin actif
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-[#dc2626]" />
            Seuil d&apos;alerte (≥ 3)
          </span>
        </div>
      </div>

      <div className={`grid gap-5 mt-4 ${compact ? "grid-cols-1" : "grid-cols-1 xl:grid-cols-12"}`}>
        <div className={compact ? "" : "xl:col-span-8"}>
          <div className="rounded-[10px] bg-[#f8fafc] border border-[rgba(17,24,39,0.06)] p-3 overflow-x-auto">
            <svg viewBox="0 0 620 330" className="w-full h-auto min-w-[460px] select-none">
              <defs>
                <marker
                  id="arrow-muted"
                  viewBox="0 0 10 10"
                  refX="8"
                  refY="5"
                  markerWidth="5.5"
                  markerHeight="5.5"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#cbd5e1" />
                </marker>
                <marker
                  id="arrow-active"
                  viewBox="0 0 10 10"
                  refX="8"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#0f766e" />
                </marker>
              </defs>

              {/* Column headers */}
              <text x="92" y="20" textAnchor="middle" fontSize="11.5" fontWeight="500" fill="#6b7487">
                Utilisateurs (5)
              </text>
              <text x="310" y="20" textAnchor="middle" fontSize="11.5" fontWeight="500" fill="#6b7487">
                Rôles (3)
              </text>
              <text x="528" y="20" textAnchor="middle" fontSize="11.5" fontWeight="500" fill="#6b7487">
                Ressources (4)
              </text>

              {/* Edges */}
              {tenantEdges.map((edge) => {
                const s = positions.get(edge.src);
                const d = positions.get(edge.dst);
                if (!s || !d) return null;
                const key = `${edge.src}->${edge.dst}`;
                const isActive = connectedEdgeSet.has(key);
                const x1 = s.x + 56;
                const x2 = d.x - 58;
                const cx = (x1 + x2) / 2;
                return (
                  <path
                    key={key}
                    d={`M ${x1} ${s.y} C ${cx} ${s.y}, ${cx} ${d.y}, ${x2} ${d.y}`}
                    fill="none"
                    stroke={isActive ? "#0f766e" : "#cbd5e1"}
                    strokeWidth={isActive ? 2 : 1.15}
                    opacity={isActive ? 0.95 : 0.65}
                    markerEnd={isActive ? "url(#arrow-active)" : "url(#arrow-muted)"}
                    style={{ transition: "stroke 160ms ease, opacity 160ms ease" }}
                  />
                );
              })}

              {/* Vertices */}
              {tenantVertices.map((v) => {
                const pos = positions.get(v.id);
                if (!pos) return null;
                const isSelected = activeNode?.id === v.id;
                const fillMap: Record<GraphVertex["type"], string> = {
                  user: "#ffffff",
                  role: "#f1f5f9",
                  resource: "#ffffff",
                };
                const strokeColor = isSelected
                  ? "#0f766e"
                  : v.isAnomaly
                  ? "#dc2626"
                  : "rgba(17,24,39,0.16)";
                return (
                  <g
                    key={v.id}
                    transform={`translate(${pos.x}, ${pos.y})`}
                    onClick={() => setSelectedId(v.id)}
                    style={{ cursor: "pointer" }}
                  >
                    <rect
                      x={-56}
                      y={-17}
                      width={112}
                      height={34}
                      rx={8}
                      fill={isSelected ? "#e6f4f1" : fillMap[v.type]}
                      stroke={strokeColor}
                      strokeWidth={isSelected ? 2 : v.isAnomaly ? 1.5 : 1}
                    />
                    {v.isAnomaly && (
                      <circle cx={46} cy={-8} r={3.5} fill="#dc2626" />
                    )}
                    <text
                      x={0}
                      y={-1}
                      textAnchor="middle"
                      fontSize="11.5"
                      fontWeight={isSelected ? "600" : "500"}
                      fill="#111827"
                      fontFamily="var(--font-mono), Consolas, monospace"
                    >
                      {v.label}
                    </text>
                    <text
                      x={0}
                      y={11}
                      textAnchor="middle"
                      fontSize="9.5"
                      fill="#6b7487"
                      fontFamily="var(--font-mono), Consolas, monospace"
                    >
                      PR {v.pagerank.toFixed(2)} · deg {v.degree}
                    </text>
                  </g>
                );
              })}

              <text x="12" y="320" fontSize="10.5" fill="#6b7487">
                Relations : HAS_ROLE (utilisateurs → rôles) · CAN_ACCESS (rôles → ressources) · 1 composante connexe · 0 arête inter-tenant
              </text>
            </svg>
          </div>
        </div>

        {/* Selected Node Inspector */}
        {!compact && activeNode && (
          <div className="xl:col-span-4 flex flex-col justify-between rounded-[10px] bg-[#f8fafc] border border-[rgba(17,24,39,0.06)] p-4">
            <div>
              <div className="flex items-center justify-between gap-2 pb-3 border-b border-[rgba(17,24,39,0.08)]">
                <div>
                  <div className="text-[12px] text-[#6b7487]">Sommet sélectionné</div>
                  <div className="font-mono-num text-[15px] font-medium text-[#111827] mt-0.5">
                    {activeNode.id}
                  </div>
                </div>
                {activeNode.isAnomaly ? (
                  <span className="px-2 py-0.5 rounded-[6px] text-[12px] font-medium bg-[#fef2f2] text-[#dc2626] border border-[#fecaca]">
                    Alerte structurelle
                  </span>
                ) : (
                  <span className="px-2 py-0.5 rounded-[6px] text-[12px] font-medium bg-[#f1f5f9] text-[#4b5565]">
                    Normal
                  </span>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3 my-3.5">
                <div className="bg-white rounded-[8px] border border-[rgba(17,24,39,0.06)] p-2.5">
                  <div className="text-[11px] text-[#6b7487]">PageRank GraphX</div>
                  <div className="font-mono-num text-[18px] font-medium text-[#0f766e] mt-0.5">
                    {activeNode.pagerank.toFixed(4)}
                  </div>
                </div>
                <div className="bg-white rounded-[8px] border border-[rgba(17,24,39,0.06)] p-2.5">
                  <div className="text-[11px] text-[#6b7487]">Degré (in / out)</div>
                  <div className="font-mono-num text-[18px] font-medium text-[#111827] mt-0.5">
                    {activeNode.degree}{" "}
                    <span className="text-[12px] text-[#6b7487]">
                      ({activeNode.inDegree}/{activeNode.outDegree})
                    </span>
                  </div>
                </div>
                <div className="bg-white rounded-[8px] border border-[rgba(17,24,39,0.06)] p-2.5">
                  <div className="text-[11px] text-[#6b7487]">VertexId (Long)</div>
                  <div className="font-mono-num text-[14px] font-medium text-[#111827] mt-0.5">
                    #{activeNode.numericId}
                  </div>
                </div>
                <div className="bg-white rounded-[8px] border border-[rgba(17,24,39,0.06)] p-2.5">
                  <div className="text-[11px] text-[#6b7487]">Composante CC</div>
                  <div className="font-mono-num text-[14px] font-medium text-[#111827] mt-0.5">
                    #{activeNode.component}
                  </div>
                </div>
              </div>

              {activeNode.isAnomaly && (
                <div className="rounded-[8px] bg-[#fef2f2] border border-[#fecaca] px-3 py-2 text-[12px] text-[#991b1b] mb-3">
                  Motif : <span className="font-mono-num">{activeNode.anomalyReason}</span> — concentration d&apos;accès à auditer (indicateur structurel, non preuve de fraude).
                </div>
              )}

              <div className="text-[12px] text-[#4b5565] font-medium mb-1.5">
                Chemins associés ({activeMotifs.length})
              </div>
              <div className="space-y-1 max-h-[124px] overflow-y-auto pr-1">
                {activeMotifs.map((m, idx) => (
                  <div
                    key={idx}
                    className="font-mono-num text-[11.5px] text-[#4b5565] bg-white border border-[rgba(17,24,39,0.06)] rounded-[6px] px-2.5 py-1 flex items-center justify-between"
                  >
                    <span>{m.userId.split(":").slice(1).join(":")}</span>
                    <span className="text-[#94a3b8]">→</span>
                    <span>{m.roleId.split(":").slice(1).join(":")}</span>
                    <span className="text-[#94a3b8]">→</span>
                    <span className="text-[#111827]">{m.resourceId.split(":").slice(1).join(":")}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
