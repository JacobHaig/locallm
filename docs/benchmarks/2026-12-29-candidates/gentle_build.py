"""Runs a build next to someone else's work: idle priority (its children inherit it), only while enough RAM is free.

    python gentle_build.py [--start 6] [--stop 2.5] [--until 22:45] scripts/build_basalt.py --source nest-src --jobs 1

Starts when --start GiB of RAM were free for a minute, stops the build (its own process tree, nothing else) under --stop GiB,
waits and starts again: ninja goes on where it was. Exit: the build's own, or 9 when --until came first.
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
import common as c  # noqa: E402

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--start", type=float, default=6.0, help="GiB of RAM free for a minute before the build starts")
p.add_argument("--stop", type=float, default=2.5, help="GiB of free RAM under which it is stopped")
p.add_argument("--until", default="22:45", help="time of day at which it gives up")
p.add_argument("command", nargs=argparse.REMAINDER)
a = p.parse_args()
if a.command[:1] == ["--"]:
    del a.command[0]


def say(text):
    print(f"[{time.strftime('%H:%M:%S')}] GENTLE: {text}", flush=True)


def late():
    return time.strftime("%H:%M") >= a.until


def wait_for_ram():
    good, told = 0, 0
    while good < 12:   # 12 looks, 5 s apart
        if late():
            say(f"{a.until} reached while waiting for RAM")
            sys.exit(9)
        ram = c.ram_available_gib()
        good = good + 1 if ram >= a.start else 0
        if time.time() - told > 600:
            say(f"{ram} GiB of RAM free, waiting for {a.start}")
            told = time.time()
        time.sleep(5)


IDLE = 0x40 | 0x08000000 if c.WIN else 0   # IDLE_PRIORITY_CLASS | CREATE_NO_WINDOW
while True:
    wait_for_ram()
    say(f"start, {c.ram_available_gib()} GiB of RAM free")
    t, low, least, why = time.time(), 0, 99.0, None
    b = subprocess.Popen([sys.executable, "-u", *a.command], creationflags=IDLE, stdin=subprocess.DEVNULL,
                         stdout=sys.stdout, stderr=subprocess.STDOUT)
    while b.poll() is None and not why:
        time.sleep(3)
        ram = c.ram_available_gib()
        least = min(least, ram)
        low = low + 1 if ram < a.stop else 0
        why = f"{ram} GiB of RAM free" if low == 3 else f"{a.until} reached" if late() else None
    if not why:
        say(f"the build ended with {b.returncode} after {(time.time() - t) / 60:.1f} min, least free RAM {least} GiB")
        sys.exit(b.returncode)
    c.kill_tree(b.pid)
    b.wait()
    say(f"stopped after {(time.time() - t) / 60:.1f} min: {why}")
    if late():
        sys.exit(9)
