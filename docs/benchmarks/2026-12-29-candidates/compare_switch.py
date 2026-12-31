"""Basalt v0.12.0 beside v0.11.0 on Qwen4 (`daily`'s setup), against the bars set before the run (queue.py, group `switch`).

python docs/benchmarks/2026-12-29-candidates/compare_switch.py   (reads committed results only, loads no model)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-26-all-models"))
from compare_main import OLD, reads, rows, sign_test  # noqa: E402

SETS = ("humaneval", "math500", "aime25")


def evals():
    up = down = 0
    for name in SETS:
        old = OLD / "evals" / f"{name}-stq25-long_v0.11.0-evals-off-reason-off.jsonl"
        new = next(iter(sorted((HERE / "evals").glob(f"{name}-*v012-evals-off*.jsonl"))), None)
        if not new:
            print(f"{name}: no result yet")
            continue
        a, b = rows(old), rows(new)
        assert a.keys() == b.keys(), f"{name}: {len(a)} problems against {len(b)}"
        gained = [i for i in a if b[i]["ok"] and not a[i]["ok"]]
        lost = [i for i in a if a[i]["ok"] and not b[i]["ok"]]
        up, down = up + len(gained), down + len(lost)
        print(f"{name}: v0.11.0 {sum(r['ok'] for r in a.values())}/{len(a)}, v0.12.0 {sum(r['ok'] for r in b.values())}/{len(b)}; "
              f"same text {sum(a[i].get('answer') == b[i].get('answer') for i in a)}; sign test p={sign_test(len(gained), len(lost)):.2f}\n"
              f"   right only on v0.12.0 {gained}\n   right only on v0.11.0 {lost}")
    print(f"all sets: right only on v0.12.0 {up}, only on v0.11.0 {down}; sign test p={sign_test(up, down):.2f}")


if __name__ == "__main__":
    evals()
    reads(OLD, "stq25:long@v0.11.0-recall")
    reads(HERE, "stq25:long@v012-recall")
    for tag in ("long360-1", "long360-2", "long360-recall"):
        reads(OLD, f"stq25:max@v0.11.0-{tag}")
    reads(HERE, "stq25:max@v012-long360")
