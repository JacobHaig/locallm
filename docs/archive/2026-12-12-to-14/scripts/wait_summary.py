"""Per start and workload: Basalt's --decode-timing and --wait-stats lines from engine logs.
usage: python wait_summary.py <engine log> [<engine log> ...]
Requests are taken in order (code x3, game x3, agent x3); a wait block belongs to the request whose timing line follows it."""
import re
import statistics as st
import sys

WL = ["code"] * 3 + ["game"] * 3 + ["agent"] * 3


def parse(path):
    reqs, blocks = [], []
    cur = None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"dm_wait over \d+ windows", line)
        if m:
            cur = {}
            continue
        if cur is not None:
            m = re.search(r"layers/window, +([\d.]+)% waited", line)
            if m:
                cur["waited_pct"] = float(m[1])
            m = re.search(r"total: ([\d.]+) ms/window waited", line)
            if m:
                cur["wait_ms"] = float(m[1])
            m = re.search(r"per layer wait us: (.*)", line)
            if m:
                v = [float(x) for x in m[1].split()]
                cur["l0_us"] = v[0]
            m = re.search(r"landed after the doorbell: 1: [\d.]+/window ([\d.]+) us", line)
            if m:
                cur["land1_us"] = float(m[1])
                blocks.append(cur)
                cur = None
            continue
        m = re.search(r"decode timing: (\d+) windows, slot 0, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window: "
                      r"shared verify ([\d.]+)", line)
        if m and int(m[1]) > 100:
            reqs.append(dict(win=int(m[1]), T=float(m[2]), tpw=float(m[3]), ms=float(m[4]), ver=float(m[5]),
                             blocks=blocks))
            blocks = []
    return reqs


def med(xs):
    return st.median(xs) if xs else float("nan")


for path in sys.argv[1:]:
    reqs = parse(path)
    name = re.search(r"engine-(.*)\.log", path.replace("\\", "/").split("/")[-1])[1]
    print(f"== {name}: {len(reqs)} requests")
    for w in ("code", "game", "agent"):
        rs = [r for r, k in zip(reqs, WL) if k == w]
        if not rs:
            continue
        bl = [b for r in rs for b in r["blocks"]]
        print(f"  {w:<6} ms/win {med([r['ms'] for r in rs]):5.2f}  verify {med([r['ver'] for r in rs]):5.2f}"
              f"  outside {med([r['ms'] - r['ver'] for r in rs]):4.2f}  tok/win {med([r['tpw'] for r in rs]):4.2f}"
              f"  | {len(bl):2d} blocks: wait {med([b['wait_ms'] for b in bl]):4.2f} ms"
              f" ({min([b['wait_ms'] for b in bl], default=0):.2f}-{max([b['wait_ms'] for b in bl], default=0):.2f})"
              f"  waited {med([b['waited_pct'] for b in bl]):4.1f}%  L0 {med([b['l0_us'] for b in bl]):4.0f} us"
              f"  1-expert land {med([b['land1_us'] for b in bl]):5.1f} us")
