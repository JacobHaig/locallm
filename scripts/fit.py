"""Which measured setup fits a machine without reading weights from the SSD, best first (`make fit`).

Every benchmark session that ran the six tasks and checked the SSD (matrix.py's `disk_in_tests`, from 2026-12-21) is a
measured point: the engine, version and pack, the free VRAM and available RAM it started with, what it read from files
per generated token, and its average write / total tok/s. A machine fits a setup when some point of it passed the check
with no more free VRAM and available RAM than the machine has, on a GPU the engine supports. Speeds are that point's.

  make fit                                     # this PC as it is now
  make fit ARGS="--vram 8.5 --ram 7 --sm 86"   # another machine: free VRAM and available RAM in GiB, GPU generation
  make fit ARGS="--allow-table"                # also count Basalt's n-gram table read from the SSD (no weights there)
  make fit ARGS="--all"                        # every measured point, passing or not

Imitated machines (memory held by matrix.py --hold-*) keep this PC's RTX 5080 chip: their speeds are this chip's.
"""

import argparse
import glob
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common as c  # noqa: E402
import matrix  # noqa: E402

MEASURED_ON_MIB = 16303  # total VRAM of the RTX 5080 the sessions before vram_total_mib was recorded ran on
ALLOWED = {"none"}


def points():
    """One per benchmark result and reasoning mode with all six tasks and an SSD verdict."""
    for path in sorted(glob.glob(os.path.join(c.REPO, "docs", "benchmarks", "*", "matrix.json"))):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for key, e in data.get("results", {}).items():
            sessions = [s for s in e.get("sessions", []) if "read_kib_per_token" in s.get("disk_in_tests", {})]
            if not sessions:
                continue
            s = sessions[-1]
            cfg, held = e.get("config", {}), s.get("held", {})
            vram = held.get("vram_free_mib") or s.get("vram_total_mib", MEASURED_ON_MIB) - s["vram_used_before_mib"]
            stack = cfg.get("stack", "basalt")
            runtime = s.get("runtime") or c.default_pin(stack)
            for rmode in ("off", "on"):
                av = bench.averages(e.get(f"reasoning_{rmode}") or {})
                if av["tasks"] != len(bench.ALL):
                    continue
                reads = {w: (r.get("median") or {}).get("prefill_tps") for w, r in (e.get("prefill") or {}).items()}
                yield {"key": key, "bench": os.path.basename(os.path.dirname(path)), "stack": stack, "runtime": runtime,
                       "model": cfg.get("model"), "mode": cfg.get("mode", "fast"), "reasoning": rmode,
                       "args": s.get("engine_args", "").replace(
                           matrix.CONFIGS.get(key.split("@")[0], {}).get("engine_args", ""), "").strip(),
                       "vram_gib": round(vram / 1024, 1), "ram_gib": round(s["ram_free_mib"] / 1024, 1),
                       "imitated": bool(held), "ssd": matrix.session_ssd(s, cfg)["ssd"],
                       "kib": s["disk_in_tests"]["read_kib_per_token"], "write": av["write"], "total": av["total"],
                       "read_32k": reads.get("prefill_32k"), "read_128k": reads.get("prefill_128k")}


def median_point(group):
    """One row for a setup's fitting points (its starts): the median of each speed, the most memory any of them had."""
    out = dict(group[0], starts=len(group))
    for k in ("write", "total", "read_32k", "read_128k"):
        vals = [p[k] for p in group if p[k] is not None]
        out[k] = statistics.median(vals) if vals else None
    out["vram_gib"], out["ram_gib"] = max(p["vram_gib"] for p in group), max(p["ram_gib"] for p in group)
    return out


def min_sm(stack):
    return c.PINS["engines"].get(stack, {}).get("min_sm", 0)


def quality(model):
    q = c.PINS["models"].get(model, {}).get("quality", {})
    return (q.get("aa", 0), -q.get("kld", 1))


def machine(a):
    """Free VRAM, available RAM and GPU generation: the ones given, the rest read from this PC."""
    g = [] if a.sm else c.nvidia_smi("compute_cap")
    sm = a.sm or (int(float(g[0]) * 10) if g else 0)
    return (a.vram if a.vram is not None else round(c.gpu_free_mib() / 1024, 1),
            a.ram if a.ram is not None else c.ram_available_gib(), sm)


def fits(p, vram, ram, sm, allowed):
    why = []
    if p["ssd"] not in allowed:
        why.append(f"SSD: {p['ssd']} ({p['kib']:.0f} KiB a token)")
    if sm < min_sm(p["stack"]):
        why.append(f"needs sm_{min_sm(p['stack'])}+")
    if p["vram_gib"] > vram:
        why.append(f"measured with {p['vram_gib']} GiB VRAM free")
    if p["ram_gib"] > ram:
        why.append(f"measured with {p['ram_gib']} GiB RAM available")
    return why


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vram", type=float, help="free VRAM in GiB (default: this PC now)")
    ap.add_argument("--ram", type=float, help="available RAM in GiB (default: this PC now)")
    ap.add_argument("--sm", type=int, default=0, help="GPU generation: 86 = RTX 30, 89 = RTX 40, 120 = RTX 50")
    ap.add_argument("--allow-table", action="store_true", help="also pass Basalt's n-gram table read from the SSD")
    ap.add_argument("--all", action="store_true", help="list every measured point, with why it doesn't fit")
    a = ap.parse_args()
    vram, ram, sm = machine(a)
    allowed = ALLOWED | ({"lookup table"} if a.allow_table else set())
    print(f"Machine: {vram} GiB VRAM free, {ram} GiB RAM available, sm_{sm}. Passing SSD classes: {', '.join(sorted(allowed))}.")
    pts = list(points())
    groups = {}
    for p in pts:
        p["why"] = fits(p, vram, ram, sm, allowed)
        if not p["why"]:
            groups.setdefault((p["runtime"], p["model"], p["mode"], p["args"], p["reasoning"]), []).append(p)
    rows = sorted((median_point(g) for g in groups.values()),
                  key=lambda p: (p["reasoning"] == "off", quality(p["model"]), p["write"] or 0), reverse=True) \
        if not a.all else sorted(pts, key=lambda p: (bool(p["why"]), p["reasoning"], -(p["write"] or 0)))
    f = bench.fmt
    print("\n| Engine | Pack | Flags | Reasoning | avg write tok/s | avg total tok/s | read tok/s 32K / 135K | measured with "
          "VRAM / RAM (GiB) | SSD | " + ("why not" if a.all else "evidence") + " |\n|---|---|---|---|---:|---:|---|---|---|---|")
    for p in rows:
        mem = f"{p['vram_gib']} / {p['ram_gib']}" + (" (held)" if p["imitated"] else "")
        print(f"| {p['runtime']} | {p['model']} | {p['args'] or '-'} | {p['reasoning']} | {f(p['write'], '.0f')} | "
              f"{f(p['total'], '.0f')} | {f(p['read_32k'], ',.0f')} / {f(p['read_128k'], ',.0f')} | {mem} | {p['ssd']} | "
              + ("; ".join(p["why"]) or "fits" if a.all else f"{p['bench']}, {p['starts']} start(s)") + " |")
    if not rows:
        print("\nNothing measured fits. Try --allow-table, or --all to see what was measured and why each misses.")
    elif not a.all:
        top = rows[0]
        print(f"\nBest: {top['runtime']} with {top['model']}" + (f" ({top['args']})" if top["args"] else "") +
              f": python scripts/serve.py --stack {top['stack']} --runtime {top['runtime']} --model {top['model']} "
              f"--mode {top['mode']}" +
              (f' --engine-args="{top["args"]}"' if top["args"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
