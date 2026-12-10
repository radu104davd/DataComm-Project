#!/usr/bin/env python3
from pathlib import Path
import pandas as pd

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, Preformatted
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from PIL import Image as PILImage
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

pdfmetrics.registerFont(TTFont("DejaVuSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuSans-Oblique", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuSans-BoldOblique", "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"))
registerFontFamily("DejaVuSans", normal="DejaVuSans", bold="DejaVuSans-Bold", italic="DejaVuSans-Oblique", boldItalic="DejaVuSans-BoldOblique")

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
        \textbf{Students:} & Bădiceanu Vlad-Ştefan, David Radu-Mihai, Stanciu Rareş-Horia \\
        \textbf{Course:} & Data Communications (2026--2027) \\
        \textbf{Submission Date:} & December 2026 \\
        \textbf{GitHub Repository:} & \url{https://github.com/radu104davd/DataComm-Project} \\
    \end{tabular}
    \vfill
    {\small Reproducible \texttt{ns-3} Simulation Benchmark, Statistical Telemetry, and Automated Reporting Pipeline\par}
\end{titlepage}

\section*{2. Abstract}
\addcontentsline{toc}{section}{2. Abstract}
This report presents a reproducible experimental evaluation of three core Mobile Ad-Hoc Network (MANET) routing protocols---\textbf{AODV} (reactive), \textbf{OLSR} (proactive with Multipoint Relays), and \textbf{DSDV} (proactive destination-sequenced)---in the \texttt{ns-3} network simulator (\texttt{optimized} profile). Across 75 independent runs (3 protocols $\times$ 5 density/mobility operating points $\times$ 5 RNG seeds) on a $500 \times 500\text{ m}$ square arena using IEEE 802.11g at a fixed $6\text{ Mbps}$ rate, a $100\text{ m}$ radio range, 10 Constant Bit Rate (CBR) UDP flows (128-byte payload, 2 packets/s per flow; offered load $20\text{ pkt/s} = 20.48\text{ kbps}$), and a $20\text{ s}$ warm-up exclusion window, we quantify packet delivery ratio (PDR), mean, median (p50), and 95th-percentile (p95) end-to-end delay, packet jitter, average hop count, and normalized routing load (NRL) with 95\% Student-$t$ confidence intervals. At high static density ($N=100, v=0\text{ m/s}$), OLSR achieves $100.0\%$ PDR with low delay ($2.51\text{ ms}$ mean), whereas DSDV incurs high NRL overhead ($30.17$) as periodic and triggered updates scale. Under high vehicular mobility ($N=50, v=10\text{ m/s}$), AODV achieves the highest PDR ($60.5\%$) through on-demand route discovery, at the cost of elevated p95 tail delay ($171.96\text{ ms}$).

\section{Introduction and Objectives}
Mobile Ad-Hoc Networks (MANETs) are infrastructure-less wireless networks in which nodes communicate over a shared radio channel and simultaneously act as end hosts and multi-hop forwarders. Because there are no fixed access points or wired backhaul links, routing paths must be formed and maintained dynamically across wireless links subject to range limits, mobility, and medium contention. Understanding how reactive and proactive routing protocols behave under varying node densities and speeds is essential for predicting when multi-hop wireless networks deliver reliably and when control overhead or route discovery latency degrades performance.

\section{Technical Background}
\textbf{AODV} (RFC 3561) discovers routes reactively on demand via RREQ floods and RREP replies, using sequence numbers for freshness and RERR messages upon link failure. \textbf{OLSR} (RFC 3626) maintains routes proactively via periodic \texttt{HELLO} and Topology Control (TC) messages, using Multipoint Relays (MPRs) to reduce redundant forwarding of TC packets. \textbf{DSDV} is a proactive distance-vector protocol using monotonically increasing destination sequence numbers and periodic/triggered updates to avoid routing loops. Traffic runs over IEEE 802.11g Ad-Hoc at a fixed $6\text{ Mbps}$ rate with connectionless CBR UDP flows.

\section{System Design and Implementation}
The testbed runs on WSL Ubuntu using \texttt{ns-3} (\texttt{optimized} build) with modular scripts for simulation (\texttt{ns3/manet-project3.cc}), parallel batch execution (\texttt{scripts/run\_matrix.py}), statistical aggregation and plotting (\texttt{scripts/analyze\_and\_plot.py}, \texttt{scripts/make\_arch\_diagram.py}), reproduction/demo (\texttt{scripts/reproduce.sh}, \texttt{scripts/demo\_live.sh}), and report generation (\texttt{scripts/build\_report.py}). We resolved an AODV loopback ICMP Destination Unreachable loop on isolated nodes by routing self-addressed loopback packets directly to local delivery so all 75 runs finish cleanly.

\section{Experimental Setup and Methodology}
Each simulation runs for $200\text{ s}$ on a $500 \times 500\text{ m}$ arena ($A = 250\,000\text{ m}^2$), discarding the first $20\text{ s}$ ($10\%$) as warm-up and analyzing $180\text{ s}$ of steady-state operation. With radio range $r = 100\text{ m}$, average neighbor density $\rho = \frac{n \cdot \pi \cdot r^2}{A}$ corresponds to $\approx 3.14$ neighbors/node at $N=25$ (sparse), $\approx 6.28$ at $N=50$ (medium), and $\approx 12.57$ at $N=100$ (dense). The core matrix crosses 3 protocols $\times$ 5 points ($\{25, 50, 100\}$ nodes at $0\text{ m/s}$; $\{1, 10\}\text{ m/s}$ at $50$ nodes) $\times$ 5 seeds = 75 runs, with 10 CBR UDP flows (128 B, 2 pkt/s, ports $9000\dots 9009$; offered load $20\text{ pkt/s} = 20.48\text{ kbps}$, $\approx 3\,600$ TX packets/run). KPIs are PDR (\%), delay (ms; mean, p50, p95), jitter (ms), NRL (CTRL/RX on UDP ports 654/698/269), and average hop count, reported as 5-seed means with 95\% Student-$t$ confidence intervals.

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
OLSR excels in dense static networks ($N=100$, $100.0\%$ PDR, $2.51\text{ ms}$ mean delay), DSDV incurs high NRL overhead in dense and mobile topologies ($30.17$ at $N=100$; $32.00$ at $10\text{ m/s}$), and AODV maintains the highest PDR under high mobility ($10\text{ m/s}$, $60.5\%$) at the cost of higher p95 tail delay ($171.96\text{ ms}$). Limitations include a fixed $6\text{ Mbps}$ rate, a deterministic $100\text{ m}$ range model without fading, and 5 seeds per operating point.

\section{Individual Contributions and AI Declaration}
\begin{itemize}
    \item \textbf{David Radu-Mihai:} Implemented and debugged \texttt{ns3/manet-project3.cc} (including the AODV loopback ICMP fix), ran the 75-run simulation matrix, and built the statistical plotting and report pipeline.
    \item \textbf{Bădiceanu Vlad-Ştefan:} Managed the GitHub repository structure, verified single-command reproducibility scripts and documentation, and supported result validation.
    \item \textbf{Stanciu Rareş-Horia:} Verified KPI definitions (PDR, p50/p95 latency, jitter, NRL, hop count), analyzed density/mobility trade-offs, and contributed to report drafting.
\end{itemize}
\textbf{AI Assistance Declaration:} In accordance with course rules, we declare that AI assistance was used for scripting boilerplate, debugging support, and text/LaTeX formatting refinement; all team members have reviewed, understood, and can explain every line of code, configuration, and result submitted.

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
    author="Bădiceanu Vlad-Ştefan, David Radu-Mihai, Stanciu Rareş-Horia",
)

styles = getSampleStyleSheet()
st_title = ParagraphStyle("TitleCustom", parent=styles["Title"], fontName="DejaVuSans-Bold", fontSize=20, leading=25, spaceAfter=14, textColor=colors.HexColor("#111827"))
st_sub = ParagraphStyle("SubCustom", parent=styles["Normal"], fontName="DejaVuSans", fontSize=11.5, leading=15.5, alignment=TA_CENTER, textColor=colors.HexColor("#1F4E79"), spaceAfter=10)
st_h1 = ParagraphStyle("H1Custom", parent=styles["Heading1"], fontName="DejaVuSans-Bold", fontSize=14.5, leading=18.5, spaceBefore=16, spaceAfter=8, textColor=colors.HexColor("#1F4E79"))
st_h2 = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontName="DejaVuSans-Bold", fontSize=12.0, leading=15.5, spaceBefore=12, spaceAfter=6, textColor=colors.HexColor("#111827"))
st_body = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontName="DejaVuSans", fontSize=11, leading=15.8, alignment=TA_JUSTIFY, spaceAfter=9, textColor=colors.HexColor("#1F2937"))
st_bullet = ParagraphStyle("BulletCustom", parent=st_body, leftIndent=16, firstLineIndent=-8, spaceAfter=6)
st_cap = ParagraphStyle("CapCustom", parent=styles["Normal"], fontName="DejaVuSans", fontSize=9.3, leading=12.5, alignment=TA_CENTER, textColor=colors.HexColor("#4B5563"), spaceBefore=4, spaceAfter=14)
st_code = ParagraphStyle("CodeCustom", parent=styles["Code"], fontSize=8.2, leading=10.5, backColor=colors.HexColor("#F3F4F6"), borderPadding=6, spaceAfter=8)

def add_footer(canvas, doc_obj):
    canvas.saveState()
    page_num = canvas.getPageNumber()
    if page_num > 1:
        canvas.setFont("DejaVuSans", 8.5)
        canvas.setFillColor(colors.HexColor("#6B7280"))
        canvas.drawString(2.0*cm, 1.25*cm, "Data Communications (2026–2027) — Project 3: MANET Routing (AODV, OLSR, DSDV)")
        canvas.drawRightString(A4[0] - 2.0*cm, 1.25*cm, f"Page {page_num}")
    canvas.restoreState()

def add_fig(fname, caption, w_cm=16.2):
    fpath = PLT / fname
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
    ["Students:", "Bădiceanu Vlad-Ştefan, David Radu-Mihai, Stanciu Rareş-Horia"],
    ["Course:", "Data Communications (2026–2027)"],
    ["Submission Date:", "December 2026"],
    ["GitHub Repository:", "https://github.com/radu104davd/DataComm-Project"],
]
meta_tbl = Table(meta_data, colWidths=[4.2*cm, 12.2*cm])
meta_tbl.setStyle(TableStyle([
    ("FONTNAME", (0, 0), (0, -1), "DejaVuSans-Bold"),
    ("FONTNAME", (1, 0), (1, -1), "DejaVuSans"),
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
    "This report presents a reproducible evaluation of three Mobile Ad-Hoc Network (MANET) routing protocols—<b>AODV</b> (reactive), "
    "<b>OLSR</b> (proactive with Multipoint Relays), and <b>DSDV</b> (proactive destination-sequenced)—in <b>ns-3</b> (<i>optimized</i> profile). "
    "Across 75 independent runs (3 protocols × 5 density/mobility points × 5 RNG seeds) on a 500 m × 500 m arena using IEEE 802.11g at "
    "6 Mbps, a 100 m radio range, 10 CBR UDP flows (128 B payload, 2 pkt/s per flow; total offered load 20 pkt/s = 20.48 kbps), and a 20 s "
    "warm-up exclusion window, we evaluate packet delivery ratio (PDR), mean, median (p50), and 95th-percentile (p95) delay, jitter, hop "
    "count, and normalized routing load (NRL) with 95% Student-<i>t</i> confidence intervals. At high static density (N = 100, v = 0 m/s), "
    "OLSR achieves 100.0% PDR with 2.51 ms mean delay, whereas DSDV incurs high NRL overhead (30.17). Under high mobility (N = 50, "
    "v = 10 m/s), AODV achieves the highest PDR (60.5%) via on-demand discovery, at the cost of higher p95 tail delay (171.96 ms).",
    st_body
))

# --- SECTION 3: INTRODUCTION AND OBJECTIVES ---
story.append(Paragraph("3. Introduction and Objectives", st_h1))
story.append(Paragraph(
    "Mobile Ad-Hoc Networks (MANETs) are self-configuring, infrastructure-less wireless networks in which nodes communicate over a shared "
    "radio channel and simultaneously act as end hosts and multi-hop forwarders. Unlike cellular or wired enterprise networks, MANETs "
    "operate without fixed base stations, centralized controllers, or pre-provisioned backhaul links. Because every node can move and shares "
    "the same wireless spectrum, link availability changes over time: nodes can drift outside radio range, obstacles or contention can cause "
    "packet losses, and multi-hop paths can break mid-flow. Choosing a routing protocol is therefore a systems trade-off between keeping "
    "routes ready ahead of traffic versus spending airtime and latency discovering or updating routes when topologies shift.",
    st_body
))
story.append(Paragraph(
    "The scope of this project is a controlled, reproducible simulation evaluation of Project 3 in <b>ns-3</b> over a fixed 500 m × 500 m "
    "arena using IEEE 802.11g (6 Mbps, 100 m range) and 10 CBR UDP flows. We chose synthetic CBR UDP traffic rather than a public trace "
    "or TCP so that routing drops, route-acquisition delays, and control overhead are measured directly without TCP congestion-window "
    "throttling or external dataset quirks. Our study addresses three core questions: (1) how node density (N ∈ {25, 50, 100} at v = 0 m/s) "
    "shapes connectivity, PDR, delay percentiles (mean, p50, p95), and NRL; (2) how node mobility (v ∈ {0, 1, 10} m/s at N = 50) affects "
    "link lifetimes, hop counts, jitter, and delivery reliability; and (3) why reactive and proactive protocols reverse their relative "
    "advantages between dense static and high-mobility regimes.",
    st_body
))

# --- SECTION 4: TECHNICAL BACKGROUND ---
story.append(Paragraph("4. Technical Background", st_h1))
story.append(Paragraph(
    "<b>Ad-hoc On-Demand Distance Vector (AODV, RFC 3561)</b> is a reactive routing protocol: nodes do not maintain full-network topology "
    "tables continuously, but instead discover paths only when a flow has data to send and lacks an active route. The source broadcasts a "
    "Route Request (RREQ), and either the destination or an intermediate node with a sufficiently fresh route (tracked via destination "
    "sequence numbers) returns a unicast Route Reply (RREP). When a next-hop link breaks, upstream nodes send Route Error (RERR) messages "
    "to invalidate broken routes. This avoids background control traffic when links are idle, but any packet arriving before route setup "
    "completes must wait in a queue, increasing tail latency during route discovery or frequent link breaks.",
    st_body
))
story.append(Paragraph(
    "<b>Optimized Link State Routing (OLSR, RFC 3626)</b> is a proactive link-state protocol that keeps routes precomputed so data packets "
    "can be forwarded immediately upon arrival. Nodes periodically send <i>HELLO</i> messages to discover one-hop neighbors and two-hop "
    "reachability, and broadcast Topology Control (TC) messages to share link states. To prevent every node from rebroadcasting every TC "
    "packet, each node selects a subset of one-hop neighbors as <b>Multipoint Relays (MPRs)</b> covering all two-hop neighbors; only MPR "
    "selectors forward TC updates. This lowers control overhead compared to naive link-state flooding, though proactive tables can lag "
    "behind rapid movement if topology changes faster than periodic updates.",
    st_body
))
story.append(Paragraph(
    "<b>Destination-Sequenced Distance-Vector (DSDV)</b> is a proactive distance-vector protocol where each node maintains a routing table "
    "listing next hop, hop count, and destination sequence number for every reachable destination. Sequence numbers generated by the "
    "destination prevent routing loops and ensure newer routes replace older ones; nodes send both periodic full/incremental advertisements "
    "and triggered updates on topology changes. At the physical and MAC layers, <b>IEEE 802.11g</b> uses OFDM at a fixed 6 Mbps rate in "
    "ad-hoc mode with CSMA/CA channel contention, meaning extra control packets directly compete with data frames for airtime.",
    st_body
))

# --- SECTION 5: SYSTEM DESIGN AND IMPLEMENTATION ---
story.append(Paragraph("5. System Design and Implementation", st_h1))
story.append(Paragraph(
    "We built a modular simulation, telemetry, and statistical analysis pipeline in <b>DataComm-Project</b> running on WSL Ubuntu with "
    "<b>ns-3</b> compiled in <i>optimized</i> mode. All components share one simulated discrete-event clock—never mixing simulated time "
    "with wall-clock timers—and separate simulation execution, CSV telemetry, statistical aggregation, plotting, and report generation so "
    "every figure and table is produced programmatically from simulation logs.",
    st_body
))
story.extend(add_fig("fig0_architecture.png", "Figure 1: End-to-end ns-3 simulation, telemetry extraction, statistical aggregation, and reporting architecture.", w_cm=16.0))
story.append(Paragraph(
    "The pipeline consists of <b>ns3/manet-project3.cc</b> (which sets up the 500 m × 500 m area, IEEE 802.11g 6 Mbps PHY/MAC with "
    "100 m range, mobility model, AODV/OLSR/DSDV routing stack, IPv4 addressing, 10 CBR UDP flows on ports 9000–9009, post-warm-up "
    "per-packet TX/RX and hop logging, and IPv4 control packet counting on UDP ports 654 for AODV, 698 for OLSR, and 269 for DSDV), "
    "<b>scripts/run_matrix.py</b> (which runs the 75 simulations across 10 parallel workers using longest-processing-time ordering and "
    "checkpointing in ~3.8 minutes), <b>scripts/analyze_and_plot.py</b> and <b>scripts/make_arch_diagram.py</b> (which compute means, "
    "percentiles, and 95% Student-<i>t</i> confidence intervals and render the plots), and <b>scripts/reproduce.sh</b>, <b>scripts/demo_live.sh</b>, "
    "and <b>scripts/build_report.py</b> (which automate full reproduction, a fast live demo, and report building).",
    st_body
))
story.append(Paragraph(
    "<b>Why We Fixed the AODV Loopback ICMP Bug:</b> In sparse or partitioned topologies, packets queued in AODV can expire and trigger "
    "an ICMP Destination Unreachable response addressed to the node's own local IP address. Without explicit local loopback handling, "
    "re-injecting that packet into local forwarding caused a zero-time/stalled loop on the loopback interface that hung execution. "
    "Delivering self-addressed loopback packets directly to local reception eliminated the stall across all 75 runs without altering "
    "wireless routing behavior.",
    st_body
))

# --- SECTION 6: EXPERIMENTAL SETUP AND METHODOLOGY ---
story.append(Paragraph("6. Experimental Setup and Methodology", st_h1))
story.append(Paragraph(
    "Every protocol is evaluated under identical topologies, mobility seeds, traffic schedules, and run durations so differences stem from "
    "routing behavior rather than unequal test conditions. Each run simulates <b>200 s</b> on a fixed <b>500 m × 500 m</b> square arena "
    "(A = 250,000 m²), discarding the first <b>20 s</b> (10%) as warm-up so initial neighbor discovery and route setup settle before "
    "measuring 180 s of steady-state operation. With radio range r = 100 m (πr² ≈ 31,416 m²), average neighbor density (rho = n * pi * r^2 / A) "
    "equals <b>≈ 3.14 neighbors/node at N = 25</b> (sparse), <b>≈ 6.28 at N = 50</b> (medium), and <b>≈ 12.57 at N = 100</b> (dense).",
    st_body
))
story.append(Paragraph(
    "Static scenarios (v = 0 m/s) use ConstantPositionMobilityModel, while mobile scenarios (N = 50, v ∈ {1, 10} m/s) use "
    "RandomWaypointMobilityModel with a 2 s pause time, installed before routing so movement trajectories match across protocols per seed. "
    "Ten CBR UDP flows send 128-byte payloads at 2 packets/s per flow (ports 9000–9009), giving an offered load of <b>20 pkt/s "
    "(20.48 kbps payload)</b> and <b>~3,600 steady-state TX packets per run</b> (~18,000 TX samples per 5-seed point). The core matrix "
    "contains <b>75 runs</b> (3 protocols × 5 points × 5 seeds), and partitioned seeds at N = 25 are kept rather than dropped so sparse "
    "connectivity is honestly represented.",
    st_body
))
story.append(Paragraph(
    "<b>KPI Definitions and Confidence Intervals:</b> Post-warm-up <b>PDR (%)</b> = 100 × (RX / TX) measures delivery reliability; "
    "<b>end-to-end delay (ms)</b> = (t_rx − t_tx) × 1000 is summarized by sample mean, median (<b>p50</b>), and 95th percentile (<b>p95</b>) "
    "across delivered packets; <b>jitter (ms)</b> is the mean absolute change in delay between consecutive received packets per flow; "
    "<b>Normalized Routing Load (NRL)</b> = CTRL / RX measures routing control packets transmitted per delivered data packet; and "
    "<b>average hop count</b> is the mean wireless hop count per delivered packet from IPv4 TTL. Across n = 5 seeds, we report sample "
    "mean and two-sided 95% Student-<i>t</i> confidence intervals (df = 4, t_{0.975, 4} ≈ 2.776).",
    st_body
))

# --- SECTION 7: RESULTS AND DISCUSSION ---
story.append(Paragraph("7. Results and Discussion", st_h1))
story.append(Paragraph(
    "Table 1 presents the aggregated steady-state results (mean ± 95% CI across 5 seeds) across all 15 protocol–scenario combinations "
    "in the 75-run core matrix, including p50 and p95 latency percentiles alongside sanity numbers.",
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
    ("FONTNAME", (0, 0), (-1, 0), "DejaVuSans-Bold"),
    ("FONTNAME", (0, 1), (-1, -1), "DejaVuSans"),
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

story.append(Paragraph("7.1 Why Density Shapes Delivery and Overhead (Static, v = 0 m/s)", st_h2))
story.append(Paragraph(
    "At low density (N = 25, ≈ 3.14 neighbors/node), nodes are spread across 500 m × 500 m with a 100 m range, so random placements "
    "often leave flows without a connected multi-hop path. All three protocols average 22.0% PDR with wide 95% confidence intervals "
    "(±22.36%) because topology connectivity—not routing table mechanics—caps delivery when paths do not exist. When density rises to "
    "N = 50 (≈ 6.28 neighbors/node), multi-hop reachability improves and PDR jumps to 83.5% (AODV), 84.0% (OLSR), and 80.5% (DSDV).",
    st_body
))
story.append(Paragraph(
    "At high density (N = 100, ≈ 12.57 neighbors/node), <b>OLSR</b> reaches <b>100.0% PDR</b> with low mean delay (2.51 ms) and low "
    "NRL (4.45) because MPR selection prunes redundant TC retransmissions while keeping routes precomputed. Conversely, <b>DSDV</b> "
    "jumps to NRL = 30.17 at N = 100 because periodic and triggered updates propagate across larger neighbor sets, increasing control "
    "packets per delivered packet even when routes are available.",
    st_body
))
story.extend(add_fig("fig1_pdr_density_mobility.png", "Figure 2: Packet Delivery Ratio (PDR) across all density and mobility scenarios (5-seed mean and 95% CI).", w_cm=15.8))
story.extend(add_fig("fig2_delay_mean.png", "Figure 3: Mean end-to-end packet delay across density and mobility scenarios (5-seed mean).", w_cm=15.8))

story.append(Paragraph("7.2 Why Mobility Reverses Protocol Strengths and Increases Tail Delay (N = 50)", st_h2))
story.append(Paragraph(
    "At pedestrian speed (v = 1 m/s), topology shifts gradually and all three protocols stay close to their static N = 50 performance "
    "(86.2% PDR for AODV, 78.7% for OLSR, 70.6% for DSDV). At vehicular speed (v = 10 m/s), links break rapidly before periodic "
    "proactive updates converge across multi-hop paths, causing proactive PDR to drop to 25.7% (OLSR) and 24.4% (DSDV). <b>AODV</b> "
    "achieves the highest PDR (<b>60.5%</b>) at 10 m/s because reactive RREQ/RREP discovery finds fresh paths on demand for active flows.",
    st_body
))
story.append(Paragraph(
    "However, AODV's on-demand discovery explains its higher delay tail at 10 m/s: packets buffered while a new route is discovered wait "
    "longer, pushing mean delay to 77.47 ms and p95 delay to 171.96 ms, and shifting the upper tail of the vehicular ECDF in Figure 7 "
    "to the right. Meanwhile, average hop count drops at 10 m/s (~1.6–2.9 hops vs. ~5.3–5.8 hops static) because long multi-hop routes "
    "break before completion, so delivered packets mostly travel over shorter surviving paths. All 75 core runs completed cleanly.",
    st_body
))
story.extend(add_fig("fig3_delay_p95.png", "Figure 4: 95th percentile (p95) end-to-end packet delay across scenarios (5-seed mean).", w_cm=15.8))
story.extend(add_fig("fig4_nrl_overhead.png", "Figure 5: Normalized Routing Load (NRL) across density and mobility scenarios (5-seed mean).", w_cm=15.8))
story.extend(add_fig("fig5_hops_jitter.png", "Figure 6: Average hop count and mean packet jitter across scenarios (5-seed mean).", w_cm=15.8))
story.extend(add_fig("fig6_delay_cdf.png", "Figure 7: Empirical CDF of packet delay for N = 50 (static 0 m/s vs. vehicular 10 m/s).", w_cm=15.8))

# --- SECTION 8: CONCLUSIONS AND LIMITATIONS ---
story.append(PageBreak())
story.append(Paragraph("8. Conclusions and Limitations", st_h1))
story.append(Paragraph(
    "All objectives and all 75 core runs were completed. In dense static networks (N = 100), OLSR provides the best balance of 100.0% "
    "PDR, low delay (2.51 ms), and low NRL (4.45) via MPR flooding control; DSDV incurs high NRL in dense and mobile runs (30.17 at "
    "N = 100; 32.00 at 10 m/s); and AODV delivers the highest PDR under high mobility (60.5% at 10 m/s) at the cost of higher p95 tail "
    "delay (171.96 ms). Key limitations are the fixed 6 Mbps rate, deterministic 100 m range without fading, and 5 seeds per point; "
    "future work includes fading models, bursty traffic, and parameter tuning.",
    st_body
))

# --- SECTION 9: INDIVIDUAL CONTRIBUTIONS & AI DECLARATION ---
story.append(Paragraph("9. Individual Contributions and AI Declaration", st_h1))
story.append(Paragraph("• <b>David Radu-Mihai:</b> Implemented and debugged ns3/manet-project3.cc (including the AODV loopback ICMP fix), ran the 75-run matrix, and built the statistical plotting and report pipeline.", st_bullet))
story.append(Paragraph("• <b>Bădiceanu Vlad-Ştefan:</b> Managed the GitHub repository structure, verified single-command reproducibility scripts and documentation, and supported result validation.", st_bullet))
story.append(Paragraph("• <b>Stanciu Rareş-Horia:</b> Verified KPI definitions (PDR, p50/p95 latency, jitter, NRL, hop count), analyzed density/mobility trade-offs, and contributed to report drafting.", st_bullet))
story.append(Paragraph(
    "<b>AI Assistance Declaration:</b> In accordance with course rules, we declare that AI assistance was used for scripting boilerplate, "
    "debugging support, and text/LaTeX formatting refinement. Every team member has reviewed, understood, and can explain every line of code, "
    "configuration parameter, and experimental result submitted in this repository and report.",
    st_body
))

# --- SECTION 10: REFERENCES AND APPENDICES ---
story.append(PageBreak())
story.append(Paragraph("10. References and Appendices", st_h1))
story.append(Paragraph("10.1 References", st_h2))
story.append(Paragraph("[1] C. E. Perkins, E. M. Belding-Royer, and S. R. Das, \"Ad hoc On-Demand Distance Vector (AODV) Routing,\" IETF RFC 3561, 2003.", st_bullet))
story.append(Paragraph("[2] T. Clausen and P. Jacquet, \"Optimized Link State Routing Protocol (OLSR),\" IETF RFC 3626, 2003.", st_bullet))
story.append(Paragraph("[3] C. E. Perkins and P. Bhagwat, \"Highly Dynamic Destination-Sequenced Distance-Vector Routing (DSDV) for Mobile Computers,\" ACM SIGCOMM, 1994.", st_bullet))
story.append(Paragraph("[4] ns-3 Network Simulator Project, \"ns-3 Model Library & Reference Manual,\" https://www.nsnam.org/documentation/.", st_bullet))
story.append(Paragraph("[5] IEEE Computer Society, \"IEEE Std 802.11g-2003: Wireless LAN MAC and PHY Specifications,\" 2003.", st_bullet))

story.append(Paragraph("10.2 Appendix A: Key Configurations and Reproduction Commands", st_h2))
story.append(Preformatted(
    "cd ~/workspace/DataComm-Project\n"
    "./scripts/reproduce.sh          # Builds ns-3 scenario, runs 75 simulations, plots & report\n"
    "./scripts/demo_live.sh          # Fast (<30 s) live demo across AODV, OLSR, and DSDV\n"
    "python3 scripts/build_report.py # Regenerates report/report.tex and report/report.pdf",
    st_code
))

doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
print("Generated Q&A-ready English report PDF:", pdf_path)
