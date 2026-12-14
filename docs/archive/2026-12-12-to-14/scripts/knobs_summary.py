"""Per-knob summary of the knob sweep: medians over both rotations.

python knobs_summary.py docs/benchmarks/2026-12-13-knobs/matrix.json
"""
import json
import re
import statistics as st
import sys
from collections import defaultdict

WL = ["prose", "code", "struct", "edit", "game", "agent"]
d = json.load(open(sys.argv[1]))["results"]
by = defaultdict(list)
for key, x in d.items():
    m = re.search(r"@kn-(.+)-(\d+)$", key)
    if not m:
        continue
    by[m.group(1)].append((int(m.group(2)), x))

order = ["base", "pool8", "pool11", "pool19", "pool23", "pcores", "spec6", "spec12", "sfx0", "sfx2", "swap192", "res400"]


def runs(x, wl, field):
    s = x["sessions"][-1]
    ro = (x.get("reasoning_off") or {}).get(wl) or {}
    return [r[field] for r in ro.get("runs", []) if r.get(field) is not None]


def agent_read(x):
    ro = (x.get("reasoning_off") or {}).get("agent") or {}
    return [r["read_tps"] for r in ro.get("runs", []) if r.get("read_tps")]


print("per start (median of 3 runs):")
hdr = "knob     rot " + " ".join(f"{w:>7}" for w in WL) + "  aread   acc   free  pin  slots retry"
print(hdr)
for k in order:
    for rot, x in sorted(by.get(k, []), key=lambda t: t[0]):
        s = x["sessions"][-1]
        meds = []
        for w in WL:
            v = runs(x, w, "decode_tps")
            meds.append(f"{st.median(v):7.1f}" if v else "      -")
        ar = agent_read(x)
        acc = runs(x, "code", "draft_accept")
        eng = s.get("engine", {})
        pl = s.get("placed", {})
        print(f"{k:8} {rot:>3} " + " ".join(meds)
              + f" {st.median(ar) if ar else 0:6.0f} {st.median(acc) if acc else 0:5.2f}"
              + f" {s.get('ram_free_mib', 0)/1024:5.1f} {str(eng.get('pinned'))[:1]:>4} {eng.get('cache_slots', '-'):>6}"
              + f" {pl.get('engine_retries', 0):>5}")

print()
print("pooled median of all runs (both rotations), and change vs base:")
pooled = {}
for k in order:
    if k not in by:
        continue
    row = {}
    for w in WL:
        v = [t for _, x in by[k] for t in runs(x, w, "decode_tps")]
        row[w] = st.median(v) if v else None
    v = [t for _, x in by[k] for t in agent_read(x)]
    row["aread"] = st.median(v) if v else None
    row["n"] = len(by[k])
    pooled[k] = row
base = pooled.get("base")
print("knob     n " + " ".join(f"{w:>13}" for w in WL + ["aread"]))
for k, row in pooled.items():
    cells = []
    for w in WL + ["aread"]:
        v = row[w]
        if v is None:
            cells.append(f"{'-':>13}")
            continue
        if base and base[w] and k != "base":
            cells.append(f"{v:7.0f} {100*(v/base[w]-1):+4.0f}%")
        else:
            cells.append(f"{v:7.0f}      ")
    print(f"{k:8} {row['n']} " + " ".join(cells))
