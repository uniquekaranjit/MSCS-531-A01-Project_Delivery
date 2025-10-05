#!/usr/bin/env python3
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
def main(csv_path, out_dir="plots"):
    os.makedirs(out_dir, exist_ok=True)
    df = pd.read_csv(csv_path)
    def infer_state(val):
        if isinstance(val, str) and "800" in val: return "800MHz"
        if isinstance(val, str) and "400" in val: return "400MHz"
        if isinstance(val, str) and "200" in val: return "200MHz"
        return "fixed"
    df["state"] = df.get("clocks", "").apply(infer_state)
    fig = plt.figure()
    df.groupby("state")["ipc"].mean().plot(kind="bar")
    plt.title("Mean IPC by DVFS State"); plt.ylabel("IPC"); plt.xlabel("DVFS State"); plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "ipc_by_state.png"), dpi=200); plt.close(fig)
    if "cpi" in df.columns:
        fig = plt.figure()
        df.groupby("state")["cpi"].mean().plot(kind="bar")
        plt.title("Mean CPI by DVFS State"); plt.ylabel("CPI"); plt.xlabel("DVFS State"); plt.tight_layout()
        plt.savefig(os.path.join(out_dir, "cpi_by_state.png"), dpi=200); plt.close(fig)
    print(f"Plots written to: {out_dir}")
if __name__ == "__main__":
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "m5out_runs/aggregate.csv"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "plots"
    main(csv_path, out_dir)
