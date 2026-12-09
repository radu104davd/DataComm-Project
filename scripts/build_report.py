#!/usr/bin/env python3
from pathlib import Path
import shutil
import subprocess
import pandas as pd

PROJ = Path.home() / "workspace/DataComm-Project"
RES = PROJ / "results"
PLT = PROJ / "plots"
REP = PROJ / "report"
REP.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(RES / "summary_ci95.csv")
core = df[df["bursty"] == 0].copy()

def fmt_cell(row, col, decimals=2, suffix=""):
    m = row[f"{col}_mean"]
    c = row[f"{col}_ci95"]
    if pd.isna(m):
        return f"--{suffix}"
    return f"{m:.{decimals}f} ± {c:.{decimals}f}{suffix}"

rows_tex = "\n        ".join(
    f"{r['protocol']} & N={int(r['n_nodes'])}, v={int(r['speed'])} m/s & "
    f"{fmt_cell(r, 'pdr_pct', 2, '%')} & {fmt_cell(r, 'delay_mean_ms', 2)} & "
    f"{fmt_cell(r, 'delay_p95_ms', 2)} & {fmt_cell(r, 'nrl', 2)} & {fmt_cell(r, 'avg_hops', 2)} \\\\"
    for _, r in core.iterrows()
)

def tex_fig(fname, caption, label):
    p = (PLT / fname).resolve()
    return (
        "\\begin{figure}[htbp]\n"
        "    \\centering\n"
        f"    \\includegraphics[width=0.95\\textwidth]{{{p}}}\n"
        f"    \\caption{{{caption}}}\n"
        f"    \\label{{{label}}}\n"
        "\\end{figure}\n"
    )

tex_content = (
    "\\documentclass[11pt,a4paper]{article}\n"
    "\\usepackage[utf8]{inputenc}\n"
    "\\usepackage[T1]{fontenc}\n"
    "\\usepackage[margin=2.2cm]{geometry}\n"
    "\\usepackage{booktabs}\n"
    "\\usepackage{graphicx}\n"
    "\\usepackage{amsmath}\n"
    "\\usepackage{hyperref}\n"
    "\\usepackage{xcolor}\n"
    "\\usepackage{float}\n\n"
    "\\hypersetup{colorlinks=true,linkcolor=blue,urlcolor=blue}\n\n"
    "\\title{\\textbf{Comparative Analysis of MANET Routing Protocols (AODV, OLSR, DSDV) in ns-3 Under Density and Mobility}}\n"
    "\\author{Badiceanu Vlad, Stanciu Rares, David Radu \\\\\n"
    "\\small Course: Data Communications (2026--2027) \\\\\n"
    "\\small Repository: \\url{https://github.com/radu104davd/DataComm-Project}}\n"
    "\\date{December 2026}\n\n"
    "\\begin{document}\n"
    "\\maketitle\n\n"
    "\\begin{abstract}\n"
    "This report presents a reproducible experimental evaluation of three core Mobile Ad-Hoc Network (MANET) routing protocols --- \\textbf{AODV} (reactive), \\textbf{OLSR} (proactive with MPR), and \\textbf{DSDV} (proactive destination-sequenced) --- in the \\texttt{ns-3} simulator (\\texttt{optimized} profile). The experimental matrix comprises 75 independent runs (3 protocols $\\times$ 5 density/mobility points $\\times$ 5 RNG seeds) over a $500 \\times 500\\text{ m}$ area using IEEE 802.11g at $6\\text{ Mbps}$ and a $100\\text{ m}$ radio range, with 10 CBR UDP flows (128 bytes, 2 packets/s) and a $20\\text{ s}$ warm-up exclusion window. Results (reported as mean $\\pm$ 95\\% Student-$t$ confidence interval) highlight the trade-off between packet delivery ratio (PDR), queueing delay (mean and p95), and control overhead (NRL).\n"
    "\\end{abstract}\n\n"
    "\\section{Introduction and Objectives}\n"
    "Mobile Ad-Hoc Networks (MANETs) operate without fixed infrastructure under dynamic topologies, shared wireless channels, and constrained bandwidth. Routing protocol selection directly impacts packet delivery reliability, end-to-end latency, and control traffic overhead.\n\n"
    "\\section{System Architecture and Experimental Methodology}\n"
    "The pipeline runs on WSL Ubuntu using \\texttt{ns-3} (\\texttt{optimized} build) with 10 parallel workers, completing all 75 simulations in approximately 3.8 minutes.\n\n"
    + tex_fig("fig0_architecture.png", "Experimental ns-3 simulation pipeline, telemetry, and statistical analysis architecture.", "fig:arch")
    + "\n\\subsection{Simulation Parameters and Critical Bug Fixes}\n"
    "The simulation area is $500 \\times 500\\text{ m}$ ($200\\text{ s}$ total duration, first $20\\text{ s}$ excluded as warm-up), IEEE 802.11g at $6\\text{ Mbps}$, $100\\text{ m}$ range, static ($v=0\\text{ m/s}$) or Random Waypoint mobility with $2\\text{ s}$ pause ($v \\in \\{1, 10\\}\\text{ m/s}$), 10 CBR UDP flows (128 B payload, 2 pkt/s, ports $9000\\dots 9009$), and post-warm-up IPv4 control packet counting (UDP ports 654 AODV, 698 OLSR, 269 DSDV). A loopback ICMP Destination Unreachable loop in AODV on isolated nodes was also fixed so all 75 runs complete without timeouts.\n\n"
    "\\section{Experimental Results and Statistical Analysis}\n"
    "\\begin{table}[htbp]\n"
    "\\centering\n"
    "\\caption{Aggregated results across 5 seeds (Mean $\\pm$ 95\\% CI) for the 5 core scenarios.}\n"
    "\\label{tab:results}\n"
    "\\footnotesize\n"
    "\\begin{tabular}{llccccc}\n"
    "\\toprule\n"
    "Protocol & Scenario & PDR & Mean Delay (ms) & p95 Delay (ms) & NRL & Avg. Hops \\\\\n"
    "\\midrule\n        "
    + rows_tex
    + "\n\\bottomrule\n"
    "\\end{tabular}\n"
    "\\end{table}\n\n"
    + tex_fig("fig1_pdr_density_mobility.png", "Packet Delivery Ratio (PDR) across scenarios (5-seed mean and 95\\% CI).", "fig:pdr")
    + tex_fig("fig2_delay_mean.png", "Mean end-to-end packet delay across scenarios (5-seed mean).", "fig:dmean")
    + tex_fig("fig3_delay_p95.png", "95th percentile (p95) end-to-end delay across scenarios (5-seed mean).", "fig:dp95")
    + tex_fig("fig4_nrl_overhead.png", "Normalized Routing Load (NRL) across scenarios (5-seed mean).", "fig:nrl")
    + tex_fig("fig5_hops_jitter.png", "Average hop count and mean packet jitter across scenarios (5-seed mean).", "fig:hops")
    + tex_fig("fig6_delay_cdf.png", "Empirical CDF of packet delay for N=50 (static 0 m/s vs. vehicular 10 m/s).", "fig:cdf")
    + "\n\\section{Conclusions}\n"
    "OLSR achieves the highest delivery and lowest latency in dense static networks, DSDV incurs the highest NRL overhead in dense and mobile topologies, and AODV maintains the highest PDR under high mobility ($10\\text{ m/s}$) at the cost of higher route-discovery tail delay.\n\n"
    "\\end{document}\n"
)

tex_path = REP / "report.tex"
tex_path.write_text(tex_content, encoding="utf-8")
print("Generated English LaTeX report:", tex_path)

pdf_path = REP / "report.pdf"
pdflatex = shutil.which("pdflatex")
if pdflatex:
    for _ in range(2):
        subprocess.run([pdflatex, "-interaction=nonstopmode", "-output-directory", str(REP), str(tex_path)], check=False)

if pdf_path.exists() and pdf_path.stat().st_size > 0:
    print("Compiled PDF with pdflatex:", pdf_path)
else:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from PIL import Image

    with PdfPages(pdf_path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.06, 0.05, 0.88, 0.90])
        ax.axis("off")

        ax.text(0.0, 0.98, "Comparative Analysis of MANET Routing Protocols (AODV, OLSR, DSDV)",
                fontsize=13.5, fontweight="bold", va="top")
        ax.text(0.0, 0.952, "Course: Data Communications (2026-2027) | Team: Badiceanu Vlad, Stanciu Rares, David Radu",
                fontsize=9.5, color="#444444", va="top")
        ax.text(0.0, 0.930, "Repo: https://github.com/radu104davd/DataComm-Project | 75 ns-3 runs (95% CI)",
                fontsize=9.0, color="#1f4e79", va="top")

        summary_txt = (
            "Simulation setup: 500x500 m area, IEEE 802.11g (6 Mbps, 100 m range), 200 s (20 s warm-up excluded),\n"
            "10 CBR UDP flows (128 B, 2 pkt/s, ports 9000..9009), 3 protocols x 5 scenarios x 5 seeds.\n"
            "Key takeaways: OLSR excels in dense static networks (N=100, v=0 -> ~100% PDR, low delay); DSDV has\n"
            "high NRL in dense/mobile networks; AODV keeps the highest PDR under high mobility (v=10 m/s -> ~60.5%),\n"
            "with higher p95 delay on buffered packets during route discovery."
        )
        ax.text(0.0, 0.895, summary_txt, fontsize=9.2, va="top", linespacing=1.35,
                bbox=dict(boxstyle="round,pad=0.5", fc="#f4f7fb", ec="#cbd5e1"))

        ax.text(0.0, 0.765, "Table 1. Aggregated Results Across 5 Seeds (Mean ± 95% CI)",
                fontsize=10.5, fontweight="bold", va="top")

        col_labels = ["Proto", "Scenario", "PDR (%)", "Delay (ms)", "p95 (ms)", "NRL", "Hops"]
        cell_text = [
            [
                r["protocol"],
                f"N={int(r['n_nodes'])}, v={int(r['speed'])}",
                f"{r['pdr_pct_mean']:.2f}±{r['pdr_pct_ci95']:.2f}",
                f"{r['delay_mean_ms_mean']:.2f}±{r['delay_mean_ms_ci95']:.2f}",
                f"{r['delay_p95_ms_mean']:.2f}±{r['delay_p95_ms_ci95']:.2f}",
                f"{r['nrl_mean']:.2f}±{r['nrl_ci95']:.2f}",
                f"{r['avg_hops_mean']:.2f}±{r['avg_hops_ci95']:.2f}",
            ]
            for _, r in core.iterrows()
        ]

        tbl = ax.table(cellText=cell_text, colLabels=col_labels, loc="upper center",
                       bbox=[0.0, 0.04, 1.0, 0.69])
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(8.0)
        for (row_idx, col_idx), cell in tbl.get_celld().items():
            if row_idx == 0:
                cell.set_facecolor("#1f4e79")
                cell.set_text_props(color="white", fontweight="bold")
            elif row_idx % 2 == 1:
                cell.set_facecolor("#f8fafc")
        pdf.savefig(fig)
        plt.close(fig)

        figs = [
            ("fig0_architecture.png", "Figure 0. Experimental ns-3 simulation pipeline and statistical analysis architecture."),
            ("fig1_pdr_density_mobility.png", "Figure 1. Packet Delivery Ratio (PDR) across scenarios (5-seed mean and 95% CI)."),
            ("fig2_delay_mean.png", "Figure 2. Mean end-to-end packet delay across scenarios (5-seed mean)."),
            ("fig3_delay_p95.png", "Figure 3. 95th percentile (p95) end-to-end delay across scenarios (5-seed mean)."),
            ("fig4_nrl_overhead.png", "Figure 4. Normalized Routing Load (NRL) across scenarios (5-seed mean)."),
            ("fig5_hops_jitter.png", "Figure 5. Average hop count and mean packet jitter across scenarios (5-seed mean)."),
            ("fig6_delay_cdf.png", "Figure 6. Empirical CDF of packet delay for N=50 (static 0 m/s vs. vehicular 10 m/s)."),
        ]
        for fname, cap in figs:
            fpath = PLT / fname
            if not fpath.exists():
                continue
            fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
            fig.patch.set_facecolor("white")
            ax_img = fig.add_axes([0.05, 0.22, 0.90, 0.68])
            ax_img.axis("off")
            ax_img.imshow(Image.open(fpath))
            ax_txt = fig.add_axes([0.05, 0.05, 0.90, 0.14])
            ax_txt.axis("off")
            ax_txt.text(0.0, 0.7, cap, fontsize=10, fontweight="bold", va="top")
            pdf.savefig(fig)
            plt.close(fig)

    print("Generated English PDF report:", pdf_path)
