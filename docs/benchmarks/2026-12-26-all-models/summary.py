"""The table of this folder's runs (matrix.json): python docs/benchmarks/2026-12-26-all-models/summary.py [part of a name]"""
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import bench  # noqa: E402
import setups  # noqa: E402

with open(os.path.join(HERE, "matrix.json"), encoding="utf-8") as f:
    results = json.load(f)["results"]
print("| Run | Engine | Card / RAM GiB | CPU %, others % | Six tasks, write / total tok/s | Four programs, write tok/s | Seconds a code answer (longest) | Whole | Read tok/s (prompt tokens) |")
print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
for key, e in results.items():
    name = key.split("@")[1]
    if not any(part in name for part in sys.argv[1:] or [""]) or e.get("error"):
        continue
    s = e["sessions"][-1]
    card, ram, _ = setups.taken(s)
    peak = s.get("peak") or {}
    for mode in ("reasoning_off", "reasoning_on"):
        if not (m := e.get(mode)):
            continue
        tasks = [m[t]["median"] for t in bench.ALL if t in m]
        code = setups.code_answers(m)
        programs = [r for t in setups.PROGRAMS if t in m for r in m[t]["runs"]]
        print(f"| {name} {mode[10:]} | {s['runtime']} | {card:.1f} / {ram:.1f} | {peak.get('cpu_pct')}, {peak.get('others_cpu_pct')} | "
              f"{statistics.mean(t['decode_tps'] for t in tasks):.0f} / {statistics.mean(t['e2e_tps'] for t in tasks):.0f} ({len(tasks)}) | {code['write'] if code else '-'} | "
              + (f"{code['s']} ({code['longest_s']})" if code else "-") + f" | {sum(bool(r['parses']) for r in programs)} of {len(programs)} | "
              + ", ".join(f"{r['tps']:,} ({r['tokens']:,})" for r in setups.reads(e)) + " |")
