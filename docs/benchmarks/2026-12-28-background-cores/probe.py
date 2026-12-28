"""Which cores does Windows give a program started in the background, and does asking for full speed change it?

Windows build 26300 (installed 2026-12-28) is said to run background programs on the slow cores. This starts a worker the
way the benchmark queue starts everything (detached, no window), lets 1 and 15 threads hash for a moment (15: Basalt's
CPU pool), and notes the core under each thread after every block.

  python probe.py [--seconds 1.5] [--rounds 3] [--out probe.json]
"""
import argparse
import collections
import ctypes
import hashlib
import json
import os
import statistics
import subprocess
import sys
import threading
import time
from ctypes import wintypes

k = ctypes.WinDLL("kernel32", use_last_error=True)
k.GetCurrentProcess.restype = wintypes.HANDLE
k.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]


class Throttling(ctypes.Structure):
    _fields_ = [("version", wintypes.ULONG), ("control", wintypes.ULONG), ("state", wintypes.ULONG)]


def full_speed(handle):
    t = Throttling(1, 1, 0)  # control EXECUTION_SPEED, and leave it off
    return bool(k.SetProcessInformation(wintypes.HANDLE(handle), 4, ctypes.byref(t), ctypes.sizeof(t)))


def fast_cores():
    """Logical processors of the highest efficiency class (the P-cores)."""
    n = wintypes.ULONG()
    k.GetSystemCpuSetInformation(None, 0, ctypes.byref(n), None, 0)
    buf = ctypes.create_string_buffer(n.value)
    k.GetSystemCpuSetInformation(buf, n, ctypes.byref(n), None, 0)
    raw, off, cls = buf.raw, 0, {}
    while off < n.value:
        cls[raw[off + 14]] = raw[off + 18]
        off += int.from_bytes(raw[off:off + 4], "little")
    return sorted(c for c, e in cls.items() if e == max(cls.values()))


def work(threads, seconds):
    fast, block, seen, done = set(fast_cores()), bytes(1 << 16), collections.Counter(), []
    end = time.perf_counter() + seconds

    def run():
        n = 0
        while time.perf_counter() < end:
            hashlib.sha256(block).digest()  # releases the GIL
            seen[k.GetCurrentProcessorNumber() in fast] += 1
            n += 1
        done.append(n)

    ts = [threading.Thread(target=run) for _ in range(threads)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return {"fast_core_pct": round(100 * seen[True] / sum(seen.values())), "mb_per_s": round(sum(done) / 16 / seconds)}


def child(how, threads, seconds):
    cmd = [sys.executable, __file__, "--worker", str(threads), "--seconds", str(seconds)]
    p = subprocess.Popen(cmd + (["--self"] if how == "asks itself" else []), stdout=subprocess.PIPE, text=True)
    if how == "parent asks":
        assert full_speed(int(p._handle))
    return json.loads(p.communicate()[0])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--seconds", type=float, default=1.5)
    a.add_argument("--rounds", type=int, default=3)
    a.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe.json"))
    a.add_argument("--worker", type=int)
    a.add_argument("--self", action="store_true")
    a.add_argument("--detached", action="store_true")
    a = a.parse_args()
    if a.worker:
        if a.self:
            full_speed(k.GetCurrentProcess())
        return print(json.dumps(work(a.worker, a.seconds)))
    if not a.detached:  # the queue's own way of starting: no window, new group, out of the job
        subprocess.Popen([sys.executable, __file__, "--detached", "--seconds", str(a.seconds), "--rounds", str(a.rounds), "--out", a.out],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=0x08000000 | 0x200 | 0x01000000).wait()
        return print(open(a.out).read())
    rows = collections.defaultdict(list)
    for _ in range(a.rounds):
        for threads in (1, 15):
            for how in ("nothing", "parent asks", "asks itself"):
                rows[f"{threads} threads, {how}"].append(child(how, threads, a.seconds))
    full_speed(k.GetCurrentProcess())  # is it inherited? the parent now has it, the child doesn't ask
    for _ in range(a.rounds):
        rows["1 threads, only its parent has it"].append(child("nothing", 1, a.seconds))
    out = {"at": time.strftime("%Y-%m-%d %H:%M"), "windows": sys.getwindowsversion().build, "fast_cores": fast_cores(), "seconds": a.seconds,
           "median": {n: {m: statistics.median(r[m] for r in rs) for m in rs[0]} for n, rs in rows.items()}, "runs": rows}
    json.dump(out, open(a.out, "w"), indent=1)


main()
