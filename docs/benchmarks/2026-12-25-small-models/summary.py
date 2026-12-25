"""The comparison table of this run, from matrix.json: speed (mean over the six usual tasks and over the four whole programs), how many programs came out whole,
reads, and memory. "card" is the larger of what Windows counts for the server and how much fuller the card was than before the start.

  python docs/benchmarks/2026-12-25-small-models/summary.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SIX, PROGRAMS = ("prose", "code", "struct", "edit", "game", "agent"), ("tetris", "kanban", "api", "bugfix")
CARD_MIB = 16303 - 326  # the driver keeps ~326 MiB (B-392)
USED_MEANWHILE = {"stq25:long@daily"}  # the user came back during it and other programs took ~0.9 GiB of the card: only its own counter holds

with open(os.path.join(HERE, "matrix.json"), encoding="utf-8") as f:
    results = json.load(f)["results"]


def mean(tasks, by, key):
    return sum(by[t]["median"][key] for t in tasks) / len(tasks)


print("| model | reasoning | six tasks: write / total tok/s | programs: write / total tok/s | whole programs (of 12) | Tetris: tokens, seconds | cut off at the token limit |")
print("|---|---|---:|---:|---:|---:|---:|")
for config, r in results.items():
    if "graphs" in config:
        continue
    for mode in ("off", "on"):
        by = r.get(f"reasoning_{mode}")
        if not by or any(t not in by for t in (*SIX, *PROGRAMS)):
            continue
        whole = sum(by[t]["median"]["parses"] for t in ("game", "agent", *PROGRAMS))
        cut = sum(one.get("finish") == "length" for t in ("game", "agent", *PROGRAMS) for one in by[t]["runs"])
        t = by["tetris"]["median"]
        print(f"| {config.split('@')[-1]} | {mode} | {mean(SIX, by, 'decode_tps'):.0f} / {mean(SIX, by, 'e2e_tps'):.0f} | {mean(PROGRAMS, by, 'decode_tps'):.0f} / {mean(PROGRAMS, by, 'e2e_tps'):.0f} "
              f"| {whole} | {t['tokens']:,.0f}, {t['total_s']:.0f} | {cut} of 12 |")
print("\n| model | card GiB | RAM GiB | reads: prompt tokens at tok/s (seconds) | loads in s |\n|---|---:|---:|---|---:|")
for config, r in results.items():
    s = r["sessions"][-1]
    if "graphs" in config or not s.get("peak"):
        continue
    card = max(s["peak"]["vram_mib"], 0 if config in USED_MEANWHILE else CARD_MIB - s["lowest"]["vram_mib"] - r["vram_used_before_mib"]) / 1024
    reads = [m for k, m in sorted(((k, v["median"]) for part in ("prefill", "reasoning_off", "reasoning_on") for k, v in (r.get(part) or {}).items() if k.startswith("prefill")), key=lambda x: x[1]["prompt_tokens"])]
    print(f"| {config.split('@')[-1]} | {card:.1f} | {s['peak']['ram_mib'] / 1024:.1f} | " + "; ".join(f"{m['prompt_tokens']:,.0f} at {m['prompt_tokens'] / m['ttft_s']:,.0f} ({m['ttft_s']:.0f})" for m in reads) + f" | {r['load_s']:.0f} |")
