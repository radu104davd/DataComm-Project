#!/usr/bin/env python3
from pathlib import Path
import shutil
import subprocess
import pandas as pd

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, Preformatted
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT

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

# 1. Write full LaTeX source (report/report.tex)
rows_tex = "\n        ".join(
    f"{r['protocol']} & N={int(r['n_nodes'])}, v={int(r['speed'])} m/s & "
    f"{fmt_cell(r, 'pdr_pct', 2, '%')} & {fmt_cell(r, 'delay_mean_ms', 2)} & "
    f"{fmt_cell(r, 'delay_p50_ms', 2)} & {fmt_cell(r, 'delay_p95_ms', 2)} & "
    f"{fmt_cell(r, 'nrl', 2)} & {fmt_cell(r, 'avg_hops', 2)} \\\\"
    for _, r in core.iterrows()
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
\lstset{basicstyle=\ttfamily\footnotesize,breaklines=true,frame=single,backgroundcolor=\color{gray!8}}

\begin{document}

\begin{titlepage}
    \centering
    \vspace*{1.8cm}
    {\Large \textbf{Data Communications (2026--2027)}\par}
    \vspace{0.4cm}
    {\large Final Project Technical Report --- Project 3: MANET Routing in \texttt{ns-3}\par}
    \vspace{1.8cm}
    {\huge \textbf{Comparative Analysis of MANET Routing Protocols (AODV, OLSR, DSDV) in ns-3 Under Density and Mobility}\par}
    \vspace{0.8cm}
    {\Large Variant: Standard \texttt{ns-3} MANET Comparison ($N \in \{25, 50, 100\}$, $v \in \{0, 1, 10\}\text{ m/s}$)\par}
    \vspace{2.0cm}
    \begin{tabular}{rl}
        \textbf{Project:} & Project 3 --- MANET/IoT Routing in \texttt{ns-3} \\
        \textbf{Students:} & Badiceanu Vlad, Stanciu Rares, David Radu \\
        \textbf{Course:} & Data Communications (2026--2027) \\
        \textbf{Submission Date:} & December 2026 \\
        \textbf{GitHub Repository:} & \url{https://github.com/radu104davd/DataComm-Project} \\
    \end{tabular}
    \vfill
    {\small Reproducible \texttt{ns-3} Simulation Benchmark, Statistical Telemetry, and Automated Reporting Pipeline\par}
\end{titlepage}

\section*{2. Abstract}
\addcontentsline{toc}{section}{2. Abstract}
This report presents a reproducible experimental evaluation of three core Mobile Ad-Hoc Network (MANET) routing protocols---\textbf{AODV} (reactive), \textbf{OLSR} (proactive with Multipoint Relays), and \textbf{DSDV} (proactive destination-sequenced)---in the \texttt{ns-3} network simulator (\texttt{optimized} profile). Across 75 independent runs (3 protocols $\times$ 5 density/mobility operating points $\times$ 5 RNG seeds) on a $500 \times 500\text{ m}$ square arena using IEEE 802.11g at a fixed $6\text{ Mbps}$ rate, a $100\text{ m}$ radio range, 10 Constant Bit Rate (CBR) UDP flows (128-byte payload, 2 packets/s, offered load $20\text{ pkt/s} = 20.48\text{ kbps}$), and a $20\text{ s}$ warm-up exclusion window, we quantify packet delivery ratio (PDR), mean, median (p50), and 95th-percentile (p95) end-to-end delay, packet jitter, average hop count, and normalized routing load (NRL) with 95\% Student-$t$ confidence intervals. At high static density ($N=100, v=0\text{ m/s}$), OLSR achieves nearly $100\%$ PDR with low delay ($2.51\text{ ms}$ mean), whereas DSDV incurs high NRL overhead ($30.17$) as periodic and triggered updates scale. Under high vehicular mobility ($N=50, v=10\text{ m/s}$), AODV achieves the highest PDR ($60.5\%$) through on-demand route discovery, at the cost of elevated p95 tail delay ($171.96\text{ ms}$).

\section{Introduction and Objectives}
Mobile Ad-Hoc Networks (MANETs) are infrastructure-less wireless networks in which mobile nodes communicate over a shared radio channel and simultaneously act as end hosts and multi-hop routers. Because links form and break dynamically as nodes move or experience channel contention, routing protocols must balance path availability, forwarding latency, and control overhead.

The scope of this project is a controlled simulation study of Project 3 in \texttt{ns-3} over a fixed $500 \times 500\text{ m}$ area. We investigate three specific questions: (1) how node density ($N \in \{25, 50, 100\}$ at $v = 0\text{ m/s}$) affects PDR, latency (mean, p50, p95), and NRL; (2) how node mobility ($v \in \{0, 1, 10\}\text{ m/s}$ at $N = 50$) impacts route stability, hop count, jitter, and delivery reliability; and (3) what trade-offs emerge between reactive and proactive routing paradigms across these regimes.

\section{Technical Background}
\textbf{AODV} (RFC 3561) is a reactive protocol that discovers routes on demand using Route Request (RREQ) flooding and Route Reply (RREP) unicasts, maintaining freshness with destination sequence numbers and signaling link failures via Route Error (RERR) messages. \textbf{OLSR} (RFC 3626) is a proactive link-state protocol that exchanges periodic \texttt{HELLO} and Topology Control (TC) messages and reduces flooding redundancy by selecting Multipoint Relays (MPRs). \textbf{DSDV} is a proactive distance-vector protocol using monotonically increasing destination sequence numbers and periodic plus triggered updates to maintain loop-free routing tables. All experiments run over IEEE 802.11g Ad-Hoc mode at a fixed $6\text{ Mbps}$ OFDM rate with connectionless CBR UDP traffic.

\section{System Design and Implementation}
The testbed runs on WSL Ubuntu with \texttt{ns-3} (\texttt{optimized} build) and separates execution, telemetry, statistical aggregation, plotting, and report generation into modular scripts (`ns3/manet-project3.cc`, `scripts/run_matrix.py`, `scripts/analyze_and_plot.py`, `scripts/make_arch_diagram.py`, `scripts/reproduce.sh`, `scripts/demo_live.sh`, and `scripts/build_report.py`). During implementation, we resolved an AODV loopback ICMP Destination Unreachable loop on isolated nodes by routing self-addressed loopback packets directly to local delivery, ensuring deterministic completion across all 75 runs.

\section{Experimental Setup and Methodology}
Each simulation runs for $200\text{ s}$ on a $500 \times 500\text{ m}$ area ($A = 250\,000\text{ m}^2$), discarding the first $20\text{ s}$ ($10\%$) as warm-up and evaluating $180\text{ s}$ of steady-state operation. With radio range $r = 100\text{ m}$, average neighbor density is $\rho = \frac{n \cdot \pi \cdot r^2}{A}$, corresponding to $\approx 3.14$ neighbors/node at $N=25$ (sparse), $\approx 6.28$ at $N=50$ (medium), and $\approx 12.57$ at $N=100$ (dense).

The core matrix comprises 75 runs: 3 protocols (AODV, OLSR, DSDV) $\times$ 5 points ($\{25, 50, 100\}$ nodes at $0\text{ m/s}$, plus $\{1, 10\}\text{ m/s}$ at $50$ nodes) $\times$ 5 RNG seeds. Traffic consists of 10 CBR UDP flows (128 B payload, 2 pkt/s per flow, ports $9000\dots 9009$), yielding an aggregate offered load of $20\text{ pkt/s}$ ($20.48\text{ kbps}$ payload) and $\approx 3\,600$ steady-state TX packets per run ($18\,000$ samples per matrix point). Control packets are counted post-warm-up on IPv4 UDP ports 654 (AODV), 698 (OLSR), and 269 (DSDV).

\section{Results and Discussion}
\begin{table}[htbp]
\centering
\caption{Aggregated core matrix results across 5 seeds (Mean $\pm$ 95\% Student-$t$ CI; offered load $20\text{ pkt/s} = 20.48\text{ kbps}$, $180\text{ s}$ steady state, $\approx 3\,600$ TX packets/run).}
\label{tab:results}
\scriptsize
\begin{tabular}{llcccccc}
\toprule
Protocol & Scenario & PDR & Mean Delay (ms) & p50 Delay (ms) & p95 Delay (ms) & NRL & Avg. Hops \\
\midrule
        """ + rows_tex + r"""
\bottomrule
\end{tabular}
\end{table}

\section{Conclusions and Limitations}
All project objectives and the 75-run core matrix were completed. OLSR performs best in dense static topologies ($N=100$, $\sim 100\%$ PDR, $2.51\text{ ms}$ mean delay), DSDV incurs the highest NRL in dense and mobile topologies, and AODV preserves the highest PDR under high mobility ($10\text{ m/s}$, $60.5\%$) at the cost of higher p95 tail delay ($171.96\text{ ms}$). Limitations include fixed $6\text{ Mbps}$ rate, deterministic $100\text{ m}$ range without fading, and 5 seeds per point.

\section{Individual Contributions and AI Declaration}
\begin{itemize}
    \item \textbf{Badiceanu Vlad:} Implemented and debugged \texttt{ns3/manet-project3.cc} (including the AODV loopback ICMP fix), executed the 75-run simulation matrix, and built the statistical plotting and report pipeline.
    \item \textbf{Stanciu Rares:} Verified KPI definitions (PDR, p50/p95 latency, jitter, NRL, hop count), analyzed density/mobility trade-offs, and contributed to report drafting.
    \item \textbf{David Radu:} Managed the GitHub repository structure, verified single-command reproducibility scripts and documentation, and supported result validation.
\end{itemize}
\textbf{AI Assistance Declaration:} In accordance with course rules, we declare that AI coding/writing assistance was used for scripting boilerplate, debugging support, and LaTeX/formatting refinement; all team members have reviewed, understood, and can explain every line of code, configuration, and result submitted.

\section{References and Appendices}
\begin{enumerate}
    \item C. E. Perkins, E. M. Belding-Royer, and S. R. Das, ``Ad hoc On-Demand Distance Vector (AODV) Routing,'' RFC 3561, 2003.
    \item T. Clausen and P. Jacquet, ``Optimized Link State Routing Protocol (OLSR),'' RFC 3626, 2003.
    \item C. E. Perkins and P. Bhagwat, ``Highly Dynamic Destination-Sequenced Distance-Vector Routing (DSDV) for Mobile Computers,'' \emph{ACM SIGCOMM}, 1994.
    \item \texttt{ns-3} Network Simulator Documentation, \url{https://www.nsnam.org/documentation/}.
    \item IEEE Std 802.11g, Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications, 2003.
\end{enumerate}

\end{document}
"""

tex_path = REP / "report.tex"
tex_path.write_text(tex_content, encoding="utf-8")

# 2. Build clean, publication-grade multi-page PDF via ReportLab (Cover + 9 content pages + References/Appendix)
pdf_path = REP / "report.pdf"
if pdf_path.exists():
    pdf_path.unlink()

doc = SimpleDocTemplate(
    str(pdf_path),
    pagesize=A4,
    leftMargin=2.0*cm,
    rightMargin=2.0*cm,
    topMargin=2.0*cm,
    bottomMargin=2.0*cm,
    title="Comparative Analysis of MANET Routing Protocols (AODV, OLSR, DSDV) in ns-3",
    author="Badiceanu Vlad, Stanciu Rares, David Radu",
)

styles = getSampleStyleSheet()
st_title = ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=20, leading=25, spaceAfter=14, textColor=colors.HexColor("#111827"))
st_sub = ParagraphStyle("SubCustom", parent=styles["Normal"], fontSize=12, leading=16, alignment=TA_CENTER, textColor=colors.HexColor("#1F4E79"), spaceAfter=10)
st_h1 = ParagraphStyle("H1Custom", parent=styles["Heading1"], fontSize=13.5, leading=17, spaceBefore=12, spaceAfter=6, textColor=colors.HexColor("#1F4E79"))
st_h2 = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=11.2, leading=14.5, spaceBefore=9, spaceAfter=4, textColor=colors.HexColor("#111827"))
st_body = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontSize=10, leading=14.2, alignment=TA_JUSTIFY, spaceAfter=7, textColor=colors.HexColor("#1F2937"))
st_bullet = ParagraphStyle("BulletCustom", parent=st_body, leftIndent=14, firstLineIndent=-8, spaceAfter=4)
st_cap = ParagraphStyle("CapCustom", parent=styles["Normal"], fontSize=8.8, leading=11.5, alignment=TA_CENTER, textColor=colors.HexColor("#4B5563"), spaceBefore=3, spaceAfter=10)
st_code = ParagraphStyle("CodeCustom", parent=styles["Code"], fontSize=8.2, leading=10.5, backColor=colors.HexColor("#F3F4F6"), borderPadding=6, spaceAfter=8)

def add_footer(canvas, doc_obj):
    canvas.saveState()
    page_num = canvas.getPageNumber()
    if page_num > 1:
        canvas.setFont("Helvetica", 8.5)
        canvas.setFillColor(colors.HexColor("#6B7280"))
        canvas.drawString(2.0*cm, 1.25*cm, "Data Communications (2026–2027) — Project 3: MANET Routing (AODV, OLSR, DSDV)")
        canvas.drawRightString(A4[0] - 2.0*cm, 1.25*cm, f"Page {page_num}")
    canvas.restoreState()

def add_fig(fname, caption, w_cm=16.4):
    fpath = PLT / fname
    from PIL import Image as PILImage
    with PILImage.open(fpath) as im:
        iw, ih = im.size
    h_cm = w_cm * (ih / float(iw))
    return [RLImage(str(fpath), width=w_cm*cm, height=h_cm*cm), Paragraph(caption, st_cap)]

story = []

# --- PAGE 1: COVER PAGE ---
story.append(Spacer(1, 2.2*cm))
story.append(Paragraph("Data Communications (2026–2027)", st_sub))
story.append(Paragraph("Final Project Technical Report — Project 3", st_sub))
story.append(Spacer(1, 1.2*cm))
story.append(Paragraph("Comparative Analysis of MANET Routing Protocols (AODV, OLSR, DSDV) in ns-3 Under Density and Mobility", st_title))
story.append(Spacer(1, 0.5*cm))
story.append(Paragraph("Variant: Standard ns-3 MANET Comparison (Density N in {25, 50, 100} and Mobility v in {0, 1, 10} m/s)", st_sub))
story.append(Spacer(1, 2.0*cm))

meta_data = [
    ["Project:", "Project 3 — MANET/IoT Routing in ns-3 (AODV vs. OLSR vs. DSDV)"],
    ["Students:", "Badiceanu Vlad, Stanciu Rares, David Radu"],
    ["Course:", "Data Communications (2026–2027)"],
    ["Submission Date:", "December 2026"],
    ["GitHub Repository:", "https://github.com/radu104davd/DataComm-Project"],
]
meta_tbl = Table(meta_data, colWidths=[4.2*cm, 12.2*cm])
meta_tbl.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
    ("FONTSIZE", (0, 0), (-1, -1), 10),
    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1F4E79")),
    ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#111827")),
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
    ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
    ("TOPPADDING", (0, 0), (-1, -1), 7),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ("LEFTPADDING", (0, 0), (-1, -1), 10),
]))
story.append(meta_tbl)
story.append(Spacer(1, 2.5*cm))
story.append(Paragraph("Reproducible ns-3 Simulation Benchmark, Statistical Telemetry, and Automated Reporting Pipeline", st_cap))
story.append(PageBreak())

# --- SECTION 2: ABSTRACT ---
story.append(Paragraph("2. Abstract", st_h1))
story.append(Paragraph(
    "This report presents a reproducible experimental evaluation of three core Mobile Ad-Hoc Network (MANET) routing protocols—"
    "<b>AODV</b> (reactive), <b>OLSR</b> (proactive with Multipoint Relays), and <b>DSDV</b> (proactive destination-sequenced)—in the "
    "<b>ns-3</b> discrete-event network simulator (<i>optimized</i> profile). Across 75 independent runs (3 protocols × 5 density/mobility "
    "operating points × 5 RNG seeds) on a 500 m × 500 m square arena using IEEE 802.11g at a fixed 6 Mbps rate, a 100 m radio range, "
    "10 Constant Bit Rate (CBR) UDP flows (128-byte payload, 2 packets/s per flow; total offered load 20 pkt/s or 20.48 kbps), and a 20 s "
    "warm-up exclusion window, we quantify packet delivery ratio (PDR), mean, median (p50), and 95th-percentile (p95) end-to-end delay, "
    "packet jitter, average hop count, and normalized routing load (NRL) with 95% Student-<i>t</i> confidence intervals. At high static density "
    "(N = 100, v = 0 m/s), OLSR achieves 100.0% PDR with low delay (2.51 ms mean), whereas DSDV incurs high NRL overhead (30.17) as periodic "
    "and triggered updates scale. Under high vehicular mobility (N = 50, v = 10 m/s), AODV preserves the highest PDR (60.5%) via on-demand "
    "route discovery, at the cost of elevated p95 tail delay (171.96 ms) when packets buffer during route setup.",
    st_body
))

# --- SECTION 3: INTRODUCTION AND OBJECTIVES ---
story.append(Paragraph("3. Introduction and Objectives", st_h1))
story.append(Paragraph(
    "Mobile Ad-Hoc Networks (MANETs) are self-configuring, infrastructure-less wireless networks in which nodes communicate over a shared "
    "radio medium and simultaneously act as end hosts and multi-hop packet forwarders. Unlike cellular or wired enterprise networks, MANETs "
    "operate without fixed base stations, centralized controllers, or pre-provisioned backhaul links. Node mobility, propagation range limits, "
    "and MAC-layer contention cause neighbor sets and multi-hop paths to change continuously. Selecting an appropriate routing protocol is "
    "therefore critical: excessive control broadcasts consume scarce wireless airtime and trigger collisions, while stale routing entries "
    "cause packet drops or prolonged queueing delays.",
    st_body
))
story.append(Paragraph(
    "The scope of this project is a controlled, reproducible simulation evaluation of Project 3 in <b>ns-3</b> over a fixed 500 m × 500 m "
    "topology using IEEE 802.11g (6 Mbps, 100 m range) and 10 CBR UDP flows. Specifically, this study investigates three concrete questions:",
    st_body
))
story.append(Paragraph("• <b>Density Impact (v = 0 m/s):</b> How does scaling node count from sparse (N = 25) to medium (N = 50) and dense (N = 100) regimes affect PDR, mean/p50/p95 delay, and control overhead (NRL) for AODV, OLSR, and DSDV?", st_bullet))
story.append(Paragraph("• <b>Mobility Impact (N = 50):</b> How does increasing node speed from static (0 m/s) to pedestrian (1 m/s) and vehicular (10 m/s) regimes affect route stability, hop count, inter-packet jitter, and packet delivery reliability?", st_bullet))
story.append(Paragraph("• <b>Protocol Trade-Offs and Experimental Validity:</b> What fundamental trade-offs emerge between delivery reliability, tail latency, and control overhead, and how do simulation edge cases (such as network partitions and loopback ICMP handling) affect measurement accuracy?", st_bullet))

# --- SECTION 4: TECHNICAL BACKGROUND ---
story.append(Paragraph("4. Technical Background", st_h1))
story.append(Paragraph(
    "MANET routing protocols fall into two primary paradigms: reactive (on-demand) and proactive (table-driven). "
    "<b>Ad-hoc On-Demand Distance Vector (AODV, RFC 3561)</b> establishes routes only when a source node has data packets to transmit and lacks "
    "a valid route. The source floods a Route Request (RREQ) across the network; either the destination or an intermediate node possessing a "
    "sufficiently fresh route (verified via destination sequence numbers) returns a unicast Route Reply (RREP). When an active link breaks, "
    "upstream nodes propagate Route Error (RERR) notifications so affected sources can initiate route rediscovery. While AODV avoids periodic "
    "routing advertisements in idle regions, route acquisition introduces queueing delay and RREQ flood bursts during frequent topology changes.",
    st_body
))
story.append(Paragraph(
    "<b>Optimized Link State Routing (OLSR, RFC 3626)</b> is a proactive link-state protocol designed to minimize flooding overhead in dense "
    "wireless networks. Nodes periodically exchange <i>HELLO</i> messages to detect one-hop neighbors and two-hop neighborhood topology, and "
    "disseminate Topology Control (TC) messages to compute shortest paths. Rather than having every node retransmit broadcast TC messages, "
    "each node selects a minimal subset of one-hop neighbors as <b>Multipoint Relays (MPRs)</b> covering all two-hop neighbors. Only MPR "
    "selectors forward TC traffic, curbing control overhead while maintaining immediately available routes.",
    st_body
))
story.append(Paragraph(
    "<b>Destination-Sequenced Distance-Vector (DSDV)</b> is a proactive table-driven protocol based on the distributed Bellman-Ford algorithm, "
    "augmented with monotonically increasing destination sequence numbers to guarantee loop freedom. Each node advertises its routing table "
    "periodically and issues triggered incremental updates whenever significant path or metric changes occur. At the link and physical layers, "
    "<b>IEEE 802.11g</b> operates in ad-hoc mode using OFDM modulation at a fixed 6 Mbps rate with CSMA/CA channel access, while connectionless "
    "CBR UDP flows expose routing drops and queueing delays directly without TCP congestion control masking network behavior.",
    st_body
))

# --- SECTION 5: SYSTEM DESIGN AND IMPLEMENTATION ---
story.append(Paragraph("5. System Design and Implementation", st_h1))
story.append(Paragraph(
    "We built a modular simulation, telemetry, and statistical analysis pipeline in <b>DataComm-Project</b> running on WSL Ubuntu with "
    "<b>ns-3</b> compiled in <i>optimized</i> mode. All components are decoupled into standalone scripts so that raw simulations, post-processing, "
    "visualization, and report generation are fully automated and reproducible from a single command.",
    st_body
))
story.extend(add_fig("fig0_architecture.png", "Figure 1: End-to-end ns-3 simulation, telemetry extraction, statistical aggregation, and reporting architecture.", w_cm=16.2))
story.append(Paragraph("• <b>Simulation Core (ns3/manet-project3.cc):</b> Configures the 500 m × 500 m topology, IEEE 802.11g PHY/MAC, mobility model, selected routing protocol (AODV, OLSR, or DSDV), IPv4 addressing, and 10 CBR UDP flows on destination ports 9000–9009. Custom hooks record per-packet TX/RX timestamps and hop counts after the warm-up window and count IPv4 control packets on routing UDP ports 654 (AODV), 698 (OLSR), and 269 (DSDV).", st_bullet))
story.append(Paragraph("• <b>Parallel Batch Runner (scripts/run_matrix.py):</b> Executes the 75-run experiment matrix across 10 parallel worker processes using longest-processing-time (LPT) scheduling (running 100-node cases first) and checkpointing, completing the entire matrix in ~3.8 minutes.", st_bullet))
story.append(Paragraph("• <b>Statistical Analyzer & Plotter (scripts/analyze_and_plot.py):</b> Parses per-packet CSV logs, computes per-run KPIs, aggregates 5-seed means and 95% Student-<i>t</i> confidence intervals, and exports high-resolution 300 DPI figures.", st_bullet))
story.append(Paragraph("• <b>Reproducibility & Reporting (scripts/reproduce.sh, scripts/demo_live.sh, scripts/build_report.py):</b> Provides a one-command full reproduction workflow, a fast (<30 s) live demo across all three protocols, and automated PDF report generation.", st_bullet))
story.append(Paragraph(
    "<b>Critical Bug Fix Implemented:</b> During initial validation of sparse and partitioned topologies, packets expiring in AODV queues could "
    "trigger local ICMP Destination Unreachable messages addressed to the node itself that looped repeatedly on the loopback interface at a "
    "constant simulation timestamp. Our team patched the forwarding path so self-addressed loopback packets are delivered locally without "
    "re-entering routing, eliminating simulation stalls across all 75 runs.",
    st_body
))

# --- SECTION 6: EXPERIMENTAL SETUP AND METHODOLOGY ---
story.append(Paragraph("6. Experimental Setup and Methodology", st_h1))
story.append(Paragraph(
    "To ensure a fair like-for-like comparison, all three protocols are evaluated on identical node placements, mobility trajectories, traffic "
    "schedules, simulation durations, and RNG seeds using a single simulated discrete-event clock in <b>ns-3</b>.",
    st_body
))
story.append(Paragraph("• <b>Arena & Warm-Up Rule:</b> Fixed 500 m × 500 m area (A = 250,000 m²), 200 s simulated duration, with the first 20 s (10%) discarded as warm-up so initial neighbor discovery and table stabilization do not bias steady-state measurements (180 s effective measurement window).", st_bullet))
story.append(Paragraph("• <b>Radio & Density Definition:</b> IEEE 802.11g Ad-Hoc mode, fixed ErpOfdmRate6Mbps, RangePropagationLossModel with MaxRange = 100 m (πr² ≈ 31,416 m²). Average neighbor density ρ = (n · π · r²) / A equals ≈ 3.14 neighbors/node at N = 25 (sparse), ≈ 6.28 at N = 50 (medium), and ≈ 12.57 at N = 100 (dense).", st_bullet))
story.append(Paragraph("• <b>Mobility Models:</b> ConstantPositionMobilityModel for static scenarios (v = 0 m/s) and RandomWaypointMobilityModel with 2 s pause time for v = 1 m/s (pedestrian) and v = 10 m/s (vehicular), instantiated prior to routing so trajectories remain identical across protocols for a given seed.", st_bullet))
story.append(Paragraph("• <b>Traffic & Sanity Numbers:</b> 10 CBR UDP flows sending 128-byte payloads at 2 packets/s per flow (ports 9000–9009), corresponding to an aggregate offered load of <b>20 packets/s (20.48 kbps payload)</b> and <b>~3,600 steady-state TX packets per run</b> (~18,000 TX samples per 5-seed matrix point).", st_bullet))
story.append(Paragraph("• <b>Core Experiment Matrix:</b> 3 protocols (AODV, OLSR, DSDV) × 5 operating points (N ∈ {25, 50, 100} at 0 m/s; v ∈ {1, 10} m/s at N = 50) × 5 independent RNG seeds = <b>75 runs</b>.", st_bullet))

story.append(Paragraph("6.1 Key Performance Indicator (KPI) Definitions", st_h2))
story.append(Paragraph("• <b>Packet Delivery Ratio (PDR, %):</b> Percentage of steady-state transmitted data packets successfully received at their destinations: PDR = 100 × (RX / TX).", st_bullet))
story.append(Paragraph("• <b>End-to-End Delay (ms; Mean, p50, p95):</b> One-way packet transit time from application TX to RX (delay_ms = (t_rx − t_tx) × 1000), summarized by sample mean, median (p50), and 95th percentile (p95).", st_bullet))
story.append(Paragraph("• <b>Packet Jitter (ms):</b> Mean absolute delay difference between consecutive received packets within each flow: Jitter = mean(|delay_{k+1} − delay_k|).", st_bullet))
story.append(Paragraph("• <b>Normalized Routing Load (NRL, ratio):</b> Total steady-state routing control packets transmitted divided by total data packets delivered: NRL = CTRL / RX.", st_bullet))
story.append(Paragraph("• <b>Average Hop Count (hops):</b> Mean number of wireless hops traversed per received packet, computed from IPv4 TTL decrements.", st_bullet))
story.append(Paragraph(
    "For every protocol–scenario pair across n = 5 seeds, we report the sample mean and two-sided 95% Student-<i>t</i> confidence interval "
    "CI_95 = t_{0.975, 4} · (s / √5), where t_{0.975, 4} ≈ 2.776 and s is the sample standard deviation.",
    st_body
))

# --- SECTION 7: RESULTS AND DISCUSSION ---
story.append(Paragraph("7. Results and Discussion", st_h1))
story.append(Paragraph(
    "Table 1 summarizes the aggregated steady-state results (mean ± 95% CI across 5 seeds) for all 15 protocol–scenario combinations in the "
    "75-run core matrix, including both p50 and p95 latency percentiles alongside sanity parameters.",
    st_body
))

tbl_header = ["Protocol", "Scenario", "PDR (%)", "Mean Delay", "p50 Delay", "p95 Delay", "NRL", "Avg. Hops"]
tbl_rows = [tbl_header]
for _, r in core.iterrows():
    tbl_rows.append([
        str(r["protocol"]),
        f"N={int(r['n_nodes'])}, v={int(r['speed'])} m/s",
        f"{r['pdr_pct_mean']:.2f}±{r['pdr_pct_ci95']:.2f}%",
        f"{r['delay_mean_ms_mean']:.2f}±{r['delay_mean_ms_ci95']:.2f} ms",
        f"{r['delay_p50_ms_mean']:.2f}±{r['delay_p50_ms_ci95']:.2f} ms",
        f"{r['delay_p95_ms_mean']:.2f}±{r['delay_p95_ms_ci95']:.2f} ms",
        f"{r['nrl_mean']:.2f}±{r['nrl_ci95']:.2f}",
        f"{r['avg_hops_mean']:.2f}±{r['avg_hops_ci95']:.2f}",
    ])

res_tbl = Table(tbl_rows, colWidths=[1.5*cm, 2.3*cm, 2.3*cm, 2.35*cm, 2.25*cm, 2.45*cm, 1.85*cm, 1.85*cm], repeatRows=1)
res_tbl.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
    ("FONTSIZE", (0, 0), (-1, -1), 7.4),
    ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
    ("ALIGN", (0, 0), (1, -1), "LEFT"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("LEFTPADDING", (0, 0), (-1, -1), 4),
    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
]))
story.append(res_tbl)
story.append(Paragraph("Table 1: Aggregated results across 5 seeds (Mean ± 95% Student-t CI; offered load 20 pkt/s = 20.48 kbps, 180 s steady state, ~3,600 TX samples/run).", st_cap))

story.append(Paragraph("7.1 Effect of Node Density (Static, v = 0 m/s)", st_h2))
story.append(Paragraph(
    "As shown in Figure 2 and Figure 3, node density is the dominant factor governing connectivity in a 500 m × 500 m area with a 100 m radio "
    "range. At sparse density (N = 25, ≈ 3.14 neighbors/node), random node placements frequently leave source–destination pairs disconnected "
    "or separated by fragile multi-hop bridges. All three protocols yield an identical mean PDR of 22.0% with wide 95% confidence intervals "
    "(±22.36%), confirming that topological partitioning rather than routing logic limits delivery in sparse networks (all 5 seeds were retained "
    "per experimental guidelines).",
    st_body
))
story.append(Paragraph(
    "At medium density (N = 50, ≈ 6.28 neighbors/node), multi-hop paths form reliably and PDR increases sharply to 83.5% (AODV), 84.0% (OLSR), "
    "and 80.5% (DSDV). At high density (N = 100, ≈ 12.57 neighbors/node), <b>OLSR</b> reaches <b>100.0% PDR</b> with a mean delay of 2.51 ms "
    "and moderate NRL (4.45), because MPR selection suppresses redundant topology broadcasts. In contrast, <b>DSDV</b> exhibits a spike in "
    "routing overhead (NRL = 30.17) at N = 100 as periodic and triggered distance-vector updates propagate across dense neighbor tables, while "
    "AODV achieves 93.2% PDR with moderate NRL (12.32).",
    st_body
))
story.extend(add_fig("fig1_pdr_density_mobility.png", "Figure 2: Packet Delivery Ratio (PDR) across all density and mobility scenarios (5-seed mean and 95% CI).", w_cm=16.0))
story.extend(add_fig("fig2_delay_mean.png", "Figure 3: Mean end-to-end packet delay across density and mobility scenarios (5-seed mean).", w_cm=16.0))

story.append(Paragraph("7.2 Effect of Node Mobility (N = 50, v in {0, 1, 10} m/s)", st_h2))
story.append(Paragraph(
    "Figures 4, 5, 6, and 7 examine latency tails (p95), control overhead (NRL), hop counts, packet jitter, and empirical delay distributions "
    "under mobility. At pedestrian speed (v = 1 m/s), topology changes occur gradually: AODV (86.2% PDR, 10.31 ms mean delay) slightly "
    "outperforms OLSR (78.7% PDR, 4.56 ms) and DSDV (70.6% PDR, 36.39 ms). At high vehicular speed (v = 10 m/s), link lifetimes shorten "
    "dramatically and proactive routing tables become stale between periodic update intervals, causing OLSR and DSDV PDR to drop to 25.7% and "
    "24.4%, respectively.",
    st_body
))
story.append(Paragraph(
    "By contrast, reactive <b>AODV</b> maintains <b>60.5% PDR</b> at 10 m/s because it discovers fresh routes on demand when active links break. "
    "However, this resilience incurs a clear latency trade-off: packets buffered while awaiting RREQ/RREP route rediscovery push AODV's mean "
    "delay to 77.47 ms and p95 tail delay to 171.96 ms, as reflected in the rightward upper-tail shift of the vehicular ECDF in Figure 7. "
    "Meanwhile, average hop counts decrease at 10 m/s (from ~5.3–5.8 hops static down to ~1.6–2.9 hops) because long multi-hop paths break "
    "before packets traverse them, leaving shorter 1–3 hop paths to dominate delivered packets. All 75 core runs completed cleanly with zero "
    "incomplete experiments.",
    st_body
))
story.extend(add_fig("fig3_delay_p95.png", "Figure 4: 95th percentile (p95) end-to-end packet delay across scenarios (5-seed mean).", w_cm=16.0))
story.extend(add_fig("fig4_nrl_overhead.png", "Figure 5: Normalized Routing Load (NRL) across density and mobility scenarios (5-seed mean).", w_cm=16.0))
story.extend(add_fig("fig5_hops_jitter.png", "Figure 6: Average hop count and mean packet jitter across scenarios (5-seed mean).", w_cm=16.0))
story.extend(add_fig("fig6_delay_cdf.png", "Figure 7: Empirical CDF of packet delay for N = 50 (static 0 m/s vs. vehicular 10 m/s).", w_cm=16.0))

# --- SECTION 8: CONCLUSIONS AND LIMITATIONS ---
story.append(Paragraph("8. Conclusions and Limitations", st_h1))
story.append(Paragraph(
    "All project objectives were achieved: we built a deterministic, single-clock <b>ns-3</b> testbed comparing AODV, OLSR, and DSDV across "
    "all 75 required core runs, validated telemetry against warm-up and loopback edge cases, computed 5-seed means with 95% confidence "
    "intervals and p50/p95 latency percentiles, and automated plot and report generation.",
    st_body
))
story.append(Paragraph("• <b>Key Finding 1 (Dense Static Networks):</b> At N = 100 (v = 0 m/s), proactive <b>OLSR</b> achieves 100.0% PDR and 2.51 ms mean delay while keeping NRL low (4.45) via MPR flooding reduction.", st_bullet))
story.append(Paragraph("• <b>Key Finding 2 (High Mobility Resilience vs. Tail Latency):</b> At v = 10 m/s (N = 50), reactive <b>AODV</b> delivers 60.5% of packets (more than double OLSR's 25.7% and DSDV's 24.4%), but route-discovery buffering elevates p95 delay to 171.96 ms.", st_bullet))
story.append(Paragraph("• <b>Key Finding 3 (Control Overhead Scaling):</b> <b>DSDV</b> incurs substantial routing overhead (NRL = 30.17 at N = 100 static and 32.00 at 10 m/s) due to periodic and triggered distance-vector broadcasts.", st_bullet))
story.append(Paragraph(
    "<b>Limitations and Future Work:</b> The simulation uses a fixed 6 Mbps rate, an idealized 100 m range propagation loss model without "
    "multi-path fading or obstacles, and 5 RNG seeds per point. Realistic extensions include evaluating stochastic shadowing/fading channels, "
    "measuring energy per delivered packet with <i>WifiRadioEnergyModel</i>, testing bursty traffic workloads (10 Hz bursts), and tuning OLSR "
    "HELLO/TC intervals for high-speed mobility.",
    st_body
))

# --- SECTION 9: INDIVIDUAL CONTRIBUTIONS & AI DECLARATION ---
story.append(Paragraph("9. Individual Contributions and AI Declaration", st_h1))
story.append(Paragraph("• <b>Badiceanu Vlad:</b> Implemented and debugged the ns-3 simulation scenario (ns3/manet-project3.cc), resolved the AODV loopback ICMP stall, executed the 75-run simulation matrix, and built the statistical plotting and report pipeline.", st_bullet))
story.append(Paragraph("• <b>Stanciu Rares:</b> Verified KPI calculations (PDR, mean/p50/p95 latency, jitter, NRL, hop count), analyzed density and mobility trade-offs across protocols, and contributed to technical report writing.", st_bullet))
story.append(Paragraph("• <b>David Radu:</b> Managed GitHub repository organization and version control, verified single-command reproducibility scripts and README instructions, and supported result validation and presentation preparation.", st_bullet))
story.append(Paragraph(
    "<b>AI Assistance Declaration:</b> In accordance with course guidelines, we declare that AI assistance was used for scripting boilerplate, "
    "debugging support, and text/LaTeX formatting refinement. Every team member has reviewed, understood, and can explain every line of code, "
    "configuration parameter, and experimental result submitted in this repository and report.",
    st_body
))

# --- SECTION 10: REFERENCES AND APPENDICES ---
story.append(Paragraph("10. References and Appendices", st_h1))
story.append(Paragraph("10.1 References", st_h2))
story.append(Paragraph("[1] C. E. Perkins, E. M. Belding-Royer, and S. R. Das, \"Ad hoc On-Demand Distance Vector (AODV) Routing,\" IETF RFC 3561, July 2003.", st_bullet))
story.append(Paragraph("[2] T. Clausen and P. Jacquet, \"Optimized Link State Routing Protocol (OLSR),\" IETF RFC 3626, October 2003.", st_bullet))
story.append(Paragraph("[3] C. E. Perkins and P. Bhagwat, \"Highly Dynamic Destination-Sequenced Distance-Vector Routing (DSDV) for Mobile Computers,\" ACM SIGCOMM Computer Communication Review, vol. 24, no. 4, pp. 234–244, 1994.", st_bullet))
story.append(Paragraph("[4] ns-3 Network Simulator Project, \"ns-3 Model Library & Reference Manual,\" https://www.nsnam.org/documentation/.", st_bullet))
story.append(Paragraph("[5] IEEE Computer Society, \"IEEE Std 802.11g-2003: Further Higher Data Rate Extension in the 2.4 GHz Band,\" 2003.", st_bullet))

story.append(Paragraph("10.2 Appendix A: Key Simulation Configurations and Reproduction Commands", st_h2))
story.append(Paragraph(
    "Core parameters: 500 m × 500 m arena, 200 s duration (first 20 s excluded as warm-up), IEEE 802.11g Ad-Hoc (ErpOfdmRate6Mbps, "
    "RangePropagationLossModel MaxRange = 100 m), 10 CBR UDP flows (128 B payload, 2 pkt/s, destination ports 9000–9009), RandomWaypointMobilityModel "
    "(2 s pause) for mobile runs, and 5 RNG seeds per operating point.",
    st_body
))
story.append(Preformatted(
    "cd ~/workspace/DataComm-Project\n"
    "./scripts/reproduce.sh          # Builds ns-3 scenario, runs 75 simulations, plots & report\n"
    "./scripts/demo_live.sh          # Fast (<30 s) live demo across AODV, OLSR, and DSDV\n"
    "python3 scripts/build_report.py # Regenerates report/report.tex and report/report.pdf",
    st_code
))

story.append(Paragraph("10.3 Appendix B: Repository Artifacts and Sample Summary Output", st_h2))
story.append(Paragraph(
    "All aggregated metrics are saved in results/summary_ci95.csv and results/all_runs_metrics.csv, high-resolution figures are stored in "
    "plots/fig0_architecture.png through plots/fig6_delay_cdf.png, and the source report is maintained in report/report.tex and report/report.pdf.",
    st_body
))

doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
print("Generated final English ReportLab PDF:", pdf_path)
