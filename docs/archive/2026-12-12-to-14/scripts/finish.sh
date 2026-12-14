#!/bin/sh
# Run after every sweep into 2026-12-13-tuning has finished (nothing else writes matrix.json then).
set -e
cd "<repo>"
D=docs/benchmarks/2026-12-13-tuning
S="<scratch>"
tasklist | grep -qi "basalt.exe" && { echo "basalt running: a sweep is still going"; exit 1; }
cp "$D/matrix.json" "$S/matrix-before-backfill.json"
python "$S/backfill.py" "$D/matrix.json" "$D/matrix.json"
# the counter header names the PC: keep only the counter paths
python "$S/strip_host.py" "$D/perf-counters.csv"
head -c 300 "$D/perf-counters.csv"; echo
python scripts/report.py "$D/matrix.json"
