"""Overall speed of every committed benchmark: per config and reasoning mode, the mean over the six tasks (prose, code,
JSON, edit, game, agent) of each task's median write tok/s and total tok/s (bench.averages). Prints a Markdown table.

  python scripts/averages.py                          # every docs/benchmarks/*/matrix.json
  python scripts/averages.py docs/benchmarks/2026-12-15-strata-basalt
"""

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common  # noqa: E402


def rows(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for key, e in data.get("results", {}).items():
        for rmode in ("off", "on"):
            r = e.get(f"reasoning_{rmode}")
            av = bench.averages(r) if r else {"tasks": 0}
            if av["tasks"] == len(bench.ALL):
                yield key, rmode, av


def main():
    dirs = sys.argv[1:] or sorted(glob.glob(os.path.join(common.REPO, "docs", "benchmarks", "*")))
    print("| Benchmark | Config | Reasoning | average write tok/s | average total tok/s |\n|---|---|---|---:|---:|")
    for d in dirs:
        path = os.path.join(d, "matrix.json")
        if os.path.exists(path):
            for key, rmode, av in rows(path):
                print(f"| {os.path.basename(os.path.normpath(d))} | {key} | {rmode} | {bench.fmt(av['write'], '.0f')} | {bench.fmt(av['total'], '.0f')} |")


if __name__ == "__main__":
    main()
