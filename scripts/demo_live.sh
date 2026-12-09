#!/usr/bin/env bash
set -euo pipefail
NS3="$HOME/workspace/ns-3"
OUT="$HOME/workspace/DataComm-Project/results/demo_live"
mkdir -p "$OUT"
rm -f "$OUT"/*

echo "=== DEMO LIVE (<30s): AODV vs OLSR vs DSDV (N=50, v=10 m/s, seed=1) ==="
START=$(date +%s)
for p in AODV OLSR DSDV; do
  (cd "$NS3" && ./ns3 run --no-build "manet-project3 --protocol=$p --nNodes=50 --speed=10 --seed=1 --outDir=$OUT") &
done
wait
END=$(date +%s)
echo "=== Demo finalizat in $((END - START)) secunde ==="
