#!/usr/bin/env python3
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

PLT = Path.home() / "workspace/DataComm-Project/plots"
fig, ax = plt.subplots(figsize=(11, 5.2), dpi=300)
ax.set_xlim(0, 11); ax.set_ylim(0, 5.2); ax.axis("off")

def box(x, y, w, h, title, body, fc="#e8f1fa", ec="#1f4e79"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", fc=fc, ec=ec, lw=1.8))
    ax.text(x + w/2, y + h - 0.28, title, ha="center", va="top", fontsize=9.5, fontweight="bold", color=ec)
    ax.text(x + w/2, y + h/2 - 0.12, body, ha="center", va="center", fontsize=8.2, color="#222222")

def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.6, color="#333333"))

ax.text(5.5, 4.92, "MANET Experimental Architecture (ns-3 Optimized Pipeline)", ha="center", fontsize=12, fontweight="bold", color="#111111")

box(0.3, 3.1, 2.3, 1.4, "1. Execution Matrix", "run_matrix.py (10 workers)\n3 Protocols x 5 Scenarios\nx 5 Seeds = 75 Runs\nCheckpoint & LPT Order", "#eef6ee", "#2ca02c")
box(3.1, 2.9, 4.5, 1.7, "2. ns-3 Simulation Core (manet-project3.cc)", "500x500 m | 802.11g (6 Mbps, 100 m range)\nMobility: Static / RWP (1, 10 m/s, 2 s pause)\nRouting: AODV (patched) | OLSR | DSDV\nTraffic: 10 CBR UDP Flows (128 B, 2 pkt/s, ports 9000..9009)", "#e8f1fa", "#1f77b4")
box(8.1, 3.1, 2.6, 1.4, "3. Telemetry & Logs", "Warm-up Excluded (20 s)\nPer-Packet CSV (Delay, TTL/Hops)\nL3 IPv4 Control Counter\nFlowMonitor XML Check", "#fff4e5", "#d97706")

box(0.8, 0.5, 4.2, 1.6, "4. Statistical Analysis (analyze_and_plot.py)", "Aggregates 75 runs -> all_runs_metrics.csv\nComputes Mean & 95% CI (Student-t, df=4)\nKPIs: PDR, Mean/p50/p95 Delay, Jitter, NRL, Hops", "#f3e8ff", "#6b21a8")
box(5.8, 0.5, 4.4, 1.6, "5. Deliverables & Reproducibility", "6 English Plots (300 DPI) + ECDF\nreproduce.sh & demo_live.sh (<30 s)\nLaTeX Report (PDF) & GitHub Repo", "#fdecec", "#b91c1c")

arrow(2.72, 3.8, 2.98, 3.8)
arrow(7.72, 3.8, 7.98, 3.8)
arrow(9.4, 2.98, 2.9, 2.22)
arrow(5.12, 1.3, 5.68, 1.3)

fig.tight_layout()
fig.savefig(PLT / "fig0_architecture.png", dpi=300, bbox_inches="tight")
plt.close(fig)
print("Generated English architecture diagram:", PLT / "fig0_architecture.png")
