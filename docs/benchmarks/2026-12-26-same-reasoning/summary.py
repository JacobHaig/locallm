"""The table of this run, from matrix.json: how much each model thought, how fast it wrote, and what came out. Same definitions as the summary.py of
2026-12-25-small-models: the averages are means over the tasks of each task's median; a whole program parses, out of 12 answers (game, agent and the four programs).

  python docs/benchmarks/2026-12-26-same-reasoning/summary.py
"""
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
SHORT, FOUR = ("prose", "code", "struct", "edit"), ("tetris", "kanban", "api", "bugfix")
SIX, CODE = (*SHORT, "game", "agent"), ("game", "agent", *FOUR)
CARD_MIB = 16303 - 326  # the driver keeps ~326 MiB (B-392)

with open(os.path.join(HERE, "matrix.json"), encoding="utf-8") as f:
    results = json.load(f)["results"]


def mean(tasks, key):
    return st.mean(t["median"][key] for t in tasks)


def spread(runs):
    n = sorted(r["reasoning_tokens"] or 0 for r in runs)
    return f"{n[0]:,} / {st.median(n):,.0f} / {n[-1]:,}"


print("| Setup | thinking tokens, 12 code answers: least / median / most | the same, 8 short answers | six tasks: write / total tok/s | programs: write / total tok/s | "
      "answer tokens after the thinking, median of 12 | seconds an answer, median of 12 (longest) | whole programs (of 12) | cut off (of 12) | card / RAM GiB |")
print("|---|" + "---:|" * 9)
for name, e in results.items():
    on = e.get("reasoning_on") or {}
    if any(t not in on for t in (*SIX, *FOUR)):
        print(f"| {name.split('@')[-1]} | not finished: {', '.join(on)} |")
        continue
    six, four, short, code = ([on[t] for t in tasks] for tasks in (SIX, FOUR, SHORT, CODE))
    runs, s = [r for t in code for r in t["runs"]], e["sessions"][-1]
    secs = [r["total_s"] for r in runs]
    card = max(s["peak"]["vram_mib"], CARD_MIB - s["lowest"]["vram_mib"] - e["vram_used_before_mib"]) / 1024
    print(f"| {name.split('@')[-1]} | {spread(runs)} | {spread([r for t in short for r in t['runs']])} | {mean(six, 'decode_tps'):.0f} / {mean(six, 'e2e_tps'):.0f} | "
          f"{mean(four, 'decode_tps'):.0f} / {mean(four, 'e2e_tps'):.0f} | {st.median(r['tokens'] - (r['reasoning_tokens'] or 0) for r in runs):,.0f} | {st.median(secs):.0f} ({max(secs):.0f}) | "
          f"{sum(bool(r['parses']) for r in runs)} | {sum(r['finish'] == 'length' for r in runs)} | {card:.1f} / {s['peak']['ram_mib'] / 1024:.1f} |")
