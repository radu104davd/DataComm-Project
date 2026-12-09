#!/usr/bin/env bash
set -euo pipefail
PROJ="$HOME/workspace/DataComm-Project"
NS3="$HOME/workspace/ns-3"

echo "[1/4] Syncing and building manet-project3 in ns-3..."
cp "$PROJ/ns3/manet-project3.cc" "$NS3/scratch/manet-project3.cc"
(cd "$NS3" && ./ns3 build -j 6 manet-project3)

echo "[2/4] Running 75-run core matrix (10 parallel workers)..."
python3 "$PROJ/scripts/run_matrix.py" --mode core --workers 10

echo "[3/4] Running statistical analysis and generating English plots..."
python3 "$PROJ/scripts/analyze_and_plot.py"
python3 "$PROJ/scripts/make_arch_diagram.py"

echo "[4/4] Building LaTeX report and PDF..."
python3 "$PROJ/scripts/build_report.py"
echo "Done! Results in $PROJ/results, plots in $PROJ/plots, report in $PROJ/report."
