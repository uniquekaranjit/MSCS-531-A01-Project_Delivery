#!/usr/bin/env bash
# Deliverable 3 — Experiment Matrix Runner
# Usage:
#   export GEM5_BIN=./build/ARM/gem5.opt
#   export CONF=/absolute/path/to/your/d2_iot_minor.py   # REQUIRED
#   ./deliverable3/scripts/exp_matrix.sh "$GEM5_BIN" tests/test-progs/hello/bin/arm/linux/hello
set -euo pipefail
GEM5_BIN="${1:-./build/ARM/gem5.opt}"
BINARY="${2:-tests/test-progs/hello/bin/arm/linux/hello}"
: "${CONF:?Set CONF to the path of your gem5 config (e.g., export CONF=/path/to/d2_iot_minor.py)}"
OUTROOT="${OUTROOT:-m5out_runs}"
mkdir -p "$OUTROOT"
declare -a L2SIZES=("0B" "128kB")
declare -a DVFS=("off" "on")
declare -a INITPL=("0" "1")
declare -a ENDPL=("1" "2")
run_case () {
  local l2="$1"; local dv="$2"; local ipl="$3"; local epl="$4"
  local tag="l2_${l2}_dvfs_${dv}_ipl${ipl}_epl${epl}"
  local outdir="${OUTROOT}/${tag}"
  mkdir -p "$outdir"
  if [[ "$dv" == "on" ]]; then
    "$GEM5_BIN" "$CONF" "$BINARY" --l2-size "$l2" --dvfs       --frequencies 800MHz 400MHz 200MHz --voltages 0.90V 0.80V 0.70V       --init-pl "$ipl" --phase-a-ticks 3000000 --phase-b-ticks 1500000 --end-pl "$epl"       > "${outdir}/console.log" 2>&1 || true
  else
    "$GEM5_BIN" "$CONF" "$BINARY" --l2-size "$l2"       --frequencies 400MHz --voltages 0.80V --init-pl 0       > "${outdir}/console.log" 2>&1 || true
  fi
  [[ -f m5out/stats.txt ]] && cp m5out/stats.txt "${outdir}/stats.txt" || true
  [[ -f m5out/config.ini ]] && cp m5out/config.ini "${outdir}/config.ini" || true
}
for l2 in "${L2SIZES[@]}"; do
  for dv in "${DVFS[@]}"; do
    for ipl in "${INITPL[@]}"; do
      for epl in "${ENDPL[@]}"; do
        run_case "$l2" "$dv" "$ipl" "$epl"
      done
    done
  done
done
echo "Done. Outputs in ${OUTROOT}/"
