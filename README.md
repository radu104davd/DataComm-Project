# MANET Routing Evaluation in ns-3 (AODV vs. OLSR vs. DSDV)

**Course:** Data Communications (2026–2027)  
**Team:** Bădiceanu Vlad, Stanciu Rareș, David Radu  

## Overview
Reproducible `ns-3` (`optimized` build) simulation study comparing **AODV**, **OLSR**, and **DSDV** across 75 independent runs (3 protocols $\times$ 5 density/mobility scenarios $\times$ 5 RNG seeds) on a $500 \times 500\text{ m}$ area using IEEE 802.11g (`ErpOfdmRate6Mbps`, $100\text{ m}$ range), 10 CBR UDP flows (128 B payload, 2 pkt/s, ports `9000..9009`), and a $20\text{ s}$ warm-up exclusion window.

## Key Scripts & Artifacts
- `ns3/manet-project3.cc` — Simulation scenario, telemetry, and post-warm-up metrics.
- `scripts/run_matrix.py` — Parallel experiment runner (`--workers 10`).
- `scripts/analyze_and_plot.py` — Statistical aggregation (Mean & 95% Student-$t$ CI) and plot generator (`plots/fig1`–`fig6`).
- `scripts/make_arch_diagram.py` — Generates `plots/fig0_architecture.png`.
- `scripts/reproduce.sh` — Full end-to-end reproduction pipeline.
- `scripts/demo_live.sh` — Fast parallel live demo across all three protocols.
- `scripts/build_report.py` — Builds `report/report.tex` and `report/report.pdf`.
