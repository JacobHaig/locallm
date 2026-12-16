"""The benchmarks left when the queues were stopped on 2026-12-15 20:30, in order of value. Nothing here has run yet.
It keeps the PC awake, waits for enough free RAM before every start, and needs the GPU to itself for some hours.

  make queue                        # all of it
  make queue ONLY=queue-6           # one part (or several: ONLY="queue-6 queue-8")
  make queue ONLY="queue-6 --dry-run"

queue-6  Is Basalt v0.8.0 ready to be serve.py's default? (a) The 3D game 40 times, reasoning off: its first run looped to
         the 16,384-token limit in 1 of 3 (v0.7.3: 1 of 234). (b) Two more starts of each version, alternating, on `long`:
         workloads, 32K / 131K reads (the first pair ran in queue-4). (c) The accuracy sets v0.7.3 was scored on
         (HumanEval, MATH-500, AIME 2025), reasoning off and on. (d) `mtp` mode on both.
queue-7  Does v0.8.0 still need serve.py's larger --ram-reserve-mib above 19.6 GiB available? The rule keeps the RAM copy of
         the experts pinned (v0.7.3: writing +4.5-8.5%), but it is also the RAM guard: on 2026-12-15 19:00 v0.7.3 ran with
         5120 MiB, other programs took ~4 GB, and requests were refused with 2-3 GB free. v0.8.0 sizes its page-locked copy
         itself (45% roof). Alternating starts, gate 20.5 GiB so the rule applies.
queue-8  The agent task with a ~135K-token codebase again on v0.7.3 and v0.8.0, alternating, two starts each. v0.7.3's run
         in queue-4 started while other programs took RAM: 6.5 GiB of experts went to the SSD and the RAM guard refused
         requests, so it doesn't count.
queue-5  Strata's Compact build, the one its setup recommends for this PC (downloads 15.3 GB): the same tests as Strata
         Balanced and Basalt in queue-4.
gguf     The four GGUF engines again on driver 617.24, llama.cpp with 2 GiB of VRAM left by --fit.
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import awake  # noqa: E402
import common  # noqa: E402

BENCH = os.path.dirname(HERE)
BASALT, GGUF = os.path.join(BENCH, "2026-12-15-basalt-080"), os.path.join(BENCH, "2026-12-15-gguf-rerun")
TASKS = ["--workloads", "prose,code,struct,edit,game,agent"]
V8 = ["--runtime", "basalt-v0.8.0"]
DRY = False


def say(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    if not DRY:
        with open(os.path.join(HERE, "queue.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")


def script(console, name, *args):
    """Run one of scripts/*.py with its output in a file; returns its exit code."""
    say(f"start {name} {' '.join(args)}; RAM available {common.ram_available_gib()} GiB")
    if DRY:
        return 0
    os.makedirs(os.path.dirname(console), exist_ok=True)
    with open(console, "w", encoding="utf-8") as f:
        code = subprocess.call([sys.executable, "-u", os.path.join("scripts", name), *args], cwd=REPO, stdout=f,
                               stderr=subprocess.STDOUT)
    say(f"exit {code}")
    return code


def matrix(out, console, config, tag, gib, wait, *args):
    script(os.path.join(out, f"console-{console}.log"), "matrix.py", "--configs", config, *(["--tag", tag] if tag else []),
           *args, "--min-free-ram-gib", str(gib), "--max-wait-min", str(wait), "--merge", "--out", out)


def runtime(version):
    return V8 if version == "v0.8.0" else []


def queue_6():
    def run(version, config, tag, *args):
        matrix(BASALT, f"{config.replace(':', '-')}-{version}{tag}", config, f"@{version}{tag}", 16, 60, *runtime(version), *args)
    run("v0.8.0", "nvfp4:long", "-loops", "--workloads", "game", "--runs", "40", "--reasoning", "off", "--no-prefill")
    for i in (2, 3):
        for v in ("v0.7.3", "v0.8.0"):
            run(v, "nvfp4:long", f"-{i}", *TASKS, "--prefill", "32768,131072")
    run("v0.8.0", "nvfp4:long", "-evals", "--workloads=", "--evals", "humaneval,math500,aime25", "--no-prefill")
    for v in ("v0.8.0", "v0.7.3"):
        run(v, "nvfp4:mtp", "", *TASKS, "--evals", "math500", "--eval-limit", "50")


def queue_7():
    for i in (1, 2):
        for name, extra in (("rule", []), ("res2048", ["--engine-args=--ram-reserve-mib 2048"])):
            matrix(BASALT, f"v0.8.0-{name}-{i}", "nvfp4:long", f"@v0.8.0-{name}-{i}", 20.5, 45, *V8, *extra,
                   "--reasoning", "off", *TASKS, "--prefill", "32768,131072")


def queue_8():
    for i in (2, 3):
        for v in ("v0.7.3", "v0.8.0"):
            matrix(HERE, f"basalt-{v}-agent135k-{i}", "nvfp4:long", f"@{v}-agent135k-{i}", 18, 45, *runtime(v),
                   "--workloads", "agent", "--agent-context", "135000", "--no-prefill")


def queue_5():
    if script(os.path.join(HERE, "strata-compact-download.log"), "install.py", "--stack", "strata", "--model",
              "strata-compact-v3"):
        return
    for mode in ("long", "fast"):
        script(os.path.join(HERE, f"strata-setup-compact-{mode}.log"), "strata_setup.py", "--build", "compact", "--mode", mode)
    evals = [*TASKS, "--evals", "math500", "--eval-limit", "50"]
    for console, config, tag, gib, args in (
            ("strata-compact-v0.2.32", "strata-compact:long", "@v0.2.32", 16, evals),
            ("strata-compact-v0.2.32-agent135k", "strata-compact:long", "@v0.2.32-agent135k", 16,
             ["--workloads", "agent", "--agent-context", "135000", "--no-prefill"]),
            ("strata-compact-v0.2.32-64k", "strata-compact:fast", "@v0.2.32", 15, evals)):
        matrix(HERE, console, config, tag, gib, 60, "--runtime", "strata", *args)


def gguf():
    for engine in ("betelgeuse", "l0xre", "rstrata", "llamacpp"):
        matrix(GGUF, engine, f"{engine}:h2h", "", 14, 60, *(["--engine-args=-fitt 2048"] if engine == "llamacpp" else []),
               *TASKS, "--evals", "math500", "--eval-limit", "50")


STEPS = {"queue-6": queue_6, "queue-7": queue_7, "queue-8": queue_8, "queue-5": queue_5, "gguf": gguf}

if __name__ == "__main__":
    DRY = "--dry-run" in sys.argv
    names = [a for a in sys.argv[1:] if a != "--dry-run"] or list(STEPS)
    if unknown := [n for n in names if n not in STEPS]:
        sys.exit(f"unknown: {', '.join(unknown)}; choose from {', '.join(STEPS)}\n\n{__doc__}")
    with awake.keep_awake("locallm benchmark queue"):
        for n in names:
            say(f"{n} start")
            STEPS[n]()
            say(f"{n} done")
