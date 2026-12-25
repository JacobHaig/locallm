"""Switching models and unloading them when idle, with real servers (scripts/start.py; until now tested against stand-ins only, BIBLE B-395).

  python docs/benchmarks/2026-12-25-small-models/live_test.py muse minicpm bonsai     # each one takes the place of the one before it

Every preset runs through start.py as `make <preset>` does, with a short idle time and without --open (it would open a browser). For each:
  start    until the first answer
  unload   how long after the last request, and what RAM and video memory come back
  polls    GET /v1/models three times while it is unloaded: must not load it again
  wake     the first request after that: time to its first token, and what the server read from the SSD for it
  guard    the SSD guard must accept the second load and still watch after it
The next preset is started over an awake server and over an unloaded one in turn. Results: live-test.json, output: live-<preset>.log.
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import common  # noqa: E402
import memcheck  # noqa: E402
import ssd_guard  # noqa: E402
import start  # noqa: E402

IDLE_MIN = 0.5
URL = "http://127.0.0.1:8090"
RUN = ("import sys; sys.path.insert(0, 'scripts'); import start; "
       "start.PRESETS = {n: p._replace(flags=p.flags.replace('--open', '')) for n, p in start.PRESETS.items()}; sys.exit(start.main())")
T0 = time.time()


def say(text):
    print(f"{time.strftime('%H:%M:%S')} {text}", flush=True)


def free():
    return {"ram_gib": round(common.ram_available_gib(), 1), "vram_gib": round(common.gpu_free_mib() / 1024, 1)}


def ask(prompt="Write a Python function that merges two sorted lists. Code only.", tokens=200):
    """One streamed request: seconds to its first token, seconds in all, characters. Raises when the server doesn't answer."""
    body = json.dumps({"model": "x", "stream": True, "max_tokens": tokens, "temperature": 0, "messages": [{"role": "user", "content": prompt}]})
    r = urllib.request.Request(URL + "/v1/chat/completions", body.encode(), {"Content-Type": "application/json"})
    t, first, text = time.time(), None, ""
    with urllib.request.urlopen(r, timeout=300) as f:
        for line in f:
            if line.startswith(b"data: {"):
                for c in json.loads(line[6:]).get("choices", []):
                    d = c.get("delta") or {}
                    if part := (d.get("content") or d.get("reasoning_content") or d.get("reasoning") or ""):
                        first, text = first or time.time(), text + part
    if not text:
        raise ValueError("an empty answer")
    return {"first_token_s": round(first - t, 2), "all_s": round(time.time() - t, 2), "chars": len(text)}


def until(what, test, timeout_s, every=1.0):
    """Seconds until test() is true; raises after timeout_s."""
    t = time.time()
    while time.time() - t < timeout_s:
        if test():
            return round(time.time() - t, 1)
        time.sleep(every)
    raise TimeoutError(f"{what}: not within {timeout_s} s")


def answered():
    try:
        return ask("Say hello.", 16)
    except (urllib.error.URLError, OSError, ValueError):
        return None


def models_polled():
    with urllib.request.urlopen(URL + "/v1/models", timeout=10) as r:
        return r.status


def one(preset, sleep_at_end):
    path = os.path.join(HERE, f"live-{preset}.log")

    def log():
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()

    out = {"preset": preset, "replaces": start.running(), "before": free()}
    say(f"{preset}: starting, in place of {out['replaces']}; {out['before']}")
    t = time.time()
    with open(path, "w", encoding="utf-8") as f:
        proc = subprocess.Popen([sys.executable, "-u", "-c", RUN, preset, "--idle", str(IDLE_MIN)], cwd=REPO, stdout=f, stderr=subprocess.STDOUT,
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"}, creationflags=0x08000000 if common.WIN else 0)

    def up():
        if proc.poll() is not None:
            raise RuntimeError(f"{preset} ended with {proc.returncode}: {log()[-600:]}")
        return "takes its place" in log() or not out["replaces"]

    until("the old server's end", up, 60)
    until("the first answer", lambda: up() and start.running() == preset and answered(), 240)
    out["start_s"] = round(time.time() - t, 1)
    out["guard_on_after_s"] = until("the guard", lambda: log().count("SSD guard: on") >= 1, 60)
    out["loaded"], out["answer"] = free(), ask()
    asked = time.time()
    until("the unload", ssd_guard.asleep, 120)
    out["unload_after_s"] = round(time.time() - asked, 1)
    time.sleep(6)
    out["unloaded"] = free()
    until("the guard's note", lambda: log().count("the model is unloaded") >= 1, 20)
    for _ in range(3):
        models_polled()
        time.sleep(3)
    out["polls_keep_it_unloaded"] = ssd_guard.asleep()
    read0 = common.server_io()["read_bytes"]
    out["wake"] = ask()
    out["wake_read_gib"] = round((common.server_io()["read_bytes"] - read0) / 2**30, 1)
    out["reloaded"], out["answer_after"] = free(), ask()
    until("the guard after the second load", lambda: log().count("SSD guard: on") >= 2 or ssd_guard.asleep(), 60)
    if sleep_at_end:
        until("the second unload", ssd_guard.asleep, 120)
    out.update(guard_on=log().count("SSD guard: on"), guard_stopped="stopping the server" in log(), ends="unloaded" if ssd_guard.asleep() else "awake")
    say(json.dumps(out))
    return out, proc


def main():
    presets = sys.argv[1:] or ["muse", "minicpm", "bonsai"]
    first = start.PRESETS[presets[0]]
    if common.server_pids():
        common.die("a server of this repo is running")
    if not memcheck.check(first.ram_gib, first.vram_gib, 1, say):
        return 5
    results, procs, watch, bad = [], [], memcheck.Watch(log=say, server=False), None
    try:
        for i, preset in enumerate(presets):
            out, proc = one(preset, sleep_at_end=i % 2 == 1)
            results.append(out)
            procs.append(proc)
            if i:
                procs[i - 1].wait(30)
                results[i - 1]["exit_when_replaced"] = procs[i - 1].returncode
    except (TimeoutError, RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as e:
        bad = f"{type(e).__name__}: {e}"
        say("FAILED " + bad)
    finally:
        say("stop: " + subprocess.run([sys.executable, os.path.join("scripts", "start.py"), "--stop"], cwd=REPO, capture_output=True, text=True).stdout.strip())
        lowest = watch.end()
    time.sleep(5)
    for proc in procs:
        proc.wait(30)
    with open(os.path.join(HERE, f"live-test-{presets[0]}.json"), "w", encoding="utf-8") as f:
        json.dump({"time": time.strftime("%Y-%m-%d %H:%M", time.localtime(T0)), "idle_min": IDLE_MIN, "failed": bad, "lowest_free": lowest,
                   "left_running": common.server_pids(), "after": free(), "presets": results}, f, indent=1)
    say(f"lowest free {lowest}, left running {common.server_pids()}, {free()}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
