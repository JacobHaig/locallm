"""Basalt main cd8df28 beside v0.11.0 on the same weights: accuracy problem by problem, recall and reading of long prompts.

python docs/benchmarks/2026-12-26-all-models/compare_main.py   (reads committed results only, loads no model)
"""
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "2026-12-23-basalt-011"
SETS = ("humaneval", "math500", "aime25", "gsm8k")


def rows(path):
    return {r["i"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def sign_test(a, b):
    """Two-sided chance of a split at least this uneven when both sides are equally good."""
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def evals():
    for name in SETS:
        old = OLD / "evals" / f"{name}-stq25-long_v0.11.0-evals-off-reason-off.jsonl"
        new = next(iter(sorted((HERE / "evals").glob(f"{name}-*main-evals-off*.jsonl"))), None) if (HERE / "evals").is_dir() else None
        if not (old.is_file() and new):
            print(f"{name}: no pair yet")
            continue
        a, b = rows(old), rows(new)
        both = sorted(a.keys() & b.keys())
        gained = [i for i in both if b[i]["ok"] and not a[i]["ok"]]
        lost = [i for i in both if a[i]["ok"] and not b[i]["ok"]]
        same = sum(a[i].get("answer") == b[i].get("answer") for i in both)
        print(f"{name}: v0.11.0 {sum(r['ok'] for r in a.values())}/{len(a)}, main {sum(r['ok'] for r in b.values())}/{len(b)}; "
              f"same text {same}/{len(both)}; right only on main {gained}, only on v0.11.0 {lost}; sign test p={sign_test(len(gained), len(lost)):.2f}")


def reads(folder, key):
    r = json.loads((folder / "matrix.json").read_text(encoding="utf-8"))["results"].get(key)
    if not r:
        print(f"{key}: no result yet")
        return
    s = r["sessions"][-1]
    print(f"{key}: {r['ram_free_mib'] / 1024:.1f} GiB of RAM free at start, card peak {s.get('server_gpu_mib')}, pc_in_use {s.get('pc_in_use')}")
    for part in ("prefill", "longctx"):
        for name, w in (r.get(part) or {}).items():
            for x in w["runs"]:
                recall = f", recall {x['recall']:.0%}" if x.get("recall") is not None else ""
                print(f"   {name}: {x['prompt_tokens']:,} tokens, first token {x['ttft_s']:.1f} s, {x['read_tps']:,.0f} read tok/s, "
                      f"{x['decode_tps']:.0f} write tok/s, {x['tokens']} tokens{recall}")
            runs = [x["recall"] for x in w["runs"] if x.get("recall") is not None]
            if runs:
                print(f"   {name}: mean recall {sum(runs) / len(runs):.1%} of {len(runs)} runs")


if __name__ == "__main__":
    evals()
    reads(OLD, "stq25:long@v0.11.0-recall")
    reads(HERE, "stq25:long@main-recall")
    for tag in ("long360-1", "long360-2", "long360-recall"):
        reads(OLD, f"stq25:max@v0.11.0-{tag}")
    reads(HERE, "stq25:max@main-long360")
