"""Generate crisp 300-DPI light-theme charts and cropped screenshots for the LaTeX presentation."""
from __future__ import annotations

import json
import statistics
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "report" / "evidence"
ASSETS = ROOT / "presentation" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def load_json(name: str):
    return json.loads((E / name).read_text(encoding="utf-8-sig"))


plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Arial"]
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8

# 1. Benchmarks chart (RDD vs DataFrame & UDF vs Native) - light, airy, easy to read
bench = load_json("batch_comparable_benchmark.json")["times_seconds"]
dist = load_json("distance_benchmark_fresh_plans.json")
rdd_m = statistics.mean(bench["rdd"])
df_m = statistics.mean(bench["dataframe"])
udf_m = dist["mean_seconds"]["udf"]
nat_m = dist["mean_seconds"]["native"]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.6), dpi=300, facecolor="#FAFBFC")
for ax in (ax1, ax2):
    ax.set_facecolor("#FFFFFF")
    ax.grid(axis="y", linestyle="--", alpha=0.5, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_ylim(0, 3.1)
    ax.tick_params(colors="#334155", labelsize=9.5)

bars1 = ax1.bar(["RDD\n(SparkCore)", "DataFrame\n(Spark SQL)"], [rdd_m, df_m],
                color=["#94A3B8", "#0F766E"], width=0.5, zorder=3)
ax1.set_title("Calcul CA par ville (moy. 3 essais)", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
ax1.set_ylabel("Temps moyen (secondes)", fontsize=9.5, color="#475569")
for b, val in zip(bars1, [rdd_m, df_m]):
    ax1.text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.3f} s".replace(".", ","),
             ha="center", va="bottom", fontsize=10, fontweight="bold", color="#0F172A")
ax1.annotate(f"×{rdd_m/df_m:.2f} plus rapide".replace(".", ","),
             xy=(1, df_m + 0.35), xytext=(0.55, 2.55),
             ha="center", fontsize=9.5, fontweight="bold", color="#0F766E",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F0FDFA", edgecolor="#0F766E", lw=1.1),
             arrowprops=dict(arrowstyle="->", color="#0F766E", lw=1.4))

bars2 = ax2.bar(["UDF Python\n(distance_band)", "Expression native\n(when / otherwise)"], [udf_m, nat_m],
                color=["#D97706", "#0284C7"], width=0.5, zorder=3)
ax2.set_title("Catégorie distance_band (moy. 3 essais)", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
for b, val in zip(bars2, [udf_m, nat_m]):
    ax2.text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.3f} s".replace(".", ","),
             ha="center", va="bottom", fontsize=10, fontweight="bold", color="#0F172A")
ax2.annotate(f"×{udf_m/nat_m:.2f} plus rapide".replace(".", ","),
             xy=(1, nat_m + 0.35), xytext=(0.55, 2.55),
             ha="center", fontsize=9.5, fontweight="bold", color="#0369A1",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F0F9FF", edgecolor="#0284C7", lw=1.1),
             arrowprops=dict(arrowstyle="->", color="#0284C7", lw=1.4))

plt.tight_layout(pad=1.6)
fig.savefig(ASSETS / "bench_light.png", dpi=300, facecolor="#FAFBFC")
plt.close(fig)

# 2. Kafka Recovery Offsets chart - light, crystal clear
fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=300, facecolor="#FAFBFC")
ax.set_facecolor("#FFFFFF")
ax.grid(axis="y", linestyle="--", alpha=0.5, color="#CBD5E1", zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

parts = ["Partition 0", "Partition 1", "Partition 2"]
before = [647, 673, 687]
after = [1439, 1460, 1510]
x = [0, 1, 2]
w = 0.34
b1 = ax.bar([i - w/2 for i in x], before, width=w, color="#94A3B8", label="Avant arrêt (offsets/3) — Total 2 007", zorder=3)
b2 = ax.bar([i + w/2 for i in x], after, width=w, color="#0F766E", label="Après reprise (offsets/7) — Total 4 409", zorder=3)
for b in b1:
    ax.text(b.get_x() + b.get_width()/2, b.get_height() + 30, f"{int(b.get_height())}",
            ha="center", va="bottom", fontsize=9.5, color="#475569", fontweight="bold")
for b in b2:
    ax.text(b.get_x() + b.get_width()/2, b.get_height() + 30, f"{int(b.get_height())}",
            ha="center", va="bottom", fontsize=9.5, color="#0F766E", fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(parts, fontsize=10, color="#0F172A")
ax.set_ylabel("Prochain offset à lire", fontsize=9.5, color="#475569")
ax.set_ylim(0, 1850)
ax.set_title("Progression des offsets après coupure de 2 min (2 400 messages)", fontsize=10.5, fontweight="bold", color="#0F172A", pad=10)
ax.legend(frameon=True, facecolor="#F8FAFC", edgecolor="#E2E8F0", fontsize=8.5, loc="upper left")
plt.tight_layout(pad=1.2)
fig.savefig(ASSETS / "offsets_light.png", dpi=300, facecolor="#FAFBFC")
plt.close(fig)

# 3. Clean cropped screenshots for slides
Image.open(ROOT / "report/screenshots/part1/spark_master.png").crop((0, 0, 1245, 505)).save(ASSETS / "spark_master_crop.png")
Image.open(ROOT / "report/screenshots/part2/rdd_revenue_dag_full.png").crop((0, 0, 1255, 975)).save(ASSETS / "rdd_dag_crop.png")
Image.open(ROOT / "report/screenshots/part3/silver_sql_plan.png").crop((12, 58, 472, 1340)).save(ASSETS / "sql_plan_top.png")

print("Generated presentation assets in:", ASSETS)
