#!/usr/bin/env python3
import re, sys, os, csv, glob
def grep_first(path, patterns):
    if not os.path.isfile(path): return None
    with open(path, "r", errors="ignore") as f:
        text = f.read()
    for p in patterns:
        m = re.search(p, text, re.MULTILINE)
        if m:
            try:
                return float(m.group(1))
            except Exception:
                return m.group(1)
    return None
def parse_one(run_dir):
    stats = os.path.join(run_dir, "stats.txt")
    cfg   = os.path.join(run_dir, "config.ini")
    ipc = grep_first(stats, [r"system\.cpu\.ipc\s+(\d+\.\d+)", r"\bipc\s+(\d+\.\d+)"])
    cpi = grep_first(stats, [r"system\.cpu\.cpi\s+(\d+\.\d+)", r"\bcpi\s+(\d+\.\d+)"])
    ticks = grep_first(stats, [r"sim_ticks\s+(\d+)", r"sim_ticks::total\s+(\d+)"])
    seconds = grep_first(stats, [r"sim_seconds\s+(\d+\.\d+)", r"sim_seconds::total\s+(\d+\.\d+)"])
    init_pl = grep_first(cfg, [r"init_perf_level=(\d+)"])
    clocks = grep_first(cfg, [r"^clock=(.+)$"])
    return {
        "run_dir": os.path.basename(run_dir),
        "ipc": ipc, "cpi": cpi, "sim_ticks": ticks, "sim_seconds": seconds,
        "init_perf_level": init_pl, "clocks": clocks
    }
def main(root):
    runs = sorted([d for d in glob.glob(os.path.join(root, "*")) if os.path.isdir(d)])
    out = os.path.join(root, "aggregate.csv")
    if not runs:
        with open(out, "w") as f:
            f.write("run_dir,ipc,cpi,sim_ticks,sim_seconds,init_perf_level,clocks\n")
        print(out); return
    rows = [parse_one(d) for d in runs]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(out)
if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "m5out_runs"
    main(root)
