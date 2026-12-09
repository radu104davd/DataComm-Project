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

def tex_fig(fname, caption, label, width="0.88\\textwidth"):
    p = (PLT / fname).resolve()
    return (
        "\\begin{figure}[htbp]\n"
        "    \\centering\n"
        f"    \\includegraphics[width={width}]{{{p}}}\n"
        f"    \\caption{{{caption}}}\n"
        f"    \\label{{{label}}}\n"
        "\\end{figure}\n"
    )

tex_content = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[margin=2.2cm]{geometry}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage{amsmath}
\usepackage{hyperref}
\usepackage{xcolor}
\usepackage{float}
\usepackage{listings}
\usepackage{parskip}

\hypersetup{colorlinks=true,linkcolor=blue,urlcolor=blue}

\lstset{
  basicstyle=\ttfamily\footnotesize,
  breaklines=true,
  frame=single,
  backgroundcolor=\color{gray!8},
  rulecolor=\color{gray!35}
}

\begin{document}

% 1. Cover page
\begin{titlepage}
    \centering
    \vspace*{1.5cm}
    {\Large \textbf{Data Communications (2026--2027)}\par}
    \vspace{0.4cm}
    {\large Final Project Technical Report --- Project 3 (MANET Routing)\par}
    \vspace{1.8cm}
    {\huge \textbf{Comparative Analysis of MANET Routing Protocols (AODV, OLSR, DSDV) in ns-3 Under Density and Mobility}\par}
    \vspace{0.8cm}
    {\Large Variant: Density ($N \in \{25, 50, 100\}$) and Mobility ($v \in \{0, 1, 10\}\text{ m/s}$)\par}
    \vspace{1.8cm}
    \begin{tabular}{rl}
        \textbf{Group Number:} & Group TBD \\
        \textbf{Team Members:} & Badiceanu Vlad, Stanciu Rares, David Radu \\
        \textbf{Course:} & Data Communications (2026--2027) \\
        \textbf{Submission Date:} & December 2026 \\
        \textbf{GitHub Repository:} & \url{https://github.com/radu104davd/DataComm-Project} \\
    \end{tabular}
    \vfill
    {\small Reproducible \texttt{ns-3} Simulation Benchmark, Statistical Telemetry, and Automated Reporting Pipeline\par}
\end{titlepage}

% 2. Abstract (150-200 words)
\section*{2. Abstract}
\addcontentsline{toc}{section}{2. Abstract}
This report presents a reproducible experimental evaluation of three core Mobile Ad-Hoc Network (MANET) routing protocols---\textbf{AODV} (reactive), \textbf{OLSR} (proactive with Multipoint Relays), and \textbf{DSDV} (proactive destination-sequenced)---in the \texttt{ns-3} network simulator (\texttt{optimized} profile). Across 75 independent runs (3 protocols $\times$ 5 density/mobility points $\times$ 5 RNG seeds) on a $500 \times 500\text{ m}$ square arena using IEEE 802.11g at a fixed $6\text{ Mbps}$ rate, a $100\text{ m}$ radio range, 10 Constant Bit Rate (CBR) UDP flows (128-byte payload, 2 packets/s), and a $20\text{ s}$ warm-up exclusion window, we quantify packet delivery ratio (PDR), mean and 95th-percentile (p95) end-to-end delay, packet jitter, average hop count, and normalized routing load (NRL) with 95\% Student-$t$ confidence intervals. At high static density ($N=100, v=0\text{ m/s}$), OLSR achieves nearly $100\%$ PDR with low delay, whereas DSDV incurs high NRL overhead as topology updates scale. Under high vehicular mobility ($N=50, v=10\text{ m/s}$), AODV achieves the highest PDR ($\sim 60.5\%$) through on-demand route discovery but exhibits elevated p95 tail delay when packets buffer during route setup.

% 3. Introduction and objectives
\section{Introduction and Objectives}
Mobile Ad-Hoc Networks (MANETs) are self-configuring, infrastructure-less wireless networks in which mobile nodes communicate over a shared radio channel and simultaneously serve as packet forwarders across multi-hop paths. Unlike cellular or wired enterprise networks, MANETs lack centralized routers, fixed gateways, or pre-provisioned backhaul links. Node mobility, terrain or propagation limits, and contention on shared wireless media cause link qualities and neighbor sets to change continuously. Consequently, routing in MANETs must balance path availability, forwarding latency, and control overhead under strict bandwidth constraints.

In real-world deployments such as disaster response, tactical field communications, sensor clusters, and vehicular ad-hoc networks, poor routing behavior directly degrades application reliability. High control overhead consumes airtime and increases MAC-layer collisions, while stale routes cause packet drops or high queueing delay. Understanding how reactive and proactive routing paradigms behave across varying node densities and speeds is therefore essential for designing resilient wireless multi-hop systems.

The scope of this project is a controlled, reproducible simulation study in \texttt{ns-3} over a $500 \times 500\text{ m}$ area with IEEE 802.11g ($6\text{ Mbps}$, $100\text{ m}$ maximum range) and 10 CBR UDP flows. Specifically, this work investigates three main questions:
\begin{enumerate}
    \item How does node density ($N \in \{25, 50, 100\}$ at $v = 0\text{ m/s}$) affect packet delivery ratio, end-to-end delay (mean and p95), and routing control overhead (NRL) for AODV, OLSR, and DSDV?
    \item How does node mobility ($v \in \{0, 1, 10\}\text{ m/s}$ at $N = 50$) impact route stability, hop counts, packet jitter, and delivery reliability across reactive and proactive protocols?
    \item What trade-offs emerge between delivery reliability, tail latency, and control overhead, and how do simulation edge cases (such as isolated nodes and loopback traffic) affect experimental validity?
\end{enumerate}

% 4. Technical background
\section{Technical Background}
Multi-hop wireless routing protocols address topology dynamics through distinct control-plane strategies. \textbf{Ad-hoc On-Demand Distance Vector (AODV)} is a reactive routing protocol: a source node maintains routes only for active destinations and initiates a Route Request (RREQ) flood when a route is needed or has expired. Intermediate nodes with a fresh route to the destination (indicated by a sufficiently high destination sequence number) or the destination itself respond with a Route Reply (RREP). When a link breaks, upstream nodes send Route Error (RERR) messages to invalidate affected routes. This avoids periodic table broadcasts in idle or sparse links, but can incur route-acquisition delay and RREQ flooding overhead during frequent link breaks.

\textbf{Optimized Link State Routing (OLSR)} is a proactive link-state protocol tailored for MANETs. Nodes periodically exchange \texttt{HELLO} messages to discover one-hop neighbors and two-hop reachability, and broadcast Topology Control (TC) messages to disseminate link-state information across the network. To reduce redundant flooding, OLSR selects a subset of one-hop neighbors as \emph{Multipoint Relays (MPRs)} such that all two-hop neighbors can be reached through at least one MPR. Only MPR selectors forward TC messages, lowering control traffic compared to naive flooding while maintaining ready-to-use routes.

\textbf{Destination-Sequenced Distance-Vector (DSDV)} is a proactive distance-vector protocol that prevents routing loops using monotonically increasing destination sequence numbers generated by each destination. Each node maintains a routing table containing the next hop, hop count, and latest sequence number for every reachable destination. Nodes advertise updates periodically and also send triggered incremental updates when significant metric or topology changes occur, dampening oscillations with settling time estimates.

At the link and physical layers, \textbf{IEEE 802.11g} operates in the $2.4\text{ GHz}$ band using OFDM modulation, with CSMA/CA channel access and Carrier Sense / RTS-CTS or ACK contention dynamics on a shared medium. Because UDP is connectionless and lacks congestion control, CBR UDP traffic directly exposes routing drops, buffer delays, and contention losses without TCP rate adaptation masking network behavior.

% 5. System design and implementation
\section{System Design and Implementation}
The experimental platform is organized as a modular pipeline in \texttt{DataComm-Project}, running on WSL Ubuntu with \texttt{ns-3} compiled in \texttt{optimized} mode. Rather than running simulations ad hoc, the architecture separates simulation execution, telemetry extraction, statistical aggregation, visualization, and report generation into dedicated scripts so every result can be reproduced from source.

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.92\textwidth]{""" + str((PLT / "fig0_architecture.png").resolve()) + r"""}
    \caption{End-to-end \texttt{ns-3} simulation, telemetry, statistical aggregation, and reporting architecture.}
    \label{fig:arch}
\end{figure}

The system consists of the following components and data flow:
\begin{itemize}
    \item \textbf{Simulation Core (\texttt{ns3/manet-project3.cc}):} Instantiates the wireless channel, mobility models, routing protocol stack (AODV, OLSR, or DSDV), IPv4 addressing, and 10 CBR UDP client/server flows on ports $9000\dots 9009$. It records per-packet send/receive timestamps and hop counts after the warm-up period, and counts IPv4 control packets on routing UDP ports (654 for AODV, 698 for OLSR, 269 for DSDV).
    \item \textbf{Parallel Matrix Runner (\texttt{scripts/run\_matrix.py}):} Schedules independent simulation runs across multiple worker processes (up to 10 workers), orders longer runs first (longest-processing-time heuristic), supports checkpointing so completed runs are not repeated unnecessarily, and writes per-run summary and packet CSV files.
    \item \textbf{Statistical Analyzer and Plotter (\texttt{scripts/analyze\_and\_plot.py} and \texttt{scripts/make\_arch\_diagram.py}):} Reads all run outputs, computes per-run metrics, aggregates across seeds using means and 95\% Student-$t$ confidence intervals, and generates publication-grade figures (`fig0`--`fig6`) at 300 DPI.
    \item \textbf{Automation and Report Builder (\texttt{scripts/reproduce.sh}, \texttt{scripts/demo\_live.sh}, \texttt{scripts/build\_report.py}):} Automates building \texttt{manet-project3}, running a fast live demo across all three protocols, reproducing the full 75-run matrix, and compiling \texttt{report/report.tex} and \texttt{report/report.pdf}.
\end{itemize}

During implementation and validation, our team built the \texttt{manet-project3.cc} scenario, telemetry hooks, parallel runner, plotting suite, and report builder, and resolved a critical \texttt{ns-3} edge case: an ICMP Destination Unreachable loopback loop in AODV on isolated or partitioned nodes where packets expiring in queues could trigger repeated local loopback handling at a fixed timestamp. Routing packets addressed to the local node directly to local delivery resolved this stall cleanly across all runs.

% 6. Experimental setup and methodology
\section{Experimental Setup and Methodology}
The baseline environment uses a $500 \times 500\text{ m}$ square simulation area with a total simulation duration of $200\text{ s}$. The first $20\text{ s}$ are treated as a warm-up window and excluded from steady-state measurements so initial neighbor discovery, hello/TC exchanges, or initial route establishment do not bias steady-state forwarding metrics.

The core experimental matrix evaluates **75 independent runs**, formed by crossing **3 routing protocols** (AODV, OLSR, DSDV), **5 density/mobility operating points**, and **5 independent RNG seeds** per point:
\begin{itemize}
    \item \textbf{Density sweep (static, $v = 0\text{ m/s}$):} $N = 25$ nodes (sparse), $N = 50$ nodes (medium), and $N = 100$ nodes (dense), placed with \texttt{ConstantPositionMobilityModel}.
    \item \textbf{Mobility sweep ($N = 50$ nodes):} $v = 0\text{ m/s}$ (static), $v = 1\text{ m/s}$ (pedestrian speed), and $v = 10\text{ m/s}$ (vehicular speed), using \texttt{RandomWaypointMobilityModel} with a $2\text{ s}$ pause time.
\end{itemize}

All runs use IEEE 802.11g Ad-Hoc mode with a fixed data and control rate of \texttt{ErpOfdmRate6Mbps}, a $100\text{ m}$ maximum range propagation loss model, and constant propagation delay. Application traffic consists of 10 CBR UDP flows transmitting 128-byte payloads at 2 packets/s on destination ports $9000\dots 9009$, with source-destination pairs selected per seed.

We evaluate each run using the following KPIs after the $20\text{ s}$ warm-up window:
\begin{itemize}
    \item \textbf{Packet Delivery Ratio (PDR, \%):} Percentage of transmitted data packets after warm-up that are successfully received at their intended destination ($\text{PDR} = 100 \times \text{RX} / \text{TX}$).
    \item \textbf{Mean and 95th-Percentile (p95) End-to-End Delay (ms):} Average delay and 95th-percentile delay across received data packets ($\text{delay\_ms} = (t_{\text{rx}} - t_{\text{tx}}) \times 1000$).
    \item \textbf{Packet Jitter (ms):} Mean absolute change in delay between consecutive received packets within each flow ($\text{jitter} = \text{mean}(|\text{delay}_{k+1} - \text{delay}_k|)$).
    \item \textbf{Normalized Routing Load (NRL, dimensionless ratio):} Number of routing control packets transmitted per received data packet ($\text{NRL} = \text{CTRL} / \text{RX}$), using UDP ports 654 (AODV), 698 (OLSR), and 269 (DSDV).
    \item \textbf{Average Hop Count (hops):} Mean number of wireless hops traversed per delivered packet, inferred from IPv4 TTL values.
\end{itemize}

For each protocol and scenario across $n=5$ seeds, we report the sample mean $\bar{x}$ and the two-sided 95\% Student-$t$ confidence interval ($\text{CI}_{95} = t_{0.975, n-1} \cdot s / \sqrt{n}$, with $t_{0.975, 4} \approx 2.776$ and sample standard deviation $s$).

% 7. Results and discussion
\section{Results and Discussion}
Table~\ref{tab:results} reports the aggregated results (mean $\pm$ 95\% CI across 5 seeds) for all 15 protocol-scenario combinations in the core matrix.

\begin{table}[htbp]
\centering
\caption{Aggregated metrics across 5 seeds (Mean $\pm$ 95\% CI) for the 5 core scenarios.}
\label{tab:results}
\footnotesize
\begin{tabular}{llccccc}
\toprule
Protocol & Scenario & PDR & Mean Delay (ms) & p95 Delay (ms) & NRL & Avg. Hops \\
\midrule
        """ + rows_tex + r"""
\bottomrule
\end{tabular}
\end{table}

\subsection{Density Trends and Trade-Offs (Static $v = 0\text{ m/s}$)}
Figure~\ref{fig:pdr} and Figure~\ref{fig:dmean} illustrate how node density shapes delivery reliability and mean delay under static placement. At $N=25$, nodes are sparsely distributed across $500 \times 500\text{ m}$ relative to the $100\text{ m}$ transmission range, creating frequent network partitions and multi-hop bottlenecks; consequently, PDR averages around $22\%$ across all three protocols with wide confidence intervals driven by random seed placements.

As density increases to $N=50$, multi-hop connectivity improves substantially and PDR rises to roughly $80\%\text{--}84\%$. At high density ($N=100$), \textbf{OLSR} reaches nearly $100\%$ PDR while keeping mean delay low, because MPR selection maintains multi-hop routes proactively without flooding every node during topology announcements. By contrast, \textbf{DSDV} shows higher routing overhead (NRL) at $N=100$ as periodic and triggered updates propagate across a larger neighborhood.

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.90\textwidth]{""" + str((PLT / "fig1_pdr_density_mobility.png").resolve()) + r"""}
    \caption{Packet Delivery Ratio (PDR) across density and mobility scenarios (5-seed mean and 95\% CI).}
    \label{fig:pdr}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.90\textwidth]{""" + str((PLT / "fig2_delay_mean.png").resolve()) + r"""}
    \caption{Mean end-to-end packet delay across density and mobility scenarios (5-seed mean).}
    \label{fig:dmean}
\end{figure}

\subsection{Mobility Trends, Tail Delay, Overhead, and Jitter ($N = 50$)}
Figures~\ref{fig:dp95}, \ref{fig:nrl}, \ref{fig:hops}, and \ref{fig:cdf} show how mobility affects tail delay, routing overhead, path length, jitter, and cumulative delay distributions. At low speed ($v = 1\text{ m/s}$), links evolve slowly and metrics stay close to static $N=50$ behavior. At high vehicular speed ($v = 10\text{ m/s}$), rapid node movement breaks existing links more often. \textbf{AODV} maintains the highest PDR ($\sim 60.5\%$) by discovering routes on demand for active flows, whereas proactive tables in \textbf{OLSR} and \textbf{DSDV} experience steeper delivery drops when link lifetimes are short relative to update intervals.

At the same time, AODV's on-demand route discovery produces a higher p95 tail delay at $10\text{ m/s}$ because packets held in route buffers wait until a valid route is found. In addition, NRL rises under high mobility and high density as link breaks and topology changes trigger extra control packets per delivered data packet. The ECDF curves in Figure~\ref{fig:cdf} further show that while most delivered packets in static mode arrive within a few milliseconds, vehicular mobility shifts the upper tail toward higher delays. Any bursty traffic extension or additional stress tests beyond the 75-run core matrix remain secondary to the completed core evaluation.

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.90\textwidth]{""" + str((PLT / "fig3_delay_p95.png").resolve()) + r"""}
    \caption{95th percentile (p95) end-to-end packet delay across scenarios (5-seed mean).}
    \label{fig:dp95}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.90\textwidth]{""" + str((PLT / "fig4_nrl_overhead.png").resolve()) + r"""}
    \caption{Normalized Routing Load (NRL) across density and mobility scenarios (5-seed mean).}
    \label{fig:nrl}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.90\textwidth]{""" + str((PLT / "fig5_hops_jitter.png").resolve()) + r"""}
    \caption{Average hop count and mean packet jitter across scenarios (5-seed mean).}
    \label{fig:hops}
\end{figure}

\begin{figure}[htbp]
    \centering
    \includegraphics[width=0.90\textwidth]{""" + str((PLT / "fig6_delay_cdf.png").resolve()) + r"""}
    \caption{Empirical CDF of packet delay for $N=50$ (static $0\text{ m/s}$ vs. vehicular $10\text{ m/s}$).}
    \label{fig:cdf}
\end{figure}

% 8. Conclusions and limitations
\section{Conclusions and Limitations}
The project objectives were achieved: we implemented and validated a reproducible \texttt{ns-3} testbed comparing AODV, OLSR, and DSDV across 75 core runs (5 seeds per scenario), computed means and 95\% confidence intervals across all target KPIs, generated clean English visualizations, and built an automated reproduction and reporting workflow.

Measurements support three main conclusions: (1) network connectivity is the primary bottleneck at sparse density ($N=25$), whereas dense static networks ($N=100$) allow \textbf{OLSR} to achieve nearly $100\%$ PDR with low delay; (2) proactive routing overhead (\textbf{DSDV} NRL) grows substantially in dense and mobile topologies; and (3) under rapid mobility ($10\text{ m/s}$), reactive \textbf{AODV} preserves the highest PDR ($\sim 60.5\%$) at the expense of higher p95 tail delay during route rediscovery.

Key limitations include a fixed $6\text{ Mbps}$ physical/control rate, a $100\text{ m}$ range propagation model without complex fading or obstacles, and a moderate 5-seed sample size per scenario. Realistic improvements include adding shadow/fading channel models, testing adaptive or bursty traffic workloads, tuning proactive hello/TC intervals, and increasing seed counts for narrower confidence intervals.

% 9. Individual contributions
\section{Individual Contributions}
All three team members collaborated on experimental design, result interpretation, and report review, with primary responsibilities distributed as follows:
\begin{itemize}
    \item \textbf{Badiceanu Vlad:} Configured and validated the \texttt{ns-3} simulation environment and \texttt{manet-project3.cc} scenario, resolved the AODV loopback ICMP stall, ran the experimental matrix, and integrated the automated plotting and report generation pipeline.
    \item \textbf{Stanciu Rares:} Supported scenario configuration, metric verification (PDR, delay percentiles, jitter, NRL, hop count), comparative discussion of density and mobility trade-offs, and technical report drafting.
    \item \textbf{David Radu:} Coordinated repository setup and version control on GitHub, verified reproducibility scripts and documentation, and assisted with result validation and presentation preparation.
\end{itemize}

% 10. References and appendices
\section{References and Appendices}
\subsection*{References}
\begin{enumerate}
    \item C. E. Perkins, E. M. Belding-Royer, and S. R. Das, ``Ad hoc On-Demand Distance Vector (AODV) Routing,'' RFC 3561, 2003.
    \item T. Clausen and P. Jacquet, ``Optimized Link State Routing Protocol (OLSR),'' RFC 3626, 2003.
    \item C. E. Perkins and P. Bhagwat, ``Highly Dynamic Destination-Sequenced Distance-Vector Routing (DSDV) for Mobile Computers,'' \emph{ACM SIGCOMM}, 1994.
    \item \texttt{ns-3} Network Simulator Project Documentation, \url{https://www.nsnam.org/documentation/}.
    \item IEEE Std 802.11g, Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications, 2003.
\end{enumerate}

\subsection*{Appendix A: Key Configurations and Reproduction Commands}
Core simulation parameters: $500 \times 500\text{ m}$ arena, $200\text{ s}$ duration ($20\text{ s}$ warm-up excluded), IEEE 802.11g (\texttt{ErpOfdmRate6Mbps}, $100\text{ m}$ range), 10 CBR UDP flows (128 B, 2 pkt/s, ports $9000\dots 9009$), 3 protocols $\times$ 5 scenarios $\times$ 5 seeds = 75 runs.

\begin{lstlisting}[language=bash]
cd ~/workspace/DataComm-Project
./scripts/demo_live.sh
python3 scripts/analyze_and_plot.py
python3 scripts/make_arch_diagram.py
python3 scripts/build_report.py
\end{lstlisting}

\subsection*{Appendix B: Aggregated Summary Table Reference}
The complete aggregated dataset across all runs is stored in \texttt{results/summary\_ci95.csv} and \texttt{results/all\_runs\_metrics.csv}, and the generated plots are stored in \texttt{plots/fig0\_architecture.png} through \texttt{plots/fig6\_delay\_cdf.png}.

\end{document}
"""

tex_path = REP / "report.tex"
tex_path.write_text(tex_content, encoding="utf-8")

pdf_path = REP / "report.pdf"
if pdf_path.exists():
    pdf_path.unlink()

pdflatex = shutil.which("pdflatex")
if pdflatex:
    for _ in range(2):
        subprocess.run([pdflatex, "-interaction=nonstopmode", "-output-directory", str(REP), str(tex_path)], check=False)

if not (pdf_path.exists() and pdf_path.stat().st_size > 0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from PIL import Image

    with PdfPages(pdf_path) as pdf:
        # Cover page
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.08, 0.08, 0.84, 0.84])
        ax.axis("off")
        ax.text(0.5, 0.88, "Data Communications (2026-2027)", ha="center", fontsize=13, fontweight="bold", color="#1f4e79")
        ax.text(0.5, 0.83, "Final Project Technical Report — Project 3 (MANET Routing)", ha="center", fontsize=10.5, color="#374151")
        ax.text(0.5, 0.68, "Comparative Analysis of MANET Routing Protocols\n(AODV, OLSR, DSDV) in ns-3 Under Density and Mobility",
                ha="center", va="center", fontsize=15, fontweight="bold", color="#111827")
        ax.text(0.5, 0.54, "Variant: Density (N in {25, 50, 100}) and Mobility (v in {0, 1, 10} m/s)",
                ha="center", fontsize=10, color="#4B5563")
        info = (
            "Group Number: Group TBD\n"
            "Team Members: Badiceanu Vlad, Stanciu Rares, David Radu\n"
            "Course: Data Communications (2026-2027)\n"
            "Submission Date: December 2026\n"
            "GitHub: https://github.com/radu104davd/DataComm-Project"
        )
        ax.text(0.5, 0.34, info, ha="center", va="center", fontsize=9.8, linespacing=1.5,
                bbox=dict(boxstyle="round,pad=0.6", fc="#F8FAFC", ec="#CBD5E1"))
        pdf.savefig(fig)
        plt.close(fig)

        # Page 2: Abstract, Introduction & Technical Background
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.07, 0.06, 0.86, 0.88])
        ax.axis("off")
        body_p2 = (
            "2. Abstract\n"
            "This report evaluates AODV (reactive), OLSR (proactive with MPR), and DSDV (proactive destination-sequenced)\n"
            "in ns-3 (optimized profile) across 75 runs (3 protocols x 5 scenarios x 5 seeds) on a 500x500 m area\n"
            "(IEEE 802.11g at 6 Mbps, 100 m range, 10 CBR UDP flows of 128 B at 2 pkt/s, 200 s with 20 s warm-up\n"
            "excluded). At N=100 static, OLSR reaches ~100% PDR with low delay; at 10 m/s mobility, AODV leads PDR\n"
            "(~60.5%) with higher p95 tail delay.\n\n"
            "3. Introduction and Objectives\n"
            "MANETs operate without fixed infrastructure over shared wireless channels. We investigate: (1) density effects\n"
            "(N=25, 50, 100 at v=0 m/s) on PDR, delay, and NRL; (2) mobility effects (v=0, 1, 10 m/s at N=50) on\n"
            "stability, hops, jitter, and delivery; and (3) protocol trade-offs and edge-case handling.\n\n"
            "4. Technical Background\n"
            "- AODV (RFC 3561): reactive RREQ/RREP route discovery and RERR maintenance on link breaks.\n"
            "- OLSR (RFC 3626): proactive link-state with HELLO/TC messages and Multipoint Relay (MPR) flooding reduction.\n"
            "- DSDV: proactive distance-vector using destination sequence numbers to prevent routing loops.\n"
            "- IEEE 802.11g (6 Mbps) & UDP CBR: shared medium contention with unthrottled 128 B UDP streams."
        )
        ax.text(0.0, 0.98, body_p2, fontsize=9.2, va="top", linespacing=1.38)
        pdf.savefig(fig)
        plt.close(fig)

        # Page 3: System Design & Experimental Setup
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.07, 0.06, 0.86, 0.88])
        ax.axis("off")
        body_p3 = (
            "5. System Design and Implementation\n"
            "Pipeline on WSL Ubuntu with ns-3 (optimized build): manet-project3.cc (simulation & telemetry), run_matrix.py\n"
            "(10 parallel workers, checkpointing, LPT order), analyze_and_plot.py (Mean & 95% Student-t CI, plots),\n"
            "make_arch_diagram.py, reproduce.sh, demo_live.sh, and build_report.py. Fixed an AODV loopback ICMP\n"
            "Destination Unreachable loop on isolated nodes so all 75 runs finish cleanly.\n\n"
            "6. Experimental Setup and Methodology\n"
            "- Arena & Duration: 500x500 m, 200 s total, first 20 s excluded as warm-up.\n"
            "- PHY/MAC & Mobility: IEEE 802.11g (ErpOfdmRate6Mbps, 100 m range); static (0 m/s) or RWP with 2 s pause\n"
            "  (1, 10 m/s); 10 CBR UDP flows (128 B, 2 pkt/s, ports 9000..9009) across 5 seeds per scenario.\n"
            "- KPIs: PDR (%), Mean & p95 Delay (ms), Jitter (ms), NRL (CTRL/RX on UDP 654/698/269), Avg. Hops."
        )
        ax.text(0.0, 0.98, body_p3, fontsize=9.2, va="top", linespacing=1.38)
        pdf.savefig(fig)
        plt.close(fig)

        # Page 4: Results Table
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.05, 0.06, 0.90, 0.88])
        ax.axis("off")
        ax.text(0.0, 0.98, "7. Results and Discussion — Aggregated Table (Mean ± 95% CI)",
                fontsize=12, fontweight="bold", va="top", color="#111827")
        col_labels = ["Protocol", "Scenario", "PDR (%)", "Mean Delay", "p95 Delay", "NRL", "Avg. Hops"]
        cell_text = [
            [
                r["protocol"],
                f"N={int(r['n_nodes'])}, v={int(r['speed'])} m/s",
                f"{r['pdr_pct_mean']:.2f}±{r['pdr_pct_ci95']:.2f}%",
                f"{r['delay_mean_ms_mean']:.2f}±{r['delay_mean_ms_ci95']:.2f} ms",
                f"{r['delay_p95_ms_mean']:.2f}±{r['delay_p95_ms_ci95']:.2f} ms",
                f"{r['nrl_mean']:.2f}±{r['nrl_ci95']:.2f}",
                f"{r['avg_hops_mean']:.2f}±{r['avg_hops_ci95']:.2f}",
            ]
            for _, r in core.iterrows()
        ]
        tbl = ax.table(cellText=cell_text, colLabels=col_labels, loc="upper center", bbox=[0.0, 0.08, 1.0, 0.85])
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(8.0)
        for (row_idx, col_idx), cell in tbl.get_celld().items():
            if row_idx == 0:
                cell.set_facecolor("#1f4e79")
                cell.set_text_props(color="white", fontweight="bold")
            elif row_idx % 2 == 1:
                cell.set_facecolor("#F8FAFC")
        pdf.savefig(fig)
        plt.close(fig)

        # Pages 5-11: Figures 0-6
        figs = [
            ("fig0_architecture.png", "Figure 0. Experimental ns-3 Pipeline Architecture"),
            ("fig1_pdr_density_mobility.png", "Figure 1. Packet Delivery Ratio (PDR) Across Scenarios"),
            ("fig2_delay_mean.png", "Figure 2. Mean End-to-End Packet Delay Across Scenarios"),
            ("fig3_delay_p95.png", "Figure 3. 95th Percentile (p95) End-to-End Delay Across Scenarios"),
            ("fig4_nrl_overhead.png", "Figure 4. Normalized Routing Load (NRL) Across Scenarios"),
            ("fig5_hops_jitter.png", "Figure 5. Average Hop Count and Mean Packet Jitter Across Scenarios"),
            ("fig6_delay_cdf.png", "Figure 6. Empirical CDF of Packet Delay (N=50, 0 m/s vs. 10 m/s)"),
        ]
        for fname, title_f in figs:
            fpath = PLT / fname
            if not fpath.exists():
                continue
            fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
            fig.patch.set_facecolor("white")
            ax_img = fig.add_axes([0.05, 0.20, 0.90, 0.70])
            ax_img.axis("off")
            ax_img.imshow(Image.open(fpath))
            ax_txt = fig.add_axes([0.06, 0.05, 0.88, 0.11])
            ax_txt.axis("off")
            ax_txt.text(0.0, 0.8, title_f, fontsize=10.5, fontweight="bold", va="top", color="#111827")
            pdf.savefig(fig)
            plt.close(fig)

        # Page 12: Conclusions, Limitations, Contributions & References
        fig = plt.figure(figsize=(8.27, 11.69), dpi=150)
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.07, 0.06, 0.86, 0.88])
        ax.axis("off")
        body_p12 = (
            "8. Conclusions and Limitations\n"
            "Objectives achieved across 75 core runs. OLSR excels at high static density (~100% PDR, N=100); DSDV has\n"
            "higher NRL in dense/mobile topologies; AODV leads PDR at 10 m/s (~60.5%) with higher p95 tail delay.\n"
            "Limitations: fixed 6 Mbps rate, 100 m range without complex fading, 5 seeds. Future work: fading channels,\n"
            "bursty traffic, interval tuning, and more seeds.\n\n"
            "9. Individual Contributions\n"
            "- Badiceanu Vlad: ns-3 scenario/telemetry, AODV loopback fix, matrix runs, plotting & report pipeline.\n"
            "- Stanciu Rares: scenario validation, KPI/percentile analysis, density/mobility discussion, report drafting.\n"
            "- David Radu: GitHub repository management, reproducibility checks, result verification & demo support.\n\n"
            "10. References and Appendices\n"
            "[1] Perkins et al., AODV (RFC 3561); [2] Clausen & Jacquet, OLSR (RFC 3626); [3] Perkins & Bhagwat, DSDV\n"
            "(SIGCOMM 1994); [4] ns-3 Documentation; [5] IEEE 802.11g (2003). Scripts & CSVs in DataComm-Project."
        )
        ax.text(0.0, 0.98, body_p12, fontsize=9.2, va="top", linespacing=1.38)
        pdf.savefig(fig)
        plt.close(fig)

print("DONE_FULL_STRUCTURE_PDF:", pdf_path)
