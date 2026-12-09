#!/usr/bin/env python3
import argparse
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

PROTOCOLS = ["AODV", "OLSR", "DSDV"]
SEEDS = [1, 2, 3, 4, 5]

# Matricea obligatorie (5 puncte x 3 protocoale x 5 seed-uri = 75 rulari)
CORE_POINTS = [
    (25, 0),   # Sparse static
    (50, 0),   # Baseline static
    (100, 0),  # Dense static
    (50, 1),   # Mobilitate pietonala
    (50, 10),  # Mobilitate vehiculara
]

# Extensia C (trafic bursty): 2 puncte x 3 protocoale x 5 seed-uri = 30 rulari
EXT_BURSTY_POINTS = [
    (50, 0),
    (50, 10),
]


def is_run_complete(out_dir: Path, proto: str, n_nodes: int, speed: int, seed: int, bursty: bool) -> bool:
    tag = "_bursty" if bursty else ""
    prefix = f"{proto}_n{n_nodes}_v{speed}_s{seed}{tag}"
    summary = out_dir / f"{prefix}_summary.csv"
    packets = out_dir / f"{prefix}_packets.csv"
    if not summary.exists() or not packets.exists():
        return False
    try:
        lines = summary.read_text().strip().splitlines()
        return len(lines) >= 2 and packets.stat().st_size > 0
    except OSError:
        return False


def run_one(task):
    ns3_dir, out_dir, proto, n_nodes, speed, seed, bursty = task
    if is_run_complete(Path(out_dir), proto, n_nodes, speed, seed, bursty):
        return (proto, n_nodes, speed, seed, bursty, 0, "SKIPPED (deja existent)", 0.0)

    bursty_flag = "true" if bursty else "false"
    sim_args = (
        f"manet-project3 --protocol={proto} --nNodes={n_nodes} --speed={speed} "
        f"--seed={seed} --bursty={bursty_flag} --outDir={out_dir}"
    )
    cmd = ["./ns3", "run", "--no-build", sim_args]

    t0 = time.time()
    proc = subprocess.run(cmd, cwd=ns3_dir, capture_output=True, text=True)
    dt = time.time() - t0

    if proc.returncode == 0:
        out_lines = [ln.strip() for ln in proc.stdout.strip().splitlines() if ln.strip()]
        msg = out_lines[-1] if out_lines else "OK"
    else:
        msg = (proc.stderr.strip() or proc.stdout.strip())[-300:]
    return (proto, n_nodes, speed, seed, bursty, proc.returncode, msg, dt)


def main():
    parser = argparse.ArgumentParser(description="Rulare paralela matrice Project 3 (ns-3)")
    parser.add_argument("--mode", choices=["core", "ext", "all"], default="core")
    parser.add_argument("--ns3-dir", default=str(Path.home() / "workspace/ns-3"))
    parser.add_argument("--out-dir", default=str(Path.home() / "workspace/DataComm-Project/results"))
    parser.add_argument("--workers", type=int, default=min(10, max(1, (os.cpu_count() or 4) - 2)))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = []
    if args.mode in ("core", "all"):
        for proto in PROTOCOLS:
            for n_nodes, speed in CORE_POINTS:
                for seed in SEEDS:
                    tasks.append((args.ns3_dir, str(out_dir), proto, n_nodes, speed, seed, False))

    if args.mode in ("ext", "all"):
        for proto in PROTOCOLS:
            for n_nodes, speed in EXT_BURSTY_POINTS:
                for seed in SEEDS:
                    tasks.append((args.ns3_dir, str(out_dir), proto, n_nodes, speed, seed, True))

    tasks.sort(key=lambda t: (t[3], 1 if t[2] == "AODV" else 0, t[4]), reverse=True)

    total = len(tasks)
    print(f"=== Lansare {total} rulari (mode={args.mode}) cu {args.workers} procese paralele ===", flush=True)
    t_start = time.time()
    done = 0
    failed = 0

    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(run_one, t) for t in tasks]
        for fut in as_completed(futures):
            proto, n_nodes, speed, seed, bursty, rc, msg, dt = fut.result()
            done += 1
            tag = " [BURSTY]" if bursty else ""
            if rc == 0:
                print(f"[{done:02d}/{total}] {msg}{tag}", flush=True)
            else:
                failed += 1
                print(f"[{done:02d}/{total}] EROARE {proto} n={n_nodes} v={speed} s={seed}{tag}: {msg}", flush=True)

    elapsed_min = (time.time() - t_start) / 60.0
    print(f"\n=== GATA: {done - failed}/{total} reusite, {failed} erori in {elapsed_min:.2f} minute ===", flush=True)
    if failed > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
