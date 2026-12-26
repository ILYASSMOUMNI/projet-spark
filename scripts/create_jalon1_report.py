"""Generate a publication-grade 7-page French report for Jalon 1 (Parties 1, 2 et 3).

Reads verified execution metrics and screenshots from report/evidence and report/screenshots,
produces a self-contained A4 HTML report with crisp vector SVGs and embedded images,
ready to be rendered to PDF via headless Chromium.
"""
from __future__ import annotations

import base64
import html
import io
import json
import re
import statistics
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "report" / "evidence"
OUT_HTML = ROOT / "report" / "Rapport_Jalon1_Parties123_Moumni_Lamrabet.html"
OUT_PDF = ROOT / "output" / "pdf" / "Rapport_Jalon1_Parties123_Moumni_Lamrabet.pdf"
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)


def load_json(name: str):
    return json.loads((E / name).read_text(encoding="utf-8-sig"))


def fr(val: float, digits: int = 2) -> str:
    return f"{val:,.{digits}f}".replace(",", "\u202f").replace(".", ",")


def fr_int(val: int) -> str:
    return f"{val:,}".replace(",", "\u202f")


def img_b64(rel_path: str, crop: tuple[int, int, int, int] | None = None) -> str:
    im = Image.open(ROOT / rel_path).convert("RGB")
    if crop is not None:
        im = im.crop(crop)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


# ---------------------------------------------------------------------------
# Load verified campaign data
# ---------------------------------------------------------------------------
RUN = (E / "integration_run.txt").read_text(encoding="utf-8").strip()
assert RUN == "verified_20261123_141754", f"Unexpected campaign: {RUN}"

bench = load_json("batch_comparable_benchmark.json")["times_seconds"]
dist = load_json("distance_benchmark_fresh_plans.json")

rdd_mean = statistics.mean(bench["rdd"])
df_mean = statistics.mean(bench["dataframe"])
rdd_df_speedup = rdd_mean / df_mean

udf_mean = dist["mean_seconds"]["udf"]
nat_mean = dist["mean_seconds"]["native"]
udf_nat_speedup = udf_mean / nat_mean

# Verified city metrics from 02_spark_rdd.ipynb.log & 03_spark_dataframe.ipynb.log
CITY_ROWS = [
    ("Fes", 481057.21, 2548, 188.80),
    ("Rabat", 475162.76, 2486, 191.14),
    ("Casablanca", 472498.54, 2500, 189.00),
    ("Tanger", 470467.56, 2480, 189.70),
    ("Marrakech", 451643.24, 2412, 187.25),
]
TOTAL_REV = sum(r[1] for r in CITY_ROWS)
TOTAL_DELIVERED = sum(r[2] for r in CITY_ROWS)
GLOBAL_BASKET = TOTAL_REV / TOTAL_DELIVERED

TOP5_RESTO = [
    ("R-018", 86),
    ("R-106", 80),
    ("R-135", 78),
    ("R-171", 77),
    ("R-014", 76),
]

# Parse exact category totals from 03_spark_dataframe.ipynb.log CELL 28
df_log = (E / "03_spark_dataframe.ipynb.log").read_text(encoding="utf-8")
cell28 = df_log.split("CELL 28")[1].split("CELL 30")[0]
city_cat_rows: list[tuple[str, str, float, int]] = []
cat_totals: dict[str, list[float | int]] = {}
for line in cell28.splitlines():
    m = re.match(r"\|(\w+)\s*\|([A-Za-z ]+?)\s*\|([\d.]+)\s*\|(\d+)\s*\|", line)
    if m:
        c, cat, rev, cnt = m.group(1), m.group(2).strip(), float(m.group(3)), int(m.group(4))
        city_cat_rows.append((c, cat, rev, cnt))
        if cat not in cat_totals:
            cat_totals[cat] = [0.0, 0]
        cat_totals[cat][0] += rev
        cat_totals[cat][1] += cnt

CAT_RANKED = sorted(cat_totals.items(), key=lambda kv: -kv[1][0])
TOP_CITY_CAT = sorted(city_cat_rows, key=lambda x: -x[2])[:6]

# Prepare crisp screenshot crops (originals untouched)
IMG_MASTER = img_b64("report/screenshots/part1/spark_master.png", (0, 0, 1245, 505))
IMG_RDD_DAG = img_b64("report/screenshots/part2/rdd_revenue_dag_full.png", (0, 0, 1255, 975))
IMG_RDD_JOBS = img_b64("report/screenshots/part2/rdd_jobs.png", (0, 0, 1245, 555))
IMG_SILVER_STAGES = img_b64("report/screenshots/part3/silver_write_dag_full.png", (0, 1185, 1255, 1442))
IMG_SQL_PLAN = img_b64("report/screenshots/part3/silver_sql_plan.png", (12, 58, 472, 2205))


# ---------------------------------------------------------------------------
# Vector SVG visual builders
# ---------------------------------------------------------------------------
def svg_architecture() -> str:
    return """
<svg viewBox="0 0 740 152" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
  <defs>
    <linearGradient id="gNavy" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0F2439"/><stop offset="100%" stop-color="#1D3E5E"/>
    </linearGradient>
    <linearGradient id="gTeal" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0D9488"/><stop offset="100%" stop-color="#0F766E"/>
    </linearGradient>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0D9488"/>
    </marker>
  </defs>

  <rect x="2" y="2" width="736" height="102" rx="9" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1"/>
  <text x="16" y="18" font-family="Segoe UI, Arial" font-size="8.3" font-weight="700" fill="#0D9488" letter-spacing="0.7">CHAÎNE ANALYTIQUE BATCH — PÉRIMÈTRE JALON 1 (PARTIES 1, 2 ET 3)</text>

  <!-- Box 1: Generator -->
  <rect x="16" y="27" width="144" height="66" rx="8" fill="#FFFFFF" stroke="#0F2439" stroke-width="1.3"/>
  <rect x="16" y="27" width="144" height="19" rx="8" fill="url(#gNavy)"/>
  <rect x="16" y="38" width="144" height="8" fill="#1D3E5E"/>
  <text x="88" y="40" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.4" font-weight="700" fill="#FFFFFF">1. Générateur</text>
  <text x="88" y="61" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.1" font-weight="600" fill="#0F2439">producer.py (--mode file)</text>
  <text x="88" y="75" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.5" fill="#475569">50 000 événements JSONL</text>
  <text x="88" y="86" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.3" fill="#64748B">+ 200 restaurants JSON</text>

  <line x1="162" y1="60" x2="190" y2="60" stroke="#0D9488" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Box 2: MinIO Bronze -->
  <rect x="194" y="27" width="148" height="66" rx="8" fill="#FFFFFF" stroke="#D97706" stroke-width="1.3"/>
  <rect x="194" y="27" width="148" height="19" rx="8" fill="#B45309"/>
  <rect x="194" y="38" width="148" height="8" fill="#B45309"/>
  <text x="268" y="40" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.4" font-weight="700" fill="#FFFFFF">2. MinIO · Couche Bronze</text>
  <text x="268" y="61" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" font-weight="600" fill="#0F2439">s3a://lake/bronze/</text>
  <text x="268" y="75" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.4" fill="#475569">history/orders_history.jsonl</text>
  <text x="268" y="86" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.3" fill="#64748B">reference/restaurants.json</text>

  <line x1="344" y1="60" x2="372" y2="60" stroke="#0D9488" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Box 3: Spark Cluster -->
  <rect x="376" y="27" width="176" height="66" rx="8" fill="#F0FDFA" stroke="#0D9488" stroke-width="1.6"/>
  <rect x="376" y="27" width="176" height="19" rx="8" fill="url(#gTeal)"/>
  <rect x="376" y="38" width="176" height="8" fill="#0F766E"/>
  <text x="464" y="40" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.4" font-weight="700" fill="#FFFFFF">3. Cluster Apache Spark 3.5.3</text>
  <text x="464" y="60" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.9" font-weight="600" fill="#0F2439">Master + 2 Workers (4 cœurs · 4 Gio)</text>
  <text x="464" y="74" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.4" fill="#0F766E">Partie 2 : SparkCore (RDD / DAG)</text>
  <text x="464" y="86" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.4" fill="#0F766E">Partie 3 : DataFrames / SQL / Catalyst</text>

  <line x1="554" y1="60" x2="582" y2="60" stroke="#0D9488" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Box 4: MinIO Silver -->
  <rect x="586" y="27" width="138" height="66" rx="8" fill="#FFFFFF" stroke="#0F2439" stroke-width="1.3"/>
  <rect x="586" y="27" width="138" height="19" rx="8" fill="url(#gNavy)"/>
  <rect x="586" y="38" width="138" height="8" fill="#1D3E5E"/>
  <text x="655" y="40" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8.4" font-weight="700" fill="#FFFFFF">4. MinIO · Couche Silver</text>
  <text x="655" y="61" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.8" font-weight="600" fill="#0F2439">silver/orders_history/</text>
  <text x="655" y="75" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.4" fill="#475569">Parquet Snappy · 5 villes</text>
  <text x="655" y="86" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.3" fill="#64748B">50 000 lignes enrichies</text>

  <!-- Supporting infrastructure strip -->
  <rect x="2" y="111" width="736" height="38" rx="8" fill="#F1F5F9" stroke="#CBD5E1" stroke-dasharray="4 3" stroke-width="1"/>
  <text x="16" y="133" font-family="Segoe UI, Arial" font-size="7.6" font-weight="700" fill="#475569">SOCLE DOCKER COMPOSE :</text>
  <rect x="148" y="118" width="172" height="24" rx="5" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="234" y="133" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.6" fill="#1E293B">Jupyter PySpark (8888 / UI 4040)</text>
  <rect x="330" y="118" width="194" height="24" rx="5" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="427" y="133" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.6" fill="#1E293B">Kafka 3.9.1 KRaft · topic orders (3 part.)</text>
  <rect x="534" y="118" width="190" height="24" rx="5" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="629" y="133" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.6" fill="#1E293B">Spark History Server (port 18080)</text>
</svg>
"""


def svg_city_and_top5() -> str:
    max_rev = 500000.0
    left_bars = []
    y = 34
    for idx, (city, rev, cnt, avg) in enumerate(CITY_ROWS):
        w = (rev / max_rev) * 192
        color = "#0D9488" if idx == 0 else "#1E4E79"
        left_bars.append(f"""
          <text x="8" y="{y+11}" font-family="Segoe UI, Arial" font-size="8.6" font-weight="600" fill="#0F2439">{city}</text>
          <rect x="74" y="{y}" width="196" height="15" rx="3" fill="#E2E8F0"/>
          <rect x="74" y="{y}" width="{w:.1f}" height="15" rx="3" fill="{color}"/>
          <text x="276" y="{y+11}" font-family="Segoe UI, Arial" font-size="8.2" font-weight="700" fill="#0F2439">{fr(rev, 2)} MAD</text>
        """)
        y += 24

    max_cnt = 95.0
    right_bars = []
    y = 34
    for idx, (rid, cnt) in enumerate(TOP5_RESTO):
        w = (cnt / max_cnt) * 175
        color = "#D97706" if idx == 0 else "#0F2439"
        right_bars.append(f"""
          <text x="382" y="{y+11}" font-family="Cascadia Code, Consolas, monospace" font-size="8.5" font-weight="700" fill="#0F2439">{rid}</text>
          <rect x="428" y="{y}" width="175" height="15" rx="3" fill="#E2E8F0"/>
          <rect x="428" y="{y}" width="{w:.1f}" height="15" rx="3" fill="{color}"/>
          <text x="610" y="{y+11}" font-family="Segoe UI, Arial" font-size="8.3" font-weight="700" fill="#0F2439">{cnt} livraisons</text>
        """)
        y += 24

    return f"""
<svg viewBox="0 0 700 162" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
  <rect x="0" y="0" width="356" height="160" rx="8" fill="#F8FAFC" stroke="#E2E8F0"/>
  <text x="10" y="19" font-family="Segoe UI, Arial" font-size="8.6" font-weight="700" fill="#0D9488">CA LIVRÉ PAR VILLE (MAD) — RDD reduceByKey</text>
  {''.join(left_bars)}

  <rect x="370" y="0" width="330" height="160" rx="8" fill="#F8FAFC" stroke="#E2E8F0"/>
  <text x="382" y="19" font-family="Segoe UI, Arial" font-size="8.6" font-weight="700" fill="#D97706">TOP 5 RESTAURANTS — RDD takeOrdered()</text>
  {''.join(right_bars)}
</svg>
"""


def svg_category_chart() -> str:
    max_rev = 400000.0
    bars = []
    y = 25
    palette = ["#0F2439", "#1B4369", "#0D9488", "#0F766E", "#2563EB", "#D97706", "#64748B"]
    for idx, (cat, (rev, cnt)) in enumerate(CAT_RANKED):
        w = (rev / max_rev) * 186
        bars.append(f"""
          <text x="8" y="{y+9.5}" font-family="Segoe UI, Arial" font-size="8.1" font-weight="600" fill="#0F2439">{cat}</text>
          <rect x="68" y="{y}" width="186" height="12.5" rx="3" fill="#E2E8F0"/>
          <rect x="68" y="{y}" width="{w:.1f}" height="12.5" rx="3" fill="{palette[idx]}"/>
          <text x="260" y="{y+9.5}" font-family="Segoe UI, Arial" font-size="7.7" font-weight="700" fill="#1E293B">{fr(rev, 0)} MAD</text>
          <text x="326" y="{y+9.5}" font-family="Segoe UI, Arial" font-size="7.3" fill="#64748B">({fr_int(cnt)})</text>
        """)
        y += 18.8
    return f"""
<svg viewBox="0 0 368 160" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
  <rect x="0" y="0" width="368" height="160" rx="8" fill="#F8FAFC" stroke="#E2E8F0"/>
  <text x="8" y="16" font-family="Segoe UI, Arial" font-size="8.1" font-weight="700" fill="#0D9488">CA TOTAL PAR CATÉGORIE (5 VILLES, 12 426 LIVRAISONS)</text>
  {''.join(bars)}
</svg>
"""


def svg_benchmarks() -> str:
    # Dedicated non-overlapping layout:
    # Labels: x=12..168 | Chart track: x=172..498 (width=326, max=3.1s) | Mean col: x=512..565 | Gain badge: x=578..686
    max_t = 3.1
    track_x = 172.0
    track_w = 326.0
    scale = track_w / max_t

    def row_svg(y: int, label: str, sub: str, mean: float, trials: list[float], color: str, badge: str | None = None) -> str:
        bw = mean * scale
        dots = "".join(
            f'<circle cx="{track_x + t * scale:.1f}" cy="{y+10}" r="3.2" fill="#FFFFFF" stroke="#0F2439" stroke-width="1.35"/>'
            for t in trials
        )
        if badge:
            badge_svg = f"""
              <rect x="578" y="{y}" width="108" height="19" rx="9.5" fill="#CCFBF1" stroke="#0D9488" stroke-width="1"/>
              <text x="632" y="{y+12.5}" text-anchor="middle" font-family="Segoe UI, Arial" font-size="8" font-weight="700" fill="#0F766E">{badge}</text>
            """
        else:
            badge_svg = f"""
              <text x="632" y="{y+12.5}" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.6" fill="#64748B">Référence</text>
            """
        val_color = "#0F766E" if badge else "#0F2439"
        return f"""
          <text x="12" y="{y+9}" font-family="Segoe UI, Arial" font-size="8.5" font-weight="700" fill="#0F2439">{label}</text>
          <text x="12" y="{y+19.5}" font-family="Segoe UI, Arial" font-size="7.1" fill="#64748B">{sub}</text>
          <rect x="{track_x:.0f}" y="{y+1.5}" width="{track_w:.0f}" height="17" rx="4" fill="#E2E8F0"/>
          <rect x="{track_x:.0f}" y="{y+1.5}" width="{bw:.1f}" height="17" rx="4" fill="{color}"/>
          {dots}
          <text x="564" y="{y+13}" text-anchor="end" font-family="Segoe UI, Arial" font-size="8.7" font-weight="700" fill="{val_color}">{fr(mean, 3)} s</text>
          {badge_svg}
        """

    grid_lines = ""
    for sec in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
        gx = track_x + sec * scale
        grid_lines += f"""
          <line x1="{gx:.1f}" y1="22" x2="{gx:.1f}" y2="136" stroke="#CBD5E1" stroke-dasharray="2 2" stroke-width="0.7"/>
          <text x="{gx:.1f}" y="147" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.2" fill="#64748B">{fr(sec, 1)} s</text>
        """

    return f"""
<svg viewBox="0 0 700 155" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
  <rect x="0" y="0" width="700" height="155" rx="8" fill="#F8FAFC" stroke="#E2E8F0"/>
  <text x="12" y="15" font-family="Segoe UI, Arial" font-size="8.1" font-weight="700" fill="#0D9488">TEMPS MOYENS (BARRES) ET 3 ESSAIS INDIVIDUELS (POINTS ○) — PLUS BAS = PLUS RAPIDE</text>
  <text x="564" y="15" text-anchor="end" font-family="Segoe UI, Arial" font-size="7.4" font-weight="700" fill="#475569">MOYENNE</text>
  <text x="632" y="15" text-anchor="middle" font-family="Segoe UI, Arial" font-size="7.4" font-weight="700" fill="#475569">ACCÉLÉRATION</text>
  {grid_lines}
  {row_svg(25, "CA par ville · RDD", "API bas niveau Python", rdd_mean, bench["rdd"], "#94A3B8")}
  {row_svg(52, "CA par ville · DataFrame", "Catalyst + Tungsten", df_mean, bench["dataframe"], "#0D9488", f"×{fr(rdd_df_speedup, 2)} plus rapide")}
  <line x1="12" y1="79" x2="688" y2="79" stroke="#CBD5E1" stroke-width="0.8"/>
  {row_svg(85, "distance_band · UDF Python", "Sérialisation JVM ↔ Python", udf_mean, dist["times_seconds"]["udf"], "#D97706")}
  {row_svg(112, "distance_band · Native", "when() / otherwise() JVM", nat_mean, dist["times_seconds"]["native"], "#0F2439", f"×{fr(udf_nat_speedup, 2)} plus rapide")}
</svg>
"""


# ---------------------------------------------------------------------------
# Running headers & footers
# ---------------------------------------------------------------------------
def header_footer(page_num: int, total: int = 7, section: str = "") -> tuple[str, str]:
    hdr = f"""
    <div class="page-header">
      <div class="ph-left"><span class="ph-dot"></span> EMSI · 5IASD 3 &nbsp;|&nbsp; Écosystème Big Data 2</div>
      <div class="ph-right">{html.escape(section)}</div>
    </div>
    """
    ftr = f"""
    <div class="page-footer">
      <div>Iliass Moumni · Houda Lamrabet &nbsp;—&nbsp; Plateforme Big Data SaaS Multi-Tenant (Jalon 1 : Parties 1–3)</div>
      <div class="pf-num">{page_num:02d} / {total:02d}</div>
    </div>
    """
    return hdr, ftr


p2_h, p2_f = header_footer(2, 7, "Partie 1 · Cluster et positionnement")
p3_h, p3_f = header_footer(3, 7, "Partie 2 · SparkCore (RDD) — Calculs métier")
p4_h, p4_f = header_footer(4, 7, "Partie 2 · Lineage, DAG Spark UI et shuffle")
p5_h, p5_f = header_footer(5, 7, "Partie 3 · Spark SQL, DataFrames et couche Silver")
p6_h, p6_f = header_footer(6, 7, "Partie 3 · Plan d’exécution Catalyst et Spark UI")
p7_h, p7_f = header_footer(7, 7, "Partie 3 · Benchmarks, comparatif API et bilan Jalon 1")

city_table_rows = "".join(
    f"""<tr>
      <td><strong>{c}</strong></td>
      <td class="num">{fr_int(cnt)}</td>
      <td class="num"><strong>{fr(rev, 2)}</strong></td>
      <td class="num">{fr(avg, 2)}</td>
      <td class="num">{fr(rev / TOTAL_REV * 100, 1)} %</td>
    </tr>"""
    for c, rev, cnt, avg in CITY_ROWS
)

top_cc_rows = "".join(
    f"""<tr>
      <td><strong>{c}</strong></td>
      <td><span class="pill-cat">{cat}</span></td>
      <td class="num"><strong>{fr(rev, 2)}</strong></td>
      <td class="num">{fr_int(cnt)}</td>
    </tr>"""
    for c, cat, rev, cnt in TOP_CITY_CAT
)

bench_table_rows = f"""
  <tr>
    <td><strong>CA · RDD</strong></td>
    <td class="mono" style="white-space:nowrap;">{" / ".join(fr(x, 3) for x in bench["rdd"])}</td>
    <td class="num"><strong>{fr(rdd_mean, 3)} s</strong></td>
    <td class="num muted">Réf.</td>
  </tr>
  <tr class="hl-row">
    <td><strong>CA · DataFrame</strong></td>
    <td class="mono" style="white-space:nowrap;">{" / ".join(fr(x, 3) for x in bench["dataframe"])}</td>
    <td class="num"><strong class="teal">{fr(df_mean, 3)} s</strong></td>
    <td class="num"><span class="badge-gain">×{fr(rdd_df_speedup, 2)}</span></td>
  </tr>
  <tr>
    <td><strong>Distance · UDF Python</strong></td>
    <td class="mono" style="white-space:nowrap;">{" / ".join(fr(x, 3) for x in dist["times_seconds"]["udf"])}</td>
    <td class="num"><strong>{fr(udf_mean, 3)} s</strong></td>
    <td class="num muted">Réf.</td>
  </tr>
  <tr class="hl-row">
    <td><strong>Distance · Native</strong></td>
    <td class="mono" style="white-space:nowrap;">{" / ".join(fr(x, 3) for x in dist["times_seconds"]["native"])}</td>
    <td class="num"><strong class="teal">{fr(nat_mean, 3)} s</strong></td>
    <td class="num"><span class="badge-gain">×{fr(udf_nat_speedup, 2)}</span></td>
  </tr>
"""

HTML_DOC = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8"/>
<title>Rapport Jalon 1 (Parties 1–3) — Plateforme Big Data SaaS Multi-Tenant</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 0;
  }}
  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #FFFFFF;
    font-family: 'Segoe UI', 'Calibri', Arial, sans-serif;
    color: #1E293B;
    font-size: 8.8pt;
    line-height: 1.40;
  }}

  /* Fixed A4 Pages */
  .page {{
    position: relative;
    width: 210mm;
    height: 297mm;
    padding: 14.5mm 13.5mm 14.5mm 13.5mm;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    background: #FFFFFF;
  }}
  .page:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}
  .cover-page {{
    padding: 0;
  }}

  /* Running Header & Footer */
  .page-header {{
    position: absolute;
    top: 6mm;
    left: 13.5mm;
    right: 13.5mm;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 2mm;
    border-bottom: 0.75pt solid #E2E8F0;
    font-size: 7.3pt;
    color: #64748B;
  }}
  .ph-left {{ font-weight: 600; color: #334155; display: flex; align-items: center; gap: 5px; }}
  .ph-dot {{ width: 6px; height: 6px; border-radius: 50%; background: #0D9488; display: inline-block; }}
  .ph-right {{ color: #0D9488; font-weight: 600; }}

  .page-footer {{
    position: absolute;
    bottom: 6mm;
    left: 13.5mm;
    right: 13.5mm;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 2mm;
    border-top: 0.9pt solid #0D9488;
    font-size: 7.2pt;
    color: #64748B;
  }}
  .pf-num {{
    font-weight: 700;
    color: #0F2439;
    background: #F1F5F9;
    padding: 1.5px 7px;
    border-radius: 9px;
  }}

  /* Cover Hero */
  .hero {{
    background: linear-gradient(135deg, #0B1B2B 0%, #143352 62%, #0F4C5C 100%);
    color: #FFFFFF;
    padding: 11mm 14mm 9.5mm 14mm;
    position: relative;
    overflow: hidden;
  }}
  .hero::after {{
    content: "";
    position: absolute;
    right: -35mm;
    top: -25mm;
    width: 105mm;
    height: 105mm;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(20,184,166,0.22) 0%, rgba(20,184,166,0) 70%);
  }}
  .hero-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 5.5mm;
    position: relative;
    z-index: 2;
  }}
  .emsi-badge {{
    display: inline-block;
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.25);
    padding: 3.5px 10px;
    border-radius: 20px;
    font-size: 7.5pt;
    font-weight: 600;
    letter-spacing: 0.85px;
    text-transform: uppercase;
    color: #CCFBF1;
  }}
  .jalon-pill {{
    display: inline-block;
    background: #0D9488;
    color: #FFFFFF;
    padding: 3.5px 11px;
    border-radius: 20px;
    font-size: 7.5pt;
    font-weight: 700;
    letter-spacing: 0.6px;
  }}
  .hero h1 {{
    margin: 0 0 2.5mm 0;
    font-size: 22pt;
    line-height: 1.14;
    font-weight: 700;
    letter-spacing: -0.3px;
    position: relative;
    z-index: 2;
  }}
  .hero-sub {{
    margin: 0 0 4.5mm 0;
    font-size: 10pt;
    color: #CBD5E1;
    font-weight: 400;
    position: relative;
    z-index: 2;
  }}
  .tech-strip {{
    display: flex;
    flex-wrap: nowrap;
    gap: 5px;
    margin-bottom: 5mm;
    position: relative;
    z-index: 2;
  }}
  .tech-chip {{
    background: rgba(15,36,57,0.65);
    border: 1px solid rgba(94,234,212,0.4);
    color: #99F6E4;
    padding: 2px 7.5px;
    border-radius: 4px;
    font-size: 7.3pt;
    font-weight: 600;
    white-space: nowrap;
  }}
  .meta-bar {{
    display: grid;
    grid-template-columns: 1.35fr 0.85fr 1fr;
    gap: 10px;
    background: rgba(255,255,255,0.08);
    border: 1px solid rgba(255,255,255,0.16);
    border-radius: 8px;
    padding: 7.5px 12px;
    position: relative;
    z-index: 2;
  }}
  .meta-k {{
    font-size: 6.7pt;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #94A3B8;
    margin-bottom: 1.5px;
  }}
  .meta-v {{
    font-size: 8.7pt;
    font-weight: 600;
    color: #FFFFFF;
    line-height: 1.28;
  }}

  .cover-body {{
    padding: 5.5mm 13.5mm 13mm 13.5mm;
  }}

  /* KPI Cards */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 3.8mm 0 3.8mm 0;
  }}
  .kpi-card {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #0D9488;
    border-radius: 7px;
    padding: 6.5px 8.5px;
  }}
  .kpi-card.amber {{ border-top-color: #D97706; }}
  .kpi-card.navy {{ border-top-color: #0F2439; }}
  .kpi-val {{
    font-size: 13.8pt;
    font-weight: 700;
    color: #0F2439;
    line-height: 1.15;
  }}
  .kpi-lbl {{
    font-size: 7.5pt;
    font-weight: 600;
    color: #0D9488;
    margin-top: 1.5px;
  }}
  .kpi-card.amber .kpi-lbl {{ color: #B45309; }}
  .kpi-card.navy .kpi-lbl {{ color: #1E3A5F; }}
  .kpi-sub {{
    font-size: 6.9pt;
    color: #64748B;
    margin-top: 1.5px;
  }}

  /* Section Titles */
  .part-tag {{
    display: inline-block;
    font-size: 7.1pt;
    font-weight: 700;
    letter-spacing: 0.95px;
    text-transform: uppercase;
    color: #0D9488;
    background: #F0FDFA;
    border: 1px solid #99F6E4;
    padding: 1.5px 8px;
    border-radius: 4px;
    margin-bottom: 2.5px;
  }}
  h2.page-title {{
    margin: 0 0 3.2mm 0;
    font-size: 16.2pt;
    font-weight: 700;
    color: #0F2439;
    letter-spacing: -0.25px;
    line-height: 1.16;
    padding-bottom: 1.8mm;
    border-bottom: 2px solid #0F2439;
  }}
  h3 {{
    margin: 3mm 0 1.5mm 0;
    font-size: 9.6pt;
    font-weight: 700;
    color: #0F2439;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  h3::before {{
    content: "";
    display: inline-block;
    width: 3.5px;
    height: 10.5px;
    background: #0D9488;
    border-radius: 2px;
  }}
  p {{
    margin: 0 0 2mm 0;
    text-align: justify;
  }}
  .lead {{
    font-size: 8.8pt;
    color: #334155;
    margin-bottom: 2.8mm;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 1.6mm 0 2.6mm 0;
    font-size: 7.9pt;
  }}
  th {{
    background: #0F2439;
    color: #FFFFFF;
    font-weight: 600;
    text-align: left;
    padding: 3.8px 6.5px;
    border: 0.5pt solid #0F2439;
  }}
  td {{
    padding: 3.5px 6.5px;
    border-bottom: 0.6pt solid #E2E8F0;
    vertical-align: top;
  }}
  tbody tr:nth-child(even) {{ background: #F8FAFC; }}
  tbody tr.total-row {{
    background: #EEF2F6 !important;
    font-weight: 700;
    border-top: 1.2pt solid #0F2439;
    border-bottom: 1.2pt solid #0F2439;
  }}
  tbody tr.hl-row {{
    background: #F0FDFA !important;
  }}
  th.num, td.num {{ text-align: right; white-space: nowrap; }}
  .mono {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 7.3pt; color: #0F2439; }}
  .teal {{ color: #0F766E; }}
  .muted {{ color: #64748B; }}

  /* Code Blocks */
  .code-box {{
    background: #0F172A;
    color: #E2E8F0;
    border-radius: 6px;
    border-left: 3.5px solid #14B8A6;
    padding: 5.5px 8.5px;
    margin: 1.6mm 0 2.4mm 0;
    font-family: 'Cascadia Code', 'Consolas', monospace;
    font-size: 7.1pt;
    line-height: 1.35;
    white-space: pre;
    overflow: hidden;
  }}
  .code-light {{
    background: #F8FAFC;
    color: #0F2439;
    border: 1px solid #CBD5E1;
    border-left: 3.5px solid #0F2439;
    border-radius: 6px;
    padding: 5px 7.5px;
    margin: 1.5mm 0 2.2mm 0;
    font-family: 'Cascadia Code', 'Consolas', monospace;
    font-size: 6.45pt;
    line-height: 1.29;
    white-space: pre;
    overflow: hidden;
  }}
  .kw {{ color: #38BDF8; font-weight: 600; }}
  .str {{ color: #34D399; }}
  .cm {{ color: #94A3B8; font-style: italic; }}
  .fn {{ color: #FBBF24; }}

  /* Callouts & Cards */
  .callout {{
    background: #F0FDFA;
    border: 1px solid #99F6E4;
    border-left: 3.5px solid #0D9488;
    border-radius: 6px;
    padding: 5.5px 8.5px;
    margin: 1.8mm 0;
    font-size: 7.9pt;
    line-height: 1.36;
  }}
  .callout.amber {{
    background: #FFFBEB;
    border-color: #FDE68A;
    border-left-color: #D97706;
  }}
  .callout.navy {{
    background: #F8FAFC;
    border-color: #CBD5E1;
    border-left-color: #0F2439;
  }}
  .callout-title {{
    font-weight: 700;
    color: #0F2439;
    margin-bottom: 2px;
    font-size: 8.2pt;
  }}
  .callout.amber .callout-title {{ color: #92400E; }}
  .callout .callout-title.teal-t {{ color: #0F766E; }}

  /* Grids */
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 9px;
    align-items: start;
  }}
  .grid-bench {{
    display: grid;
    grid-template-columns: 1.18fr 0.82fr;
    gap: 9px;
    align-items: start;
  }}
  .grid-plan {{
    display: grid;
    grid-template-columns: 56mm 1fr;
    gap: 10px;
    align-items: start;
  }}
  .grid-silver {{
    display: grid;
    grid-template-columns: 1.04fr 0.96fr;
    gap: 9px;
    align-items: start;
  }}

  /* Figures / Screenshots */
  .fig-card {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 4.5px;
    margin: 1.8mm 0 2mm 0;
    box-shadow: 0 1px 3px rgba(15,36,57,0.06);
  }}
  .fig-card img {{
    display: block;
    width: 100%;
    height: auto;
    border-radius: 4px;
    border: 0.5pt solid #E2E8F0;
  }}
  .fig-cap {{
    font-size: 7.2pt;
    color: #475569;
    margin-top: 3.5px;
    padding: 0 2px;
    line-height: 1.28;
  }}
  .fig-cap strong {{ color: #0F2439; }}

  /* Badges & Pills */
  .badge-gain {{
    display: inline-block;
    background: #CCFBF1;
    color: #0F766E;
    border: 0.8pt solid #0D9488;
    font-weight: 700;
    font-size: 7.3pt;
    padding: 0.5px 5.5px;
    border-radius: 10px;
  }}
  .pill-cat {{
    display: inline-block;
    background: #EFF6FF;
    color: #1E40AF;
    font-weight: 600;
    font-size: 7.2pt;
    padding: 0.5px 5.5px;
    border-radius: 4px;
  }}
  .pill-ok {{
    display: inline-block;
    background: #DCFCE7;
    color: #166534;
    font-weight: 700;
    font-size: 7.1pt;
    padding: 0.5px 5.5px;
    border-radius: 4px;
  }}

  .evidence-strip {{
    position: absolute;
    bottom: 13mm;
    left: 13.5mm;
    right: 13.5mm;
    background: #F8FAFC;
    border: 0.7pt solid #E2E8F0;
    border-radius: 5px;
    padding: 3.5px 8px;
    font-size: 6.95pt;
    color: #475569;
    line-height: 1.3;
  }}
  .evidence-strip strong {{ color: #0F2439; }}

  ul.clean {{
    margin: 0.8mm 0 1.2mm 0;
    padding-left: 13px;
  }}
  ul.clean li {{
    margin-bottom: 1.3mm;
    font-size: 7.75pt;
    line-height: 1.34;
  }}
  .step-card {{
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-left: 3px solid #0D9488;
    border-radius: 5px;
    padding: 4.2px 7px;
    margin-bottom: 1.8mm;
    font-size: 7.75pt;
    line-height: 1.33;
  }}
  .step-card.s2 {{ border-left-color: #2563EB; }}
  .step-card.s3 {{ border-left-color: #D97706; }}
  .step-card.s4 {{ border-left-color: #0F2439; background: #F0FDFA; border-color: #99F6E4; }}
  .step-hdr {{ font-weight: 700; color: #0F2439; font-size: 8pt; margin-bottom: 1px; }}
</style>
</head>
<body>

<!-- =================================================================== -->
<!-- PAGE 1 : COUVERTURE & SYNTHÈSE EXÉCUTIVE                            -->
<!-- =================================================================== -->
<section class="page cover-page">
  <div class="hero">
    <div class="hero-top">
      <span class="emsi-badge">EMSI · 5ème année · Écosystème Big Data 2 · 2026–2027</span>
      <span class="jalon-pill">JALON 1 · PARTIES 1, 2 &amp; 3</span>
    </div>
    <h1>Plateforme Big Data<br/>pour un SaaS multi-tenant</h1>
    <div class="hero-sub">Architecture distribuée, traitement batch SparkCore (RDD) et analytique structurée Spark SQL / DataFrames</div>
    <div class="tech-strip">
      <span class="tech-chip">Apache Spark 3.5.3</span>
      <span class="tech-chip">PySpark · Python 3.11</span>
      <span class="tech-chip">SparkCore RDD</span>
      <span class="tech-chip">Spark SQL · Catalyst</span>
      <span class="tech-chip">MinIO S3A · Parquet</span>
      <span class="tech-chip">Kafka 3.9.1 KRaft</span>
      <span class="tech-chip">Docker Compose</span>
    </div>
    <div class="meta-bar">
      <div>
        <div class="meta-k">Réalisé par</div>
        <div class="meta-v">Iliass Moumni<br/>Houda Lamrabet</div>
      </div>
      <div>
        <div class="meta-k">Classe &amp; Échéance</div>
        <div class="meta-v">5IASD 3<br/>29 novembre 2026</div>
      </div>
      <div>
        <div class="meta-k">Campagne vérifiée (UTC)</div>
        <div class="meta-v">23 novembre 2026<br/><span style="font-family:Consolas,monospace;font-size:7.5pt;color:#99F6E4;">{RUN}</span></div>
      </div>
    </div>
  </div>

  <div class="cover-body">
    <h3 style="margin-top:0;">Contexte et périmètre du Jalon 1</h3>
    <p class="lead">
      Dans un SaaS multi-tenant, l’exécution directe d’analyses lourdes sur PostgreSQL dégrade les temps de réponse transactionnels. Ce projet met en œuvre une <strong>chaîne analytique distribuée reproductible</strong> reposant sur Apache Spark, MinIO et Kafka. Ce rapport couvre exclusivement le <strong>Jalon 1 (Parties 1, 2 et 3)</strong> : mise en place du cluster Docker Compose, traitement batch bas niveau <strong>SparkCore (RDD)</strong> sur l’historique de commandes, puis industrialisation avec <strong>Spark SQL, DataFrames, Catalyst et persistance Parquet (couche Silver)</strong>.
    </p>

    {svg_architecture()}

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-val">50&nbsp;000</div>
        <div class="kpi-lbl">Événements historiques</div>
        <div class="kpi-sub">12&nbsp;426 livrés · 0 rejeté</div>
      </div>
      <div class="kpi-card navy">
        <div class="kpi-val">2,35&nbsp;M</div>
        <div class="kpi-lbl">CA livré total (MAD)</div>
        <div class="kpi-sub">5 villes · 200 restaurants</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-val">×{fr(rdd_df_speedup, 2)}</div>
        <div class="kpi-lbl">DataFrame vs RDD</div>
        <div class="kpi-sub">{fr(df_mean, 3)} s vs {fr(rdd_mean, 3)} s</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-val">×{fr(udf_nat_speedup, 2)}</div>
        <div class="kpi-lbl">Natif vs UDF Python</div>
        <div class="kpi-sub">{fr(nat_mean, 3)} s vs {fr(udf_mean, 3)} s</div>
      </div>
    </div>

    <h3>Sommaire du rapport (Jalon 1)</h3>
    <table>
      <thead>
        <tr>
          <th style="width:46px;">Page</th>
          <th style="width:142px;">Section</th>
          <th>Contenu technique et preuves associées</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>02</strong></td>
          <td><strong>Partie 1 · Cluster</strong></td>
          <td>Topologie Docker Compose (Master, 2 Workers, MinIO, Kafka, Jupyter), rôles Spark, limites de MapReduce, diagnostic d’allocation de ressources et capture Master UI.</td>
        </tr>
        <tr>
          <td><strong>03–04</strong></td>
          <td><strong>Partie 2 · SparkCore RDD</strong></td>
          <td>Ingestion JSONL depuis MinIO, CA &amp; panier moyen par ville, Top 5 restaurants, lineage <span class="mono">toDebugString()</span>, capture DAG/Stages Job 5, shuffle <span class="mono">reduceByKey</span> et tolérance aux pannes.</td>
        </tr>
        <tr>
          <td><strong>05–06</strong></td>
          <td><strong>Partie 3 · SQL &amp; Silver</strong></td>
          <td>Schémas <span class="mono">StructType</span> explicites, équivalence RDD/DataFrame/SQL, jointure broadcastée par catégorie, écriture Parquet partitionnée par ville, sortie <span class="mono">explain(True)</span> et plan Spark UI SQL.</td>
        </tr>
        <tr>
          <td><strong>07</strong></td>
          <td><strong>Benchmarks &amp; Bilan</strong></td>
          <td>UDF Python vs <span class="mono">when/otherwise</span> (<span class="mono">distance_band</span>), essais contrôlés, comparatif RDD/DataFrame/Dataset, reproductibilité, limites mesurées et perspectives Jalon 2.</td>
        </tr>
      </tbody>
    </table>

    <div class="callout navy" style="margin-top:2mm; padding:5px 8.5px; font-size:7.6pt;">
      <div class="callout-title" style="font-size:7.9pt;">Rigueur expérimentale et traçabilité</div>
      Toutes les mesures, sorties de journaux et captures Spark UI proviennent de la campagne archivée <span class="mono">{RUN}</span> (<span class="mono">report/evidence/</span> et <span class="mono">report/screenshots/</span>). Les temps rapportés sont des mesures locales reproductibles, sans extrapolation à de grands volumes. Les Parties 4, 5 et 6 (Streaming, Delta Lake, GraphFrames/GraphX) relèvent du Jalon 2.
    </div>
  </div>

  <div class="page-footer">
    <div>Iliass Moumni · Houda Lamrabet &nbsp;—&nbsp; Plateforme Big Data SaaS Multi-Tenant (Jalon 1 : Parties 1–3)</div>
    <div class="pf-num">01 / 07</div>
  </div>
</section>

<!-- =================================================================== -->
<!-- PAGE 2 : PARTIE 1 — CLUSTER, ARCHITECTURE & DIAGNOSTIC (1 PAGE MAX) -->
<!-- =================================================================== -->
<section class="page">
  {p2_h}
  <div style="margin-top:2.5mm;">
    <span class="part-tag">Partie 1 · Mise en place et positionnement</span>
    <h2 class="page-title">Cluster Spark, architecture et diagnostic</h2>
  </div>

  <p style="font-size:8.4pt; margin-bottom:2mm;">
    L’environnement est orchestré par <strong>Docker Compose</strong> autour d’un <strong>Spark Master 3.5.3</strong> (<span class="mono">spark://spark-master:7077</span>, UI publiée sur le port hôte <span class="mono">8081</span>), de <strong>deux Spark Workers</strong> (<span class="mono">saas-spark:3.5.3-python311</span>, 2 cœurs et 2 Gio chacun, soit 4 cœurs / 4 Gio au total), d’un serveur <strong>MinIO</strong> compatible S3 (ports <span class="mono">9000/9001</span>, bucket <span class="mono">lake</span>), d’un broker <strong>Kafka 3.9.1 en mode KRaft</strong> (topic <span class="mono">orders</span> à 3 partitions) et d’un conteneur <strong>Jupyter PySpark</strong> (<span class="mono">8888</span>, UI applicative <span class="mono">4040</span>), complétés par un <strong>History Server</strong> (<span class="mono">18080</span>).
  </p>

  <div class="grid-2" style="gap:8px; margin-bottom:1.5mm;">
    <div>
      <table style="margin:0; font-size:7.6pt;">
        <thead>
          <tr><th style="width:82px;">Composant</th><th>Rôle dans notre déploiement</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Driver (Jupyter)</strong></td><td>Exécute le code PySpark, construit le DAG/plan Catalyst, planifie les stages et collecte les résultats.</td></tr>
          <tr><td><strong>SparkContext</strong></td><td>Point d’entrée vers le cluster (<span class="mono">spark://spark-master:7077</span>) et interface d’allocation pour les RDD.</td></tr>
          <tr><td><strong>Cluster Manager</strong></td><td>Le Spark Master (mode standalone) suit l’état des Workers (<span class="mono">ALIVE</span>) et attribue cœurs et mémoire aux applications.</td></tr>
          <tr><td><strong>Workers &amp; Executors</strong></td><td>Les démons Workers lancent les JVM Executors (1 Gio) qui exécutent les tâches distribuées et les processus Python 3.11.</td></tr>
        </tbody>
      </table>
    </div>
    <div>
      <table style="margin:0; font-size:7.6pt;">
        <thead>
          <tr><th>Paramètre de session vérifié</th><th>Valeur observée</th></tr>
        </thead>
        <tbody>
          <tr><td>Version Spark / Hadoop S3A</td><td class="mono">3.5.3 / 3.3.4</td></tr>
          <tr><td>URL Master interne</td><td class="mono">spark://spark-master:7077</td></tr>
          <tr><td>Applications exécutées</td><td class="mono">SaaS_MultiTenant_RDD<br/>SaaS_MultiTenant_DataFrames</td></tr>
          <tr><td>Plafond par application</td><td><strong>2 cœurs · 1 Executor (1 Gio)</strong></td></tr>
          <tr><td><span class="mono">sc.defaultParallelism</span></td><td><strong>2</strong> (vérifié en Parties 2 &amp; 3)</td></tr>
          <tr><td>Python Driver / Executors</td><td class="mono">3.11.10 / 3.11.9</td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <div class="fig-card" style="margin:1.8mm 0;">
    <img src="{IMG_MASTER}" alt="Spark Master UI" style="max-height:70mm; object-fit:contain; background:#FFFFFF;"/>
    <div class="fig-cap">
      <strong>Figure 1. Capture réelle du Spark Master UI (<span class="mono">localhost:8081</span>).</strong> Deux Workers <span class="mono">ALIVE</span> annoncent 4 cœurs et 4,0 GiB cumulés ; l’application active <span class="mono">SaaS_MultiTenant_DataFrames</span> consomme 2 cœurs et 1024 MiB, laissant 2 cœurs libres pour la coexistence.
    </div>
  </div>

  <div class="grid-2" style="gap:8px; margin-top:2mm;">
    <div class="callout" style="margin:0; padding:5.5px 8px;">
      <div class="callout-title teal-t">Pourquoi Spark plutôt que MapReduce / Hadoop ?</div>
      <ul class="clean" style="margin-bottom:0;">
        <li><strong>Écritures disque intermédiaires :</strong> MapReduce matérialise chaque étape Map/Reduce sur HDFS. Dans notre projet, les calculs successifs sur les 50&nbsp;000 commandes (CA, panier moyen, Top 5, enrichissement, benchmarks) profitent de la <strong>persistance mémoire</strong> Spark (<span class="mono">606,3 KiB</span> en RAM pour <span class="mono">delivered</span>).</li>
        <li><strong>Inadéquation au flux rapproché :</strong> enchaîner des jobs batch MapReduce convient mal à l’exploitation du topic Kafka <span class="mono">orders</span>. Spark offre un <strong>moteur unifié</strong> (RDD, SQL, Streaming, graphes) sur le même cluster. [2]</li>
      </ul>
    </div>
    <div class="callout amber" style="margin:0; padding:5.5px 8px;">
      <div class="callout-title">Incident d’allocation diagnostiqué et correction minimale</div>
      <p style="font-size:7.65pt; line-height:1.34; margin-bottom:1.6mm;">
        Un contexte RDD inactif (<span class="mono">app-…-0005</span>) monopolisait les 4 cœurs du cluster : la session DataFrame (<span class="mono">app-…-0006</span>) restait en état <span class="mono">WAITING</span> (0 cœur) malgré l’affichage des schémas (sans action distribuée). Le port UI <span class="mono">4041</span> n’était qu’un symptôme de coexistence, non la cause du blocage.
      </p>
      <p style="font-size:7.65pt; line-height:1.34; margin-bottom:0;">
        <strong>Correction :</strong> arrêt ciblé du contexte RDD inactif, plafond à 2 cœurs/app et alignement de <span class="mono">PYSPARK_PYTHON=/opt/python311/bin/python3.11</span> sur les Workers. Les actions distribuées ont validé <strong>10</strong> (<span class="mono">range(10)</span>), <strong>50&nbsp;000</strong> commandes et <strong>200</strong> restaurants.
      </p>
    </div>
  </div>

  <div class="evidence-strip">
    <strong>Preuves locales (Partie 1) :</strong> <span class="mono">docker-compose.yml</span> · <span class="mono">report/screenshots/part1/spark_master.png</span> · <span class="mono">kafka_topic.txt</span> (3 partitions) · <span class="mono">resource_before.json</span> · <span class="mono">resource_after.json</span> · <span class="mono">resource_verification_restart.log</span>. Aucun volume MinIO supprimé.
  </div>
  {p2_f}
</section>

<!-- =================================================================== -->
<!-- PAGE 3 : PARTIE 2 — SPARKCORE (RDD) : ANALYSE DE L'HISTORIQUE       -->
<!-- =================================================================== -->
<section class="page">
  {p3_h}
  <div style="margin-top:2.5mm;">
    <span class="part-tag">Partie 2 · SparkCore et modèle RDD</span>
    <h2 class="page-title">Traitement batch RDD : CA, panier moyen et Top 5</h2>
  </div>

  <p>
    Le générateur <span class="mono">producer.py --mode file --n 50000</span> a produit le fichier historique <span class="mono">orders_history.jsonl</span> (<span class="mono">12&nbsp;551&nbsp;397</span> octets, ~12,55 Mo), déposé dans MinIO sous <span class="mono">s3a://lake/bronze/history/orders_history.jsonl</span>. L’application <span class="mono">SaaS_MultiTenant_RDD</span> (<span class="mono">app-20261123140557-0008</span>) charge le fichier sur <strong>2 partitions</strong> via <span class="mono">sc.textFile()</span>, parse chaque ligne JSON avec <span class="mono">json.loads</span> (<strong>50&nbsp;000 lignes valides, 0 rejetée</strong>) puis filtre les événements <span class="mono">DELIVERED</span>, conservant exactement <strong>12&nbsp;426 commandes livrées</strong>. Conformément au protocole batch, aucune déduplication métier n’est appliquée à ce stade (elle sera traitée en streaming au Jalon 2).
  </p>

  <div class="code-box"><span class="cm"># Ingestion, filtrage DELIVERED et agrégations RDD (02_spark_rdd.ipynb)</span>
orders    = sc.<span class="fn">textFile</span>(DATA_PATH).<span class="fn">map</span>(json.loads)
delivered = orders.<span class="fn">filter</span>(<span class="kw">lambda</span> o: o[<span class="str">"status"</span>] == <span class="str">"DELIVERED"</span>).<span class="fn">cache</span>()

<span class="cm"># 1) Chiffre d'affaires par ville (map + reduceByKey)</span>
revenue_by_city = delivered.<span class="fn">map</span>(<span class="kw">lambda</span> o: (o[<span class="str">"city"</span>], o[<span class="str">"amount_mad"</span>])).<span class="fn">reduceByKey</span>(<span class="kw">lambda</span> a, b: a + b)

<span class="cm"># 2) Panier moyen en un seul passage : couples (somme, compteur) puis division</span>
avg_basket = (delivered.<span class="fn">map</span>(<span class="kw">lambda</span> o: (o[<span class="str">"city"</span>], (o[<span class="str">"amount_mad"</span>], 1)))
              .<span class="fn">reduceByKey</span>(<span class="kw">lambda</span> a, b: (a[0] + b[0], a[1] + b[1]))
              .<span class="fn">mapValues</span>(<span class="kw">lambda</span> sc_: sc_[0] / sc_[1]))

<span class="cm"># 3) Top 5 des restaurants par volume livré</span>
top5 = (delivered.<span class="fn">map</span>(<span class="kw">lambda</span> o: (o[<span class="str">"restaurant_id"</span>], 1))
        .<span class="fn">reduceByKey</span>(<span class="kw">lambda</span> a, b: a + b).<span class="fn">takeOrdered</span>(5, key=<span class="kw">lambda</span> x: -x[1]))</div>

  <h3>Résultats agrégés par ville (commandes DELIVERED)</h3>
  <table>
    <thead>
      <tr>
        <th>Ville</th>
        <th class="num">Commandes livrées</th>
        <th class="num">Chiffre d’affaires (MAD)</th>
        <th class="num">Panier moyen (MAD)</th>
        <th class="num">Part du CA</th>
      </tr>
    </thead>
    <tbody>
      {city_table_rows}
      <tr class="total-row">
        <td>Total / Moyenne globale</td>
        <td class="num">{fr_int(TOTAL_DELIVERED)}</td>
        <td class="num">{fr(TOTAL_REV, 2)}</td>
        <td class="num">{fr(GLOBAL_BASKET, 2)}</td>
        <td class="num">100,0 %</td>
      </tr>
    </tbody>
  </table>

  <div style="margin: 2.5mm 0;">
    {svg_city_and_top5()}
  </div>

  <div class="grid-2" style="margin-top:2.2mm;">
    <div class="callout" style="margin:0;">
      <div class="callout-title teal-t">Lecture métier des indicateurs RDD</div>
      <p style="font-size:8pt; margin-bottom:1.5mm;">
        Le chiffre d’affaires est équilibré entre les 5 métropoles, avec <strong>Fes en tête (481&nbsp;057,21 MAD ; 2&nbsp;548 livraisons)</strong> et <strong>Rabat présentant le panier moyen le plus élevé (191,14 MAD)</strong>. L’écart entre la première et la dernière ville (Marrakech, 451&nbsp;643,24 MAD) reste modéré (+6,5 %).
      </p>
      <p style="font-size:8pt; margin-bottom:0;">
        Le calcul du panier moyen en <strong>un seul passage</strong> via des couples <span class="mono">(somme, 1)</span> réduit par clé évite une double lecture du jeu de données et ne déclenche qu’un unique shuffle.
      </p>
    </div>
    <div class="callout navy" style="margin:0;">
      <div class="callout-title">Top 5 restaurants et contrôles référentiels</div>
      <p style="font-size:8pt; margin-bottom:1.5mm;">
        L’action <span class="mono">takeOrdered(5, key=lambda x: -x[1])</span> extrait directement les 5 restaurants les plus actifs sans trier l’ensemble des clés sur le Driver : <strong>R-018 (86)</strong>, <strong>R-106 (80)</strong>, <strong>R-135 (78)</strong>, <strong>R-171 (77)</strong> et <strong>R-014 (76)</strong>.
      </p>
      <p style="font-size:8pt; margin-bottom:0;">
        Les contrôles complémentaires confirment <strong>200 restaurants distincts</strong> (exactement 40 par ville), tous présents dans les commandes, avec <strong>0 restaurant multi-ville</strong> et <strong>0 incohérence</strong>.
      </p>
    </div>
  </div>

  <div class="evidence-strip">
    <strong>Preuves locales (Partie 2) :</strong> <span class="mono">02_spark_rdd.ipynb</span> &amp; <span class="mono">02_spark_rdd.ipynb.log</span> (cellules 12–30) · <span class="mono">SaaS_MultiTenant_RDD_ui.json</span> · Temps action CA initial : <span class="mono">2,1232 s</span>, réexécution sur cache : <span class="mono">1,3184 s</span> (comparaison contrôlée p. 7).
  </div>
  {p3_f}
</section>

<!-- =================================================================== -->
<!-- PAGE 4 : PARTIE 2 (SUITE) — LINEAGE, DAG, SHUFFLE & TOLÉRANCE       -->
<!-- =================================================================== -->
<section class="page">
  {p4_h}
  <div style="margin-top:2.5mm;">
    <span class="part-tag">Partie 2 · Suite · Exécution distribuée</span>
    <h2 class="page-title">Lineage, DAG Spark UI, shuffle et tolérance aux pannes</h2>
  </div>

  <div class="grid-2" style="gap:9px; margin-bottom:1.5mm;">
    <div>
      <h3 style="margin-top:0;">Transformations paresseuses vs Actions</h3>
      <p style="font-size:8pt; margin-bottom:1.6mm;">
        Les <strong>transformations</strong> (<span class="mono">textFile</span>, <span class="mono">map</span>, <span class="mono">filter</span>, <span class="mono">reduceByKey</span>, <span class="mono">mapValues</span>) sont <em>paresseuses (lazy)</em> : elles enrichissent uniquement le graphe de dépendances (lineage) sans lancer de calcul. Seules les <strong>actions</strong> (<span class="mono">count</span>, <span class="mono">collect</span>, <span class="mono">takeOrdered</span>) soumettent un job au DAG Scheduler et matérialisent le résultat.
      </p>
      <div class="callout" style="margin:0; padding:5px 7.5px;">
        <div class="callout-title teal-t">Mécanisme du shuffle dans <span class="mono">reduceByKey</span></div>
        <p style="font-size:7.75pt; margin-bottom:0;">
          Contrairement à <span class="mono">groupByKey</span> qui transfère toutes les valeurs brutes sur le réseau, <strong><span class="mono">reduceByKey</span> applique une pré-agrégation locale (map-side combine)</strong> dans chaque partition du Stage 5, redistribue les sommes partielles par hachage de clé (<span class="mono">ShuffledRDD / partitionBy</span>) puis achève la réduction dans le Stage 6. La frontière de shuffle découpe donc le job en <strong>2 stages</strong> pour seulement <strong>463,0 octets</strong> échangés (5 clés de ville).
        </p>
      </div>
    </div>
    <div>
      <h3 style="margin-top:0;">Lineage réel (<span class="mono">toDebugString()</span> — cellule 26)</h3>
      <div class="code-light" style="font-size:6.15pt; line-height:1.25; margin-bottom:1.5mm;">(2) PythonRDD[14] at collect (revenue) []
 |  MapPartitionsRDD[13] at mapPartitions [PythonRDD.scala:160]
 |  ShuffledRDD[12] at partitionBy [NativeMethodAccessorImpl]
 +-(2) PairwiseRDD[11] at reduceByKey []
    |  PythonRDD[10] at reduceByKey []
    |  PythonRDD[8] [CachedPartitions: 2; Memory: 606.3 KiB]
    |  PythonRDD[5] at filter (DELIVERED) []
    |  MapPartitionsRDD[3] at textFile (.../orders_history.jsonl)
    |  HadoopRDD[2] at textFile (.../orders_history.jsonl)</div>
      <div class="callout navy" style="margin:0; padding:5px 7.5px;">
        <div class="callout-title">Tolérance aux pannes par Lineage</div>
        <p style="font-size:7.7pt; margin-bottom:0;">
          En cas de perte d’une partition en mémoire (panne Worker), Spark rejoue via le <strong>lineage</strong> les seules dépendances parentes depuis la source durable MinIO — sans réplication disque systématique. Le lineage ne remplace toutefois pas la conservation de cette source (ou d’un checkpoint). [2]
        </p>
      </div>
    </div>
  </div>

  <div class="fig-card" style="margin-top:1.5mm;">
    <img src="{IMG_RDD_DAG}" alt="DAG et Stages Job 5 Spark UI" style="max-height:86mm; object-fit:contain; background:#FFFFFF;"/>
    <div class="fig-cap">
      <strong>Figure 2. Capture réelle Spark UI — Job 5 (<span class="mono">SaaS_MultiTenant_RDD</span>, 2 stages).</strong> Le DAG met en évidence la frontière de shuffle entre le <strong>Stage 5</strong> (<span class="mono">textFile</span> + <span class="mono">reduceByKey</span> local, Input <span class="mono">606,3 KiB</span>, Shuffle Write <span class="mono">463,0 B</span>) et le <strong>Stage 6</strong> (<span class="mono">partitionBy</span> + <span class="mono">mapPartitions</span> + <span class="mono">collect</span>, Shuffle Read <span class="mono">463,0 B</span>). Durée totale : <span class="mono">2 s</span>.
    </div>
  </div>

  <div class="fig-card" style="margin-top:1.8mm;">
    <img src="{IMG_RDD_JOBS}" alt="Liste des Jobs RDD Spark UI" style="max-height:54mm; object-fit:contain; background:#FFFFFF;"/>
    <div class="fig-cap">
      <strong>Figure 3. Vue d’ensemble des 10 jobs complétés dans <span class="mono">SaaS_MultiTenant_RDD</span>.</strong> Correspondance directe entre chaque action et le nombre de stages (<span class="mono">count</span> : 1 stage ; <span class="mono">collect</span> après <span class="mono">reduceByKey</span> et <span class="mono">takeOrdered</span> : 2 stages ; Job 8 : 1 stage ignoré grâce à la réutilisation des fichiers de shuffle).
    </div>
  </div>

  <div class="evidence-strip">
    <strong>Preuves locales (Partie 2 · UI) :</strong> <span class="mono">report/screenshots/part2/rdd_revenue_dag_full.png</span> · <span class="mono">rdd_jobs.png</span> · <span class="mono">02_spark_rdd.ipynb.log</span> (cellule 26).
  </div>
  {p4_f}
</section>

<!-- =================================================================== -->
<!-- PAGE 5 : PARTIE 3 — DATAFRAMES, SQL, ENRICHISSEMENT & COUCHE SILVER -->
<!-- =================================================================== -->
<section class="page">
  {p5_h}
  <div style="margin-top:2.5mm;">
    <span class="part-tag">Partie 3 · Spark SQL et DataFrames</span>
    <h2 class="page-title">Schémas explicites, SQL, enrichissement et couche Silver</h2>
  </div>

  <p style="font-size:8.4pt; margin-bottom:2mm;">
    L’application <span class="mono">SaaS_MultiTenant_DataFrames</span> (<span class="mono">app-20261123141312-0010</span>) reprend et enrichit l’analyse historique avec l’API structurée. Les deux sources sont chargées avec un <strong><span class="mono">StructType</span> explicite sans inférence</strong> : 10 colonnes typées pour <span class="mono">orders_history.jsonl</span> (<span class="mono">StringType</span>, <span class="mono">DoubleType</span> pour <span class="mono">amount_mad/distance_km</span>, <span class="mono">IntegerType</span> pour <span class="mono">items_count</span>, <span class="mono">TimestampType</span> pour <span class="mono">event_time</span>) et 6 colonnes typées pour le référentiel <span class="mono">restaurants.json</span> (<span class="mono">restaurant_id</span>, <span class="mono">name</span>, <span class="mono">city</span>, <span class="mono">category</span>, <span class="mono">latitude</span>, <span class="mono">longitude</span>).
  </p>

  <div class="grid-2" style="gap:9px; margin-bottom:1mm;">
    <div>
      <div class="code-box" style="margin:0; font-size:6.65pt; line-height:1.32;"><span class="cm"># Équivalence API DataFrame et Spark SQL</span>
delivered_df.<span class="fn">createOrReplaceTempView</span>(<span class="str">"delivered_orders"</span>)
sql_rev = spark.<span class="fn">sql</span>(<span class="str">&quot;&quot;&quot;
  SELECT city,
         ROUND(SUM(amount_mad), 2) AS revenue_mad,
         COUNT(*)                  AS delivered_orders,
         ROUND(AVG(amount_mad), 2) AS avg_basket_mad
  FROM delivered_orders GROUP BY city
  ORDER BY revenue_mad DESC&quot;&quot;&quot;</span>)

<span class="cm"># Écriture Silver Parquet partitionnée par ville</span>
(silver.write.<span class="fn">mode</span>(<span class="str">"errorifexists"</span>)
 .<span class="fn">partitionBy</span>(<span class="str">"city"</span>)
 .<span class="fn">parquet</span>(<span class="str">"s3a://lake/silver/orders_history/"</span>))</div>
    </div>
    <div>
      <table style="margin:0; font-size:7.55pt;">
        <thead>
          <tr><th>Contrôle d’intégrité réalisé</th><th class="num">Résultat</th></tr>
        </thead>
        <tbody>
          <tr><td>Commandes / Restaurants chargés</td><td class="num"><strong>50&nbsp;000 / 200</strong></td></tr>
          <tr><td>Valeurs nulles (<span class="mono">order_id, rest_id, amount</span>)</td><td class="num"><span class="pill-ok">0</span></td></tr>
          <tr><td>Identifiants restaurants dupliqués</td><td class="num"><span class="pill-ok">0</span></td></tr>
          <tr><td>Références orphelines après jointure</td><td class="num"><span class="pill-ok">0</span></td></tr>
          <tr><td>Incohérences ville commande / référentiel</td><td class="num"><span class="pill-ok">0</span></td></tr>
          <tr><td>Égalité stricte CA : RDD = DataFrame = SQL</td><td class="num"><span class="pill-ok">True</span></td></tr>
          <tr><td>Relecture Parquet Silver (<span class="mono">orders_history</span>)</td><td class="num"><strong>50&nbsp;000 / 5 villes</strong></td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <h3>Enrichissement par jointure broadcastée : CA par ville et catégorie</h3>
  <p style="font-size:8.1pt; margin-bottom:1.5mm;">
    Une jointure gauche (<span class="mono">LeftOuter</span>) sur <span class="mono">restaurant_id</span> avec <span class="mono">broadcast(restaurants_df)</span> enrichit les 50&nbsp;000 commandes (nom, catégorie, coordonnées, <span class="mono">restaurant_city</span> conservée distincte pour auditer la cohérence). Les 35 couples ville × catégorie totalisent <strong>2&nbsp;350&nbsp;829,31 MAD</strong> :
  </p>

  <div class="grid-silver">
    <div>
      {svg_category_chart()}
    </div>
    <div>
      <table style="margin:0; font-size:7.6pt;">
        <thead>
          <tr><th>Top couples Ville</th><th>Catégorie</th><th class="num">CA (MAD)</th><th class="num">Livr.</th></tr>
        </thead>
        <tbody>
          {top_cc_rows}
        </tbody>
      </table>
      <div style="font-size:7pt; color:#64748B; margin-top:2.5px;">
        Top 6 des 35 couples ville/catégorie calculés (<span class="mono">03_spark_dataframe.ipynb.log</span>, cellule 28).
      </div>
    </div>
  </div>

  <h3>Persistance Parquet partitionnée dans MinIO et preuve d’écriture</h3>
  <div class="grid-2" style="gap:9px; align-items:stretch;">
    <div class="code-light" style="margin:0; font-size:6.1pt; line-height:1.26;"><span style="color:#0D9488;font-weight:700;"># mc ls --recursive local/lake/silver/orders_history/</span>
[14:16:07 UTC]    0B  _SUCCESS
[14:16:03 UTC] 173KiB city=Casablanca/part-00000-...snappy.parquet
[14:16:04 UTC]  95KiB city=Casablanca/part-00001-...snappy.parquet
[14:16:03 UTC] 171KiB city=Fes/part-00000-...snappy.parquet
[14:16:05 UTC]  95KiB city=Fes/part-00001-...snappy.parquet
[14:16:03 UTC] 170KiB city=Marrakech/part-00000-...snappy.parquet
[14:16:05 UTC]  92KiB city=Marrakech/part-00001-...snappy.parquet
[14:16:04 UTC] 167KiB city=Rabat/part-00000-...snappy.parquet
[14:16:05 UTC]  93KiB city=Rabat/part-00001-...snappy.parquet
[14:16:04 UTC] 171KiB city=Tanger/part-00000-...snappy.parquet
[14:16:06 UTC]  92KiB city=Tanger/part-00001-...snappy.parquet</div>
    <div class="callout" style="margin:0; padding:5.5px 8px;">
      <div class="callout-title teal-t">Compression colonnaire &amp; sécurité d’écriture</div>
      <p style="font-size:7.65pt; line-height:1.34; margin-bottom:1.8mm;">
        Le format <strong>Parquet Snappy</strong> réduit les 12,55 Mo de JSONL brut à <strong>1&nbsp;320,5 KiB (~1,29 Mo)</strong> sur 10 fichiers (2 partitions × 5 dossiers <span class="mono">city=...</span>), soit un facteur de compression proche de <strong>×9,7</strong> malgré l’ajout de 6 colonnes enrichies (<span class="mono">distance_band</span>, catégorie, coordonnées).
      </p>
      <p style="font-size:7.65pt; line-height:1.34; margin-bottom:0;">
        Le mode <span class="mono">errorifexists</span> évite tout écrasement silencieux ; la relecture confirme <strong>50&nbsp;000 lignes</strong> intactes et un <em>partition pruning</em> direct par ville.
      </p>
    </div>
  </div>

  <div class="fig-card" style="margin-top:2mm;">
    <img src="{IMG_SILVER_STAGES}" alt="Stage 113 écriture Parquet Silver" style="max-height:24mm; object-fit:contain; background:#FFFFFF;"/>
    <div class="fig-cap">
      <strong>Figure 4. Extrait Spark UI — Job 65 / Stage 113 (<span class="mono">parquet</span>).</strong> Écriture complète des 50&nbsp;000 lignes enrichies en 1 seul stage (2/2 tâches réussies, durée <span class="mono">12 s</span>, Input <span class="mono">3,6 MiB</span> en mémoire, Output <span class="mono">1&nbsp;320,5 KiB</span> Parquet sur MinIO).
    </div>
  </div>

  <div class="evidence-strip">
    <strong>Preuves locales (Partie 3 · Silver) :</strong> <span class="mono">03_spark_dataframe.ipynb.log</span> (cellules 12–28, 38–41, 49) · <span class="mono">minio_objects.txt</span> (lignes 363–373) · <span class="mono">silver_write_dag_full.png</span>.
  </div>
  {p5_f}
</section>

<!-- =================================================================== -->
<!-- PAGE 6 : PARTIE 3 (SUITE) — PLAN CATALYST explain(True) & SPARK UI  -->
<!-- =================================================================== -->
<section class="page">
  {p6_h}
  <div style="margin-top:2.5mm;">
    <span class="part-tag">Partie 3 · Suite · Optimiseur Catalyst &amp; Tungsten</span>
    <h2 class="page-title">Analyse commentée de explain(True) et plan Spark UI SQL</h2>
  </div>

  <div class="grid-plan">
    <div>
      <div class="fig-card" style="margin-top:0;">
        <img src="{IMG_SQL_PLAN}" alt="Spark UI SQL Plan Query 31" style="max-height:196mm; width:100%; object-fit:contain;"/>
        <div class="fig-cap">
          <strong>Figure 5. Capture réelle Spark UI SQL — Requête 31 (<span class="mono">18 s</span>, Job 65).</strong> Chaîne physique : <span class="mono">BroadcastExchange</span> → <span class="mono">BroadcastHashJoin</span> (<span class="mono">WholeStageCodegen</span>) → <span class="mono">InMemoryTableScan</span> (50&nbsp;000 lignes) → <span class="mono">Sort</span> → <span class="mono">WriteFiles</span> (10 fichiers, 5 partitions, 1&nbsp;320,5 KiB).
        </div>
      </div>
    </div>

    <div>
      <h3 style="margin-top:0;">Les 4 étapes observées dans <span class="mono">explain(True)</span></h3>

      <div class="step-card">
        <div class="step-hdr">1. Parsed Logical Plan (Analyse syntaxique)</div>
        Traduit l’expression DataFrame en arbre logique non résolu : <span class="mono">Join UsingJoin(LeftOuter, [restaurant_id])</span> entre l’alias <span class="mono">o</span> (relation JSON) et l’alias <span class="mono">r</span> portant l’indication <span class="mono">ResolvedHint(strategy=broadcast)</span>.
      </div>

      <div class="step-card s2">
        <div class="step-hdr">2. Analyzed Logical Plan (Résolution du catalogue)</div>
        Résout les identifiants internes d’attributs (<span class="mono">#0..#9</span> commandes, <span class="mono">#20..#25</span> restaurants), vérifie la compatibilité des types (<span class="mono">string = string</span>) et explicite la projection de sortie.
      </div>

      <div class="step-card s3">
        <div class="step-hdr">3. Optimized Logical Plan (Règles Catalyst)</div>
        Supprime les alias intermédiaires, propage le hint (<span class="mono">rightHint=broadcast</span>) et injecte un <strong>predicate pushdown</strong> <span class="mono">Filter isnotnull(restaurant_id#20)</span> sur le référentiel avant la jointure.
      </div>

      <div class="step-card s4">
        <div class="step-hdr">4. Physical Plan — Stratégie <span class="mono">BroadcastHashJoin</span></div>
        Catalyst choisit <strong><span class="mono">BroadcastHashJoin (LeftOuter, BuildRight)</span></strong> au lieu d’un <span class="mono">SortMergeJoin</span>. Les 200 restaurants sont diffusés en table de hachage via <span class="mono">BroadcastExchange</span> : <strong>aucun shuffle global</strong> n’est requis sur les 50&nbsp;000 commandes !
      </div>

      <h3>Sortie réelle de <span class="mono">explain(True)</span> (cellule 43)</h3>
      <div class="code-light" style="font-size:6.15pt; line-height:1.25;"><span style="color:#0D9488;font-weight:700;">== Parsed Logical Plan ==</span>
'Join UsingJoin(LeftOuter, [restaurant_id])
:- SubqueryAlias o
:  +- Relation [order_id#0, restaurant_id#1, ..., event_time#9] json
+- SubqueryAlias r
   +- ResolvedHint (strategy=broadcast)
      +- LogicalRDD [restaurant_id#20, ..., longitude#25], false

<span style="color:#2563EB;font-weight:700;">== Analyzed Logical Plan ==</span>
Project [restaurant_id#1, order_id#0, ..., longitude#25]
+- Join LeftOuter, (restaurant_id#1 = restaurant_id#20)
   :- SubqueryAlias o +- Relation [...] json
   +- SubqueryAlias r +- ResolvedHint (strategy=broadcast)

<span style="color:#B45309;font-weight:700;">== Optimized Logical Plan ==</span>
Project [restaurant_id#1, order_id#0, ..., longitude#25]
+- Join LeftOuter, (restaurant_id#1 = restaurant_id#20), rightHint=(broadcast)
   :- Relation [...] json
   +- Filter isnotnull(restaurant_id#20)
      +- LogicalRDD [restaurant_id#20, ..., longitude#25], false

<span style="color:#0F2439;font-weight:700;">== Physical Plan ==</span>
AdaptiveSparkPlan isFinalPlan=false
+- Project [restaurant_id#1, order_id#0, ..., longitude#25]
   +- BroadcastHashJoin [restaurant_id#1], [restaurant_id#20], LeftOuter, BuildRight
      :- FileScan json [...] [s3a://lake/bronze/history/orders_history.jsonl]
      +- BroadcastExchange HashedRelationBroadcastMode(List(input[0, string, false]))
         +- Filter isnotnull(restaurant_id#20)
            +- Scan ExistingRDD[restaurant_id#20, ..., longitude#25]</div>

      <div class="callout navy" style="margin-top:1.8mm; padding:5px 8px;">
        <div class="callout-title">Synergie Catalyst + Tungsten / WholeStageCodegen</div>
        <p style="font-size:7.65pt; line-height:1.34; margin-bottom:0;">
          <strong>Catalyst</strong> réécrit les requêtes relationnelles (élagage de colonnes, poussée de prédicats, choix de jointure). <strong>Tungsten</strong> et <strong>WholeStageCodegen</strong> (visibles sur la Figure 5) fusionnent plusieurs opérateurs en une boucle Java compilée à la volée, exploitant un format binaire compact hors-GC — un levier inaccessible aux lambdas Python opaques des RDD. [3]
        </p>
      </div>
    </div>
  </div>

  <div class="evidence-strip">
    <strong>Preuves locales (Partie 3 · Plan) :</strong> <span class="mono">03_spark_dataframe.ipynb.log</span> (cellule 43) · <span class="mono">report/screenshots/part3/silver_sql_plan.png</span> · <span class="mono">SaaS_MultiTenant_DataFrames_ui.json</span>.
  </div>
  {p6_f}
</section>

<!-- =================================================================== -->
<!-- PAGE 7 : PARTIE 3 (FIN) — UDF VS NATIF, COMPARATIF API & BILAN      -->
<!-- =================================================================== -->
<section class="page">
  {p7_h}
  <div style="margin-top:2.5mm;">
    <span class="part-tag">Partie 3 · Fin &amp; Bilan Jalon 1</span>
    <h2 class="page-title">UDF vs Natif, benchmarks, comparatif API et conclusion</h2>
  </div>

  <p style="font-size:8.35pt; margin-bottom:1.8mm;">
    La colonne métier <span class="mono">distance_band</span> classe chaque livraison selon <span class="mono">distance_km</span> : <strong>court</strong> (<span class="mono">&lt; 2 km</span>), <strong>moyen</strong> (<span class="mono">2 ≤ d ≤ 5 km</span>), <strong>long</strong> (<span class="mono">&gt; 5 km</span>) et <span class="mono">null</span> si absent. Les deux implémentations — <strong>UDF Python</strong> vs expression native <strong><span class="mono">F.when() / F.otherwise()</span></strong> — donnent des effectifs strictement identiques : <strong>5&nbsp;132 court</strong> (10,3 %), <strong>10&nbsp;398 moyen</strong> (20,8 %) et <strong>34&nbsp;470 long</strong> (68,9 %), avec tests unitaires sur les bornes critiques (<span class="mono">null</span>, <span class="mono">1,99</span>, <span class="mono">2,0</span>, <span class="mono">5,0</span>, <span class="mono">5,01</span>).
  </p>

  <div style="margin: 1mm 0 2mm 0;">
    {svg_benchmarks()}
  </div>

  <div class="grid-bench" style="margin-bottom:1.5mm;">
    <div>
      <table style="margin:0; font-size:7.65pt;">
        <thead>
          <tr><th>Calcul / API</th><th>3 essais mesurés (s)</th><th class="num">Moy.</th><th class="num">Gain</th></tr>
        </thead>
        <tbody>
          {bench_table_rows}
        </tbody>
      </table>
      <p style="font-size:7pt; color:#64748B; margin-top:2.5px; margin-bottom:0; line-height:1.3;">
        <strong>Protocole contrôlé :</strong> mêmes entrées en cache, même Executor 2 cœurs, échauffement, plans reconstruits à chaque essai et ordre alterné. (La boucle initiale du notebook réutilisait un plan adaptatif : seuls les JSON corrigés font foi.)
      </p>
    </div>
    <div class="callout amber" style="margin:0; padding:5px 7.5px;">
      <div class="callout-title">Pourquoi le natif surclasse l’UDF (×{fr(udf_nat_speedup, 2)}) ?</div>
      <ul class="clean" style="margin-bottom:0;">
        <li><strong>Coût JVM ↔ Python :</strong> une UDF sérialise chaque ligne hors JVM, la transfère vers le worker Python par socket/pipe, puis désérialise le retour.</li>
        <li><strong>Opacité pour Catalyst :</strong> l’optimiseur ne peut ni inspecter ni compiler une UDF Python ; <span class="mono">when/otherwise</span> s’exécute nativement dans Tungsten/WholeStageCodegen.</li>
      </ul>
    </div>
  </div>

  <h3>Comparatif synthétique : RDD vs DataFrame vs Dataset[T]</h3>
  <table style="font-size:7.6pt; margin-bottom:2mm;">
    <thead>
      <tr>
        <th style="width:76px;">API Spark</th>
        <th style="width:124px;">Typage</th>
        <th>Optimisation Catalyst / Tungsten</th>
        <th style="width:118px;">PySpark / Scala</th>
        <th style="width:118px;">Usage adapté</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>RDD</strong></td>
        <td>Objets dynamiques (sans schéma)</td>
        <td>Aucune optimisation relationnelle ; lambdas Python opaques ; shuffle manuel.</td>
        <td>PySpark, Scala, Java</td>
        <td>Données non structurées, contrôle bas niveau.</td>
      </tr>
      <tr class="hl-row">
        <td><strong>DataFrame</strong></td>
        <td>Schéma explicite (<span class="mono">StructType</span>) à l’exécution</td>
        <td><strong>Complète :</strong> plans Catalyst, <span class="mono">BroadcastHashJoin</span>, mémoire Tungsten et <span class="mono">WholeStageCodegen</span>.</td>
        <td>PySpark, Scala, Java, SQL</td>
        <td><strong>Recommandé en PySpark</strong> (ETL, SQL, Parquet).</td>
      </tr>
      <tr>
        <td><strong>Dataset[T]</strong></td>
        <td>Typé à la <strong>compilation</strong> (case classes / beans)</td>
        <td>Catalyst + encodeurs spécialisés (surcoût mineur pour les lambdas typées).</td>
        <td><strong>Scala / Java uniquement</strong> (absent en PySpark) [3]</td>
        <td>Pipelines JVM exigeant un typage statique fort.</td>
      </tr>
    </tbody>
  </table>

  <div class="grid-2" style="gap:9px; margin-top:2mm;">
    <div class="callout" style="margin:0; padding:5.5px 8px;">
      <div class="callout-title teal-t">Conclusion Jalon 1 &amp; perspectives Jalon 2</div>
      <p style="font-size:7.65pt; line-height:1.34; margin-bottom:1.5mm;">
        Les <strong>Parties 1, 2 et 3</strong> sont intégralement validées : cluster opérationnel et diagnostiqué, agrégations RDD vérifiées par DAG/lineage, enrichissement DataFrame/SQL cohérent à 100 % et couche Silver Parquet partitionnée dans MinIO. Les gains confirment l’avantage des API structurées (<strong>×{fr(rdd_df_speedup, 2)}</strong>) et natives (<strong>×{fr(udf_nat_speedup, 2)}</strong>).
      </p>
      <p style="font-size:7.65pt; line-height:1.34; margin-bottom:0;">
        <strong>Limites &amp; suite :</strong> POC batch local (50&nbsp;000 événements, 1 hôte). Le <strong>Jalon 2</strong> traitera le flux temps réel Kafka (Structured Streaming, watermark, Delta Lake) et les graphes multi-tenant (GraphFrames / GraphX).
      </p>
    </div>
    <div class="callout navy" style="margin:0; padding:5.5px 8px;">
      <div class="callout-title">Reproductibilité, versions &amp; références</div>
      <p style="font-size:7.45pt; line-height:1.33; margin-bottom:1.6mm;">
        <strong>Stack figée :</strong> Spark/PySpark <span class="mono">3.5.3</span> · Scala <span class="mono">2.12.18</span> · Hadoop &amp; <span class="mono">hadoop-aws 3.3.4</span> · AWS SDK <span class="mono">1.12.262</span> · Kafka <span class="mono">3.9.1</span> · Python <span class="mono">3.11.10 / 3.11.9</span> · History Server (<span class="mono">localhost:18080</span>).
      </p>
      <p style="font-size:7.15pt; color:#475569; margin-bottom:0; line-height:1.32;">
        <strong>[1]</strong> Sujet EMSI, « Projet SaaS Multi Tenant », 2026–2027, sections 3.1–3.3 et 4.1.<br/>
        <strong>[2]</strong> Apache Spark, <em>RDD Programming Guide (3.5)</em> : spark.apache.org/docs/3.5.6/rdd-programming-guide.html.<br/>
        <strong>[3]</strong> Apache Spark, <em>SQL, DataFrames &amp; Datasets</em> : spark.apache.org/docs/3.5.6/sql-programming-guide.html.
      </p>
    </div>
  </div>

  <div class="evidence-strip">
    <strong>Preuves locales (Benchmarks &amp; Archive) :</strong> <span class="mono">batch_comparable_benchmark.json</span> · <span class="mono">distance_benchmark_fresh_plans.json</span> · <span class="mono">distance_boundaries.json</span> · <span class="mono">spark_history.png</span> · Campagne <span class="mono">{RUN}</span>.
  </div>
  {p7_f}
</section>

</body>
</html>
"""

OUT_HTML.write_text(HTML_DOC, encoding="utf-8")
print(f"Generated HTML: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
print(f"Metrics -> RDD/DF: {rdd_mean:.3f}s vs {df_mean:.3f}s ({rdd_df_speedup:.2f}x) | UDF/Native: {udf_mean:.3f}s vs {nat_mean:.3f}s ({udf_nat_speedup:.2f}x)")
