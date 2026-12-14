"""Per-variant summary of an A/B sweep (@<set>-<variant>-<n>): per start, then pooled over starts.

python ab_summary.py <matrix.json> <set> [workloads]   e.g. ... vr code,game,agent
"""
import json
import re
import statistics as st
import sys
from collections import defaultdict

path, set_ = sys.argv[1], sys.argv[2]
WL = (sys.argv[3] if len(sys.argv) > 3 else "code,game,agent").split(",")
PF = ["prefill_32k", "prefill_128k"]
d = json.load(open(path))["results"]
by, order = defaultdict(list), []
for key, x in d.items():
    m = re.search(rf"@{set_}-(.+)-(\d+)$", key)
    if m:
        if m.group(1) not in order:
            order.append(m.group(1))
        by[m.group(1)].append((int(m.group(2)), x))


def runs(x, wl, field):
    ro = (x.get("reasoning_off") or {}).get(wl) or {}
    return [r[field] for r in ro.get("runs", []) if r.get(field) is not None]


def pf_runs(x, n):
    v = (x.get("prefill") or {}).get(n) or {}
    return [r["prefill_tps"] for r in v.get("runs", []) if r.get("prefill_tps")]


cols = WL + ["aread"] + PF
print("per start:")
print(f"{'variant':12} n " + " ".join(f"{c[-5:]:>7}" for c in cols) + "   free vram_load slots copies pin ssd err vb")
for k in order:
    for n, x in sorted(by[k], key=lambda t: t[0]):
        s = x["sessions"][-1]
        e, p = s.get("engine") or {}, s.get("placed") or {}
        vals = [runs(x, w, "decode_tps") for w in WL] + [runs(x, "agent", "read_tps")] + [pf_runs(x, q) for q in PF]
        cells = " ".join(f"{st.median(v):7.0f}" if v else "      -" for v in vals)
        errs = sum(len(((x.get("reasoning_off") or {}).get(w) or {}).get("errors", [])) for w in WL)
        vb = (s.get("vram_ballast") or {}).get("vram_used_mib", "")
        print(f"{k:12} {n} {cells}  {s.get('ram_free_mib', 0) / 1024:5.2f} {x.get('vram_used_after_load_mib')} "
              f"{e.get('cache_slots')} {e.get('lend_ram_copies')} {str(e.get('pinned'))[:1]} {p.get('ssd_gib')} "
              f"{errs}{' ' + x['error'][:30] if x.get('error') else ''} {vb}")

print("\npooled median of all runs, change vs the first variant:")
pooled = {}
for k in order:
    xs = [x for _, x in by[k]]
    pooled[k] = [st.median(v) if v else None for v in
                 ([[t for x in xs for t in runs(x, w, "decode_tps")] for w in WL]
                  + [[t for x in xs for t in runs(x, "agent", "read_tps")]]
                  + [[t for x in xs for t in pf_runs(x, q)] for q in PF])]
ref = pooled[order[0]]
print(f"{'variant':12} " + " ".join(f"{c[-5:]:>13}" for c in cols))
for k in order:
    cells = []
    for v, r in zip(pooled[k], ref):
        if v is None:
            cells.append(f"{'-':>13}")
        elif k == order[0] or not r:
            cells.append(f"{v:7.0f}      ")
        else:
            cells.append(f"{v:7.0f} {round(100 * (v / r - 1)):+4d}%")
    print(f"{k:12} " + " ".join(cells))
