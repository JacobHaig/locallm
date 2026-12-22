"""Basalt main 431e079 (2026-12-22) against v0.10.0, and llama.cpp b13633 against b13569 (2026-12-22). Each step waits for
free RAM before every start, keeps the PC awake, and needs the GPU to itself. Every session records its average write /
total tok/s over the six tasks (reasoning off and on) and what it read from files per generated token (the no-SSD verdict).

  python scripts/awake.py python docs/benchmarks/2026-12-22-basalt-main/queue.py            # all of it, in this order
  python docs/benchmarks/2026-12-22-basalt-main/queue.py strict --dry-run                     # one part, printed only

build    Basalt main at the pinned commit (config/pins.json "basalt-src", 431e079), Qwen4 only. 488 commits since
         2026-12-20 03:00 UTC (584 since v0.10.0), among them NVFP4 decode kernels (paired gate/up tiles, bulk TMA tiles,
         direct-decode verify attention), DFlash2 drafting (a captured batch graph reused for one request on WDDM, #2322;
         32 verifier rows), finer CPU pool tasks for STQ experts (#3477) and a double-buffered NVFP4 prefill expert batch.
         CPU-heavy for minutes, so it runs before the benchmarks.
strict   `make strict`'s setup (STQ 2.5 v3, the n-gram table in RAM, vision off, --ram-reserve-mib 2048) with its 4K prompt
         chunk (its pick below 21.5 GiB available): main against v0.10.0, two starts each, alternating; the six tasks off
         and on, 32K / 131K reads; MATH-500 and HumanEval (50 each) on the first start of each.
daily    `make daily`'s setup (NVFP4, --ram-reserve-mib 2048, the table read from the SSD as v0.10.0 does by default), the
         same runs.
llamacpp llama.cpp b13633 against b13569 with the n-gram table held in RAM and its prompt cache off (the GGUF setup that
         passes the no-SSD check from 21.5 GiB available, BIBLE B-342), RAM held at 21.5 GiB available as there. Since
         b13569: redundant DFlash2 copies removed (#35371), grouped CUDA mat-vecs (#34307), BF16 gated-delta-net decode
         fusions (#34787). Skipped unless 21.5 GiB is available within an hour: below that it pages (B-342).
million  v0.10.0 against v0.8.0 on `make million`'s setup (NVFP4, 1M context), one start each: the code task, ~140K / 556K /
         1M-token reads, and 60 records copied back out of a ~556K-token prompt. `million` is the last preset on v0.8.0,
         only because v0.10.0 hasn't run at 1M here; if it holds up, v0.8.0 can be removed (the user, 2026-12-22).
pin      In both `daily` starts v0.10.0's RAM copy of the experts came to 11.82 GiB, over what the driver lets it page-lock
         (15.10 GiB budget - 2.37 used - 1.00 reserve = 11.73), so it stayed pageable and main's (11.6) didn't. A larger
         --ram-reserve-mib makes the copy smaller: v0.10.0 with 2304, 2048 (the preset's) and 2304 again, the six tasks
         and reads. Does it page-lock, and what does that buy on the release?
budget   `--resident-budget-gib N` caps Basalt's RAM copy and leaves the guard at --ram-reserve-mib 2048 (which `pin` couldn't: 2304
         kept the whole 11.82 GiB copy). v0.10.0 on `daily`'s setup capped at 11.5 GiB, two starts: does it page-lock, and what is
         that worth? Then on `million`'s capped at 10: in `million` v0.10.0 filled 13.0 GiB (v0.8.0 7.2), and the guard refused its
         1M-token prompt with 1.6 GiB free, where v0.8.0 finished at 11,488 read tok/s. The first capped start (15:58) ran
         when everything from 15:47 on was slow, cause unknown, so capped and uncapped starts alternate.
cap      The cap on `daily` before it goes into the preset: two more alternating pairs, then a pair with RAM held at 17 GiB
         available, where Basalt's own copy may already be smaller than the cap. Does it still start, page-lock and keep
         every expert off the SSD?
recall   60 records copied back out of ~135K and ~556K-token prompts, 8 runs each, v0.10.0 against v0.7.3. On 2026-12-22 v0.8.0
         and v0.10.0 lost whole blocks of 20 records at ~556K in 5 of 6 runs (v0.7.3: 14 of 28), and no version after
         v0.7.3 had this test at ~135K, the user's prompt size. Before v0.7.3 is removed.
loops    Main's 3D game 40 times on `daily`'s setup, reasoning off, as v0.10.0 ran on 2026-12-21 (0 of 40 looped): in main's first
         `daily` start one game of three repeated three lines 268 times, to the 16,384-token limit.
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import common  # noqa: E402

MAIN = "431e079"
TASKS = ["--workloads", "prose,code,struct,edit,game,agent"]
READS = ["--prefill", "32768,131072"]
QUICK = ["--evals", "math500,humaneval", "--eval-limit", "50"]
SAFE = "--ram-reserve-mib 2048"
STRICT = f"{SAFE} --ple-io ram --vision off --prefill 4096"
DRY = False


def say(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    if not DRY:
        with open(os.path.join(HERE, "queue.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")


def matrix(console, config, version, tag, engine_args, *args, gib=16, wait=60, runtime=None):
    """One matrix.py session into this folder, its console in console-<name>.log; returns its exit code."""
    cmd = ["--configs", config, "--runtime", runtime or f"basalt-{version}", "--tag", f"@{version}{tag}",
           *([f"--engine-args={engine_args}"] if engine_args else []), *args,
           "--min-free-ram-gib", str(gib), "--max-wait-min", str(wait), "--merge", "--out", HERE]
    say(f"start matrix.py {' '.join(cmd)}; RAM available {common.ram_available_gib()} GiB")
    if DRY:
        return 0
    with open(os.path.join(HERE, f"console-{console}.log"), "w", encoding="utf-8") as f:
        code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "matrix.py"), *cmd], cwd=REPO, stdout=f,
                               stderr=subprocess.STDOUT)
    say(f"exit {code}")
    return code


def build():
    say(f"start build_basalt.py (pinned commit {MAIN}, qwen4exp)")
    if DRY:
        return
    with open(os.path.join(HERE, "build-main.log"), "w", encoding="utf-8") as f:
        code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "build_basalt.py")], cwd=REPO, stdout=f,
                               stderr=subprocess.STDOUT)
    say(f"exit {code}")
    if code:
        sys.exit("the build failed: the A/B steps need it")


def ab(name, config, engine_args, gib):
    for i in (1, 2):
        for v in (MAIN, "v0.10.0"):
            matrix(f"{name}-{v}-{i}", config, v, f"-{name}-{i}", engine_args, *TASKS, *READS, *(QUICK if i == 1 else []),
                   gib=gib)


def strict():
    ab("strict", "stq25:long", STRICT, 19)


def daily():
    ab("daily", "nvfp4:long", SAFE, 16)


def llamacpp():
    deadline = time.time() + 3600
    while not DRY and common.ram_available_gib() < 21.5 and time.time() < deadline:
        time.sleep(60)
    if not DRY and common.ram_available_gib() < 21.5:
        return say(f"llamacpp skipped: {common.ram_available_gib()} GiB available after an hour, below 21.5")
    for i in (1, 2):
        for b in ("b13633", "b13569"):
            matrix(f"llamacpp-{b}-{i}", "llamacpp:h2h", b, f"-lazyoff-cr0-ram21-{i}", "-fitt 2048 --lazy-mode off --cache-ram 0",
                   *TASKS, "--prefill", "32768,61000", "--hold-ram-avail-gib", "21.5", "--hold-any-engine", gib=21.5,
                   runtime=f"llamacpp-{b}")


def million():
    for v in ("v0.10.0", "v0.8.0"):
        matrix(f"million-{v}", "nvfp4:max", v, "-million", f"{SAFE} --conversation-cache-min-free-mib 8192",
               "--workloads", "code", "--prefill", "131072,524288,950000", "--longctx", "524288", gib=19)


def pin():
    for i, reserve in ((1, 2304), (3, 2048), (2, 2304)):  # 2048's starts 1 and 2 are `daily`'s
        matrix(f"pin-{reserve}-{i}", "nvfp4:long", "v0.10.0", f"-reserve{reserve}-{i}", f"--ram-reserve-mib {reserve}", *TASKS,
               *READS, gib=20)


def budget():
    for i, cap in ((3, ""), (2, " --resident-budget-gib 11.5"), (4, ""), (3, " --resident-budget-gib 11.5")):
        name = f"budget11.5-{i}" if cap else f"reserve2048-{i + 1}"
        matrix(name, "nvfp4:long", "v0.10.0", f"-{name}", SAFE + cap, *TASKS, *READS, gib=20)
    for tag, cap in (("-million-budget10", " --resident-budget-gib 10"), ("-million-2", "")):
        matrix(f"budget{tag}", "nvfp4:max", "v0.10.0", tag, f"{SAFE}{cap} --conversation-cache-min-free-mib 8192",
               "--workloads", "code", "--prefill", "131072,524288,950000", "--longctx", "524288", gib=19)


def cap():
    for i in (1, 2):
        for name, flag in (("nocap", ""), ("cap", " --resident-budget-gib 11.5")):
            matrix(f"{name}-{i}", "nvfp4:long", "v0.10.0", f"-{name}-{i}", SAFE + flag, *TASKS, *READS, gib=20)
    for name, flag in (("nocap", ""), ("cap", " --resident-budget-gib 11.5")):
        matrix(f"{name}-ram17", "nvfp4:long", "v0.10.0", f"-{name}-ram17", SAFE + flag, *TASKS, *READS,
               "--hold-ram-avail-gib", "17", "--hold-any-engine", gib=17)


def recall():
    for v, runtime in (("v0.10.0", None), ("v0.7.3", "basalt")):
        matrix(f"recall-{v}", "nvfp4:max", v, "-recall", f"{SAFE} --conversation-cache-min-free-mib 8192", "--workloads", "",
               "--no-prefill", "--longctx", "131072,524288", "--prefill-runs", "8", gib=19, runtime=runtime)


def loops():
    matrix(f"loops-{MAIN}", "nvfp4:long", MAIN, "-loops", SAFE, "--workloads", "game", "--runs", "40", "--reasoning", "off",
           "--no-prefill")


STEPS = {"build": build, "strict": strict, "daily": daily, "llamacpp": llamacpp, "million": million, "loops": loops, "pin": pin, "budget": budget,
         "cap": cap, "recall": recall}

if __name__ == "__main__":
    DRY = "--dry-run" in sys.argv
    names = [a for a in sys.argv[1:] if a != "--dry-run"] or list(STEPS)
    if unknown := [n for n in names if n not in STEPS]:
        sys.exit(f"unknown: {', '.join(unknown)}; choose from {', '.join(STEPS)}\n\n{__doc__}")
    for n in names:
        say(f"== {n}")
        STEPS[n]()
    say("== done")
