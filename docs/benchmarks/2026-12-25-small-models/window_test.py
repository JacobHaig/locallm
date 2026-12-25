"""Does `muse` load with the window start.py picks, from all of the card free down to the least the preset starts with? BIBLE B-403.

  python docs/benchmarks/2026-12-25-small-models/window_test.py

scripts/vram_ballast.py holds the difference to what is free now. Per window: one start through start.py (without the browser), a short answer, and for the
smallest window a prompt that fills most of it. Results: window-test.json, output: window-<GiB>.log.
"""

import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live_test import HERE, REPO, RUN, answered, ask, say, until  # noqa: E402
import common  # noqa: E402
import memcheck  # noqa: E402
import start  # noqa: E402

TARGETS = (14.5, 14.2, 13.9)  # GiB free


def ballast(target_gib):
    """Hold video memory until `target_gib` is free, no more than 0.05 GiB under what it says; returns its process, or None if none is needed."""
    mib = common.gpu_free_mib() - round(target_gib * 1024) - 350  # its own CUDA context takes a few hundred
    for _ in range(4):
        proc = subprocess.Popen([sys.executable, os.path.join("scripts", "vram_ballast.py"), "--mib", str(max(1, mib)), "--minutes", "5"], cwd=REPO,
                                stdout=subprocess.PIPE, text=True)
        proc.stdout.readline()
        time.sleep(2)
        over = common.gpu_free_mib() - round(target_gib * 1024)
        if abs(over) <= 25:
            return proc
        proc.kill()
        proc.wait()
        time.sleep(2)
        mib += over
    raise RuntimeError(f"no {target_gib} GiB free with a ballast (off by {over} MiB)")


def main():
    if common.server_pids():
        common.die("a server of this repo is running")
    if not memcheck.check(start.PRESETS["muse"].ram_gib, TARGETS[0], 1, lambda s: None):
        common.die("not enough memory")
    results = []
    for gib in TARGETS:
        hold = ballast(gib)
        window = start.window_for("muse", common.gpu_free_mib())
        path = os.path.join(HERE, f"window-{gib}.log")
        out = {"free_gib": round(common.gpu_free_mib() / 1024, 2), "window": window}
        with open(path, "w", encoding="utf-8") as f:
            proc = subprocess.Popen([sys.executable, "-u", "-c", RUN, "muse", "--idle", "0"], cwd=REPO, stdout=f, stderr=subprocess.STDOUT,
                                    env={**os.environ, "PYTHONIOENCODING": "utf-8"}, creationflags=0x08000000 if common.WIN else 0)
        watch = memcheck.Watch(log=say, server=False)
        try:
            until("an answer", lambda: proc.poll() is not None or answered(), 60)
            out["answers"] = proc.poll() is None
            if out["answers"] and gib == TARGETS[-1]:
                out["long"] = ask("Summarise this list in one sentence.\n" + "\n".join(f"{i}: item {i * 7919 % 9973} costs {i % 97} coins" for i in range(1700)))
        except (TimeoutError, OSError, ValueError) as e:
            out["error"] = f"{type(e).__name__}: {e}"
        out["least_free_mib"] = watch.end()["vram_mib"]
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        out["log"] = [ln[:200] for ln in text.splitlines() if "window of" in ln or "did not load" in ln or " done " in ln or "warning" in ln]
        common.stop_servers()
        hold.kill()
        proc.wait(20)
        time.sleep(4)
        say(json.dumps(out))
        results.append(out)
    with open(os.path.join(HERE, "window-test.json"), "w", encoding="utf-8") as f:
        json.dump({"time": time.strftime("%Y-%m-%d %H:%M"), "starts": results}, f, indent=1)
    return 0 if all(r["answers"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
