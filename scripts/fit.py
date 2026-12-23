"""Which measured setup fits a machine without reading weights from the SSD, best first (`make fit`).

Every benchmark session that ran the six tasks and checked the SSD (matrix.py's `disk_in_tests`, from 2026-12-21) is a
measured point: the engine, version and pack, the free VRAM and available RAM it started with, what it read from files
per generated token, and its average write / total tok/s. A machine fits a setup when some point of it passed the check
with no more free VRAM than the machine has (VRAM_SLACK_GIB) and the machine has the RAM the point needed, on a GPU the engine supports.
Speeds are that point's. A run that sized itself to the RAM it found (Basalt placing experts in RAM) needed all it started
with; any other run needed what it took (available RAM at start less the lowest seen after load or at the end) plus
RAM_GUARD_MIB, since it takes the same on any machine.

  make fit                                     # this PC as it is now
  make fit ARGS="--vram 8.5 --ram 7 --sm 86"   # another machine: free VRAM and available RAM in GiB, GPU generation
  make fit ARGS="--allow-table"                # also count Basalt's n-gram table read from the SSD (no weights there)
  make fit ARGS="--all"                        # every measured point, passing or not
  make fit ARGS="--machines"                   # the best setup for each machine in MACHINES: the tier table

A pass has to hold: a setup does not fit when another start of it failed the check with at least as much free VRAM and
available RAM. Imitated machines (memory held by matrix.py --hold-*) keep this PC's RTX 5080 chip: their speeds are this
chip's, and a bigger card (a 5090) can only be credited with what was measured here. So are llama.cpp runs told to use only
part of this card (`-fitt` of SMALL_CARD_FITT_MIB or more).
"""

import argparse
import glob
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common as c  # noqa: E402
import matrix  # noqa: E402

MEASURED_ON_MIB = 16303  # total VRAM of the RTX 5080 the sessions before vram_total_mib was recorded ran on
ALLOWED = {"none"}
# Available RAM a run that takes a fixed amount must keep: Basalt's own RAM guard default. On this PC llama.cpp b13569
# ended its run with 2.9 GiB available and its page file did not grow (2026-12-21 11:29).
RAM_GUARD_MIB = 2048
# A start can't choose its free VRAM: the desktop held 967-1,823 MiB before load over 29 starts on 2026-12-20/21 (median
# 1,112, i.e. 14.83 GiB free: the light-desktop row). A point counts for a machine with up to this much less free VRAM.
# Basalt's dense packs refuse to load rather than spill, and its MoE packs keep every expert in RAM with VRAM as a cache,
# so this moves speed a little, not the SSD verdict.
VRAM_SLACK_GIB = 0.25
# llama.cpp told to leave more of this card than any desktop needs stands for a smaller card: it needed what it took plus
# this margin, and there it runs with this margin.
SMALL_CARD_FITT_MIB, FITT_MIB = 4096, 512
MACHINES = [  # name, free VRAM GiB (the card less ~1.5 GiB for a desktop), available RAM GiB, GPU generation
    ("RTX 5090 32 GB, 64 GB RAM", 30.0, 52.0, 120),
    ("RTX 5080 16 GB, 32 GB RAM, light desktop (this PC)", 14.8, 21.6, 120),
    ("RTX 5080 16 GB, 32 GB RAM, busy desktop", 13.4, 16.7, 120),
    ("RTX 5080 16 GB, 16 GB RAM", 14.8, 7.0, 120),
    ("RTX 5070 12 GB, 32 GB RAM (Basalt needs an RTX 50; ~10.5 GiB free beside a desktop)", 10.5, 21.6, 120),
    ("RTX 3080 10 GB, 32 GB RAM", 8.5, 21.6, 86),
    ("RTX 3080 10 GB, 16 GB RAM", 8.5, 7.0, 86),
]


def points():
    """One per benchmark result and reasoning mode with all six tasks and an SSD verdict."""
    for path in sorted(glob.glob(os.path.join(c.REPO, "docs", "benchmarks", "*", "matrix.json"))):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for key, e in data.get("results", {}).items():
            sessions = [s for s in e.get("sessions", []) if "read_kib_per_token" in s.get("disk_in_tests", {})
                        and matrix.session_ssd(s, e.get("config", {}))["ssd"] != "not measured"]
            if not sessions:
                continue
            s = sessions[-1]
            cfg, held = e.get("config", {}), s.get("held", {})
            vram = held.get("vram_free_mib") or s.get("vram_total_mib", MEASURED_ON_MIB) - s["vram_used_before_mib"]
            lows = [x["ram_free_mib"] for x in (s.get("after_load"), s.get("at_end")) if x and "ram_free_mib" in x]
            placed = s.get("placed") or {}
            sized = cfg.get("stack", "basalt") in matrix.SIZES_ITSELF and bool(placed.get("ram_gib") or placed.get("ssd_gib"))
            ram_need = s["ram_free_mib"] if sized or not lows else \
                min(s["ram_free_mib"], s["ram_free_mib"] - min(lows) + RAM_GUARD_MIB)
            fitt = re.search(r"-fitt (\d+)", s.get("engine_args", ""))
            small = bool(fitt) and int(fitt[1]) >= SMALL_CARD_FITT_MIB and "vram_used_after_load_mib" in s
            if small:
                vram = s["vram_used_after_load_mib"] - s["vram_used_before_mib"] + FITT_MIB
            stack = cfg.get("stack", "basalt")
            runtime = s.get("runtime") or c.PINS["engines"][stack]["base"]
            for rmode in ("off", "on"):
                av = bench.averages(e.get(f"reasoning_{rmode}") or {})
                if av["tasks"] != len(bench.ALL):
                    continue
                reads = {w: (r.get("median") or {}).get("prefill_tps") for w, r in (e.get("prefill") or {}).items()}
                yield {"key": key, "bench": os.path.basename(os.path.dirname(path)), "stack": stack, "runtime": runtime,
                       "model": cfg.get("model"), "mode": cfg.get("mode", "fast"), "reasoning": rmode,
                       "args": re.sub(r"-fitt \d+", f"-fitt {FITT_MIB}", s["engine_args"]) if small else s.get("engine_args", "").replace(
                           matrix.CONFIGS.get(key.split("@")[0], {}).get("engine_args", ""), "").strip(),
                       "vram_gib": round(vram / 1024, 1), "ram_gib": round(s["ram_free_mib"] / 1024, 1),
                       "ram_need_gib": round(ram_need / 1024, 1),
                       "imitated": bool(held) or small, "ssd": matrix.session_ssd(s, cfg)["ssd"],
                       "kib": s["disk_in_tests"]["read_kib_per_token"] + (s["disk_in_tests"].get("fault_kib_per_token") or 0),
                       "write": av["write"], "total": av["total"],
                       "read_32k": reads.get("prefill_32k"), "read_128k": reads.get("prefill_128k"),
                       "long_prompt": ((e.get("prefill") or {}).get("prefill_128k", {}).get("median") or {}).get("prompt_tokens")}


def median_point(group):
    """One row for a setup's fitting points (its starts): the median of each speed, the most memory any of them had."""
    out = dict(group[0], starts=len(group))
    for k in ("write", "total", "read_32k", "read_128k"):
        vals = [p[k] for p in group if p[k] is not None]
        out[k] = statistics.median(vals) if vals else None
    for k in ("vram_gib", "ram_gib", "ram_need_gib"):
        out[k] = max(p[k] for p in group)
    return out


def min_sm(stack):
    return c.PINS["engines"].get(stack, {}).get("min_sm", 0)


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
    if p["vram_gib"] > vram + VRAM_SLACK_GIB:
        why.append(f"measured with {p['vram_gib']} GiB VRAM free")
    if p["ram_need_gib"] > ram:
        why.append(f"needs {p['ram_need_gib']} GiB RAM available")
    return why


def setup(p):
    return p["runtime"], p["model"], p["mode"], p["args"], p["reasoning"]


def ranked(pts, vram, ram, sm, allowed):
    """Every point with why it doesn't fit this machine (empty: it fits), and the fitting setups best first."""
    failed = [q for q in pts if q["ssd"] not in allowed]
    for p in pts:
        p = dict(p, why=fits(p, vram, ram, sm, allowed))
        worse = [q for q in failed if setup(q) == setup(p) and q is not p and q["vram_gib"] >= p["vram_gib"]
                 and q["ram_gib"] >= p["ram_gib"]]
        if not p["why"] and worse:
            p["why"] = [f"another start with as much memory failed ({worse[0]['ssd']}, {worse[0]['bench']})"]
        p["starts_total"] = sum(1 for q in pts if setup(q) == setup(p))
        yield p


def best(pts, vram, ram, sm, allowed):
    groups = {}
    for p in ranked(pts, vram, ram, sm, allowed):
        if not p["why"]:
            groups.setdefault(setup(p), []).append(p)
    return sorted((median_point(g) for g in groups.values()),
                  key=lambda p: (p["reasoning"] == "off", p["write"] or 0), reverse=True)


def read_long(p):
    """The long read: Qwen4 reads the 131,072-token target as ~135K tokens, other models' tokenizers make it ~106K."""
    return bench.fmt(p["read_128k"], ",.0f") + (f" ({round(p['long_prompt'] / 1000)}K)" if p.get("long_prompt") else "")


def aa(model):
    return c.PINS["models"].get(model, {}).get("quality", {}).get("aa")


def tier_table(pts, allowed):
    """Per machine, the fastest fitting setup of each model (reasoning off decides; the same setup's reasoning-on row)."""
    f = bench.fmt
    print("| Machine | VRAM free / RAM available (GiB) | Model (AA index) | Setup | avg write / total tok/s, reasoning off "
          "| reasoning on | read tok/s, long prompt (its size in that model's tokens) |\n|---|---|---|---|---|---|---:|")
    for name, vram, ram, sm in MACHINES:
        rows = best(pts, vram, ram, sm, allowed)
        first = {}
        for r in rows:
            if r["reasoning"] == "off":
                first.setdefault(r["model"], r)  # rows come fastest first
        if not first:
            print(f"| {name} | {vram} / {ram} | nothing measured fits | | | | |")
        for r in first.values():
            on = next((q for q in rows if q["reasoning"] == "on" and setup(q)[:4] == setup(r)[:4]), None)
            print(f"| {name} | {vram} / {ram} | {r['model']}" + (f" ({aa(r['model'])})" if aa(r["model"]) else "") +
                  f" | {r['runtime']}" + (f" `{r['args']}`" if r["args"] else "") +
                  f", {r['starts']} of {r['starts_total']} starts | {f(r['write'], '.0f')} / {f(r['total'], '.0f')} | " +
                  (f"{f(on['write'], '.0f')} / {f(on['total'], '.0f')}" if on else "-") + f" | {read_long(r)} |")
    print("\nA row lists setups measured on this PC with no more memory than that machine has, so a bigger card (the 5090) "
          "only gets what fit this 5080: with twice the VRAM it may also run setups that read the SSD here (not measured). "
          "AA index: Artificial Analysis Intelligence Index of the full-precision model (config/pins.json), higher is better.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vram", type=float, help="free VRAM in GiB (default: this PC now)")
    ap.add_argument("--ram", type=float, help="available RAM in GiB (default: this PC now)")
    ap.add_argument("--sm", type=int, default=0, help="GPU generation: 86 = RTX 30, 89 = RTX 40, 120 = RTX 50")
    ap.add_argument("--allow-table", action="store_true", help="also pass Basalt's n-gram table read from the SSD")
    ap.add_argument("--all", action="store_true", help="list every measured point, with why it doesn't fit")
    ap.add_argument("--machines", action="store_true", help="the best setup for each machine in MACHINES (the tier table)")
    a = ap.parse_args()
    allowed = ALLOWED | ({"lookup table"} if a.allow_table else set())
    pts = list(points())
    if a.machines:
        print(f"Passing SSD classes: {', '.join(sorted(allowed))}. Speeds are this PC's RTX 5080 with the memory held.\n")
        return tier_table(pts, allowed) or 0
    vram, ram, sm = machine(a)
    print(f"Machine: {vram} GiB VRAM free, {ram} GiB RAM available, sm_{sm}. Passing SSD classes: {', '.join(sorted(allowed))}.")
    rows = best(pts, vram, ram, sm, allowed) if not a.all else \
        sorted(ranked(pts, vram, ram, sm, allowed), key=lambda p: (bool(p["why"]), p["reasoning"], -(p["write"] or 0)))
    f = bench.fmt
    print("\n| Engine | Pack | Flags | Reasoning | avg write tok/s | avg total tok/s | read tok/s 32K / long | VRAM free "
          "at start / RAM needed (GiB) | SSD | " + ("why not" if a.all else "evidence") + " |\n|---|---|---|---|---:|---:|---|---|---|---|")
    for p in rows:
        mem = f"{p['vram_gib']} / {p['ram_need_gib']}" + (f" of {p['ram_gib']}" if p["ram_need_gib"] < p["ram_gib"] else "") + \
            (" (held)" if p["imitated"] else "")
        print(f"| {p['runtime']} | {p['model']} | {p['args'] or '-'} | {p['reasoning']} | {f(p['write'], '.0f')} | "
              f"{f(p['total'], '.0f')} | {f(p['read_32k'], ',.0f')} / {read_long(p)} | {mem} | {p['ssd']} | "
              + ("; ".join(p["why"]) or "fits" if a.all else f"{p['bench']}, {p['starts']} of {p['starts_total']} starts") + " |")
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
