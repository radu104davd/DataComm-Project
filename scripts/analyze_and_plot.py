#!/usr/bin/env python3
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path.home() / "workspace/DataComm-Project/results"
PLT = Path.home() / "workspace/DataComm-Project/plots"
PLT.mkdir(parents=True, exist_ok=True)

PROTOS = ["AODV", "OLSR", "DSDV"]
COL = {"AODV": "#2563EB", "OLSR": "#059669", "DSDV": "#DC2626"}

SCENARIOS = [
    (25, 0.0, "N=25\nStatic"),
    (50, 0.0, "N=50\nStatic"),
    (100, 0.0, "N=100\nStatic"),
    (50, 1.0, "N=50\n1 m/s"),
    (50, 10.0, "N=50\n10 m/s"),
]

def ci95(s):
    v = s.dropna().values
    if len(v) < 2:
        return 0.0
    sd = np.std(v, ddof=1)
    return float(stats.t.ppf(0.975, len(v) - 1) * sd / np.sqrt(len(v))) if sd > 0 else 0.0

def jitter(df):
    if df.empty:
        return np.nan
    j = [
        d for _, g in df.sort_values(["flow_id", "seq"]).groupby("flow_id")
        if len(g) >= 2 for d in np.abs(np.diff(g["delay_ms"].values))
    ]
    return float(np.mean(j)) if j else np.nan

rows = []
for sf in sorted(RES.glob("*_summary.csv")):
    r = pd.read_csv(sf).iloc[0]
    pf = Path(str(sf).replace("_summary.csv", "_packets.csv"))
    dp = pd.read_csv(pf) if pf.exists() and pf.stat().st_size > 0 else pd.DataFrame()
    tx, rx, ctrl, eff = float(r["tx_packets"]), float(r["rx_packets"]), float(r["ctrl_packets"]), float(r["effective_tx_s"])
    rows.append({
        "protocol": r["protocol"], "n_nodes": int(r["n_nodes"]), "speed": float(r["speed"]),
        "seed": int(r["seed"]), "bursty": int(r["bursty"]),
        "tx_packets": int(tx), "rx_packets": int(rx), "ctrl_packets": int(ctrl),
        "pdr_pct": (100.0 * rx / tx) if tx > 0 else 0.0,
        "delay_mean_ms": float(dp["delay_ms"].mean()) if not dp.empty else np.nan,
        "delay_p50_ms": float(np.percentile(dp["delay_ms"], 50)) if not dp.empty else np.nan,
        "delay_p95_ms": float(np.percentile(dp["delay_ms"], 95)) if not dp.empty else np.nan,
        "jitter_ms": jitter(dp),
        "nrl": (ctrl / rx) if rx > 0 else np.nan,
        "avg_hops": float(dp["hops"].mean()) if not dp.empty else np.nan,
        "throughput_kbps": (rx * 128.0 * 8.0) / (eff * 1000.0) if eff > 0 else 0.0,
    })

df_runs = pd.DataFrame(rows)
df_runs.to_csv(RES / "all_runs_metrics.csv", index=False)

metrics = [
    "pdr_pct", "delay_mean_ms", "delay_p50_ms", "delay_p95_ms",
    "jitter_ms", "nrl", "ctrl_packets", "avg_hops", "throughput_kbps"
]
agg_rows = []
for (p, n, v, b), g in df_runs.groupby(["protocol", "n_nodes", "speed", "bursty"]):
    row = {"protocol": p, "n_nodes": int(n), "speed": float(v), "bursty": int(b), "n_seeds": len(g)}
    for m in metrics:
        row[f"{m}_mean"] = float(g[m].mean()) if g[m].notna().any() else np.nan
        row[f"{m}_ci95"] = ci95(g[m])
    agg_rows.append(row)

df_agg = pd.DataFrame(agg_rows)
df_agg["protocol"] = pd.Categorical(df_agg["protocol"], categories=PROTOS, ordered=True)
df_agg = df_agg.sort_values(["bursty", "speed", "n_nodes", "protocol"]).reset_index(drop=True)
df_agg.to_csv(RES / "summary_ci95.csv", index=False)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "figure.dpi": 300,
})

core_agg = df_agg[df_agg["bursty"] == 0].copy()

def plot_uniform_bar(fname, y_col, ylabel, title, fmt="{:.1f}", ylim=None, show_ci=False, max_cap=None):
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    x = np.arange(len(SCENARIOS))
    w = 0.25
    offsets = [-w, 0.0, w]

    all_tops = []
    for idx, p in enumerate(PROTOS):
        means = []
        cis = []
        for n, v, _ in SCENARIOS:
            row = core_agg[(core_agg["protocol"] == p) & (core_agg["n_nodes"] == n) & (core_agg["speed"] == v)].iloc[0]
            m_val = float(row[f"{y_col}_mean"])
            c_val = float(row[f"{y_col}_ci95"])
            means.append(0.0 if np.isnan(m_val) else m_val)
            cis.append(0.0 if np.isnan(c_val) else c_val)

        m_arr = np.array(means, dtype=float)
        c_arr = np.array(cis, dtype=float)
        bars = ax.bar(
            x + offsets[idx], m_arr, width=w, label=p, color=COL[p],
            edgecolor="white", linewidth=1.2, alpha=0.92, zorder=3
        )

        hi_arr = m_arr.copy()
        if show_ci:
            hi_clipped = np.minimum(m_arr + c_arr, max_cap) if max_cap is not None else (m_arr + c_arr)
            yerr_hi = np.maximum(hi_clipped - m_arr, 0.0)
            ax.errorbar(
                x + offsets[idx], m_arr, yerr=np.vstack([np.zeros_like(yerr_hi), yerr_hi]),
                fmt="none", ecolor="#1F2937", elinewidth=1.2, capsize=3, capthick=1.2, zorder=4
            )
            hi_arr = hi_clipped

        all_tops.append(hi_arr)
        pad = (ylim[1] * 0.015) if ylim else (max(np.max(hi_arr), 1.0) * 0.02)
        for b_rect, m_val, top_val in zip(bars, m_arr, hi_arr):
            y_pos = min(top_val + pad, ylim[1] * 0.96) if ylim else (top_val + pad)
            ax.text(
                b_rect.get_x() + b_rect.get_width() / 2.0, y_pos,
                fmt.format(m_val), ha="center", va="bottom",
                fontsize=8.5, fontweight="bold", color="#111827", zorder=5
            )

    max_top = float(np.max(all_tops)) if all_tops else 1.0
    if ylim:
        ax.set_ylim(*ylim)
    else:
        ax.set_ylim(0, max_top * 1.18 if max_top > 0 else 10.0)

    ax.set_xticks(x)
    ax.set_xticklabels([s[2] for s in SCENARIOS], fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.set_title(title, pad=12)
    ax.grid(axis="y", linestyle="--", alpha=0.28, zorder=0)
    ax.legend(frameon=True, facecolor="white", edgecolor="#E5E7EB", ncol=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(PLT / fname, dpi=300)
    plt.close(fig)

plot_uniform_bar(
    "fig1_pdr_density_mobility.png", "pdr_pct",
    "Packet Delivery Ratio — PDR (%)",
    "Packet Delivery Ratio Across Scenarios (Mean, 5 Seeds)",
    fmt="{:.1f}%", ylim=(0, 118), show_ci=True, max_cap=100.0
)
plot_uniform_bar(
    "fig2_delay_mean.png", "delay_mean_ms",
    "Mean End-to-End Delay (ms)",
    "Mean Packet Delay Across Scenarios (Mean, 5 Seeds)",
    fmt="{:.1f} ms"
)
plot_uniform_bar(
    "fig3_delay_p95.png", "delay_p95_ms",
    "95th Percentile Delay — p95 (ms)",
    "Tail Packet Delay (p95) Across Scenarios (Mean, 5 Seeds)",
    fmt="{:.1f} ms"
)
plot_uniform_bar(
    "fig4_nrl_overhead.png", "nrl",
    "Normalized Routing Load — NRL (Control / Data RX)",
    "Routing Overhead (NRL) Across Scenarios (Mean, 5 Seeds)",
    fmt="{:.2f}"
)

# Fig 5: Two-panel clean grouped bar chart (Average Hop Count & Mean Jitter)
fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8))
specs = [
    ("avg_hops", "Average Hop Count (hops)", "Average Hop Count Across Scenarios", "{:.2f}"),
    ("jitter_ms", "Mean Packet Jitter (ms)", "Mean Packet Jitter Across Scenarios", "{:.1f} ms"),
]
x = np.arange(len(SCENARIOS))
w = 0.25
offsets = [-w, 0.0, w]

for ax_i, (y_col, ylabel, title, fmt) in enumerate(specs):
    ax = axes[ax_i]
    tops = []
    for idx, p in enumerate(PROTOS):
        means = []
        for n, v, _ in SCENARIOS:
            val = float(core_agg[(core_agg["protocol"] == p) & (core_agg["n_nodes"] == n) & (core_agg["speed"] == v)][f"{y_col}_mean"].values[0])
            means.append(0.0 if np.isnan(val) else val)
        m_arr = np.array(means, dtype=float)
        tops.append(m_arr)
        bars = ax.bar(x + offsets[idx], m_arr, width=w, label=p, color=COL[p], edgecolor="white", linewidth=1.1, alpha=0.92, zorder=3)
        pad = max(np.max(m_arr), 1.0) * 0.02
        for b_rect, m_val in zip(bars, m_arr):
            ax.text(
                b_rect.get_x() + b_rect.get_width() / 2.0, m_val + pad,
                fmt.format(m_val), ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#111827", zorder=5
            )
    ax.set_ylim(0, float(np.max(tops)) * 1.18)
    ax.set_xticks(x)
    ax.set_xticklabels([s[2] for s in SCENARIOS], fontsize=8.8, fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.set_title(title, pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.28, zorder=0)
    ax.legend(frameon=True, facecolor="white", edgecolor="#E5E7EB", ncol=3, loc="upper left", fontsize=8.5)

fig.tight_layout(pad=1.6)
fig.savefig(PLT / "fig5_hops_jitter.png", dpi=300)
plt.close(fig)

# Fig 6: Clean ECDF in English
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.5))
panels_cdf = [
    (0, "Delay ECDF (N = 50, Static 0 m/s)"),
    (10, "Delay ECDF (N = 50, Vehicular 10 m/s)"),
]
for i, (spd, ttl) in enumerate(panels_cdf):
    ax = axes[i]
    for p in PROTOS:
        ds = [
            pd.read_csv(RES / f"{p}_n50_v{spd}_s{s}_packets.csv")["delay_ms"].dropna().values
            for s in range(1, 6)
            if (RES / f"{p}_n50_v{spd}_s{s}_packets.csv").stat().st_size > 0
        ]
        if ds:
            ad = np.sort(np.concatenate(ds))
            y = np.arange(1, len(ad) + 1) / len(ad)
            ax.plot(ad, y, label=p, color=COL[p], linewidth=2.2)
    ax.axhline(0.95, color="#6B7280", linestyle=":", linewidth=1.2, label="p95 (95%)")
    ax.set_xscale("log")
    ax.grid(True, which="both", alpha=0.2, linestyle=":")
    ax.set(xlabel="Packet Delay (ms, log scale)", ylabel="Cumulative Probability", title=ttl)
    ax.set_ylim(0, 1.03)
    ax.legend(loc="lower right", fontsize=8.8, frameon=True, facecolor="white", edgecolor="#E5E7EB")

fig.tight_layout(pad=1.6)
fig.savefig(PLT / "fig6_delay_cdf.png", dpi=300)
plt.close(fig)

print("All English plots generated cleanly in:", PLT)
