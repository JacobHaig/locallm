"""The newest versions, none of them reading the model from the SSD (the user, 2026-12-22: "all my benchmarks from now on never
use the SSD"). matrix.py keeps to that by itself: serve.py refuses a setup that would, and the SSD guard stops one that reads
past 256 MiB or makes the page file grow 256 MiB after loading. A stopped start has no result and is recorded as that.

  python scripts/awake.py python docs/benchmarks/2026-12-22-no-ssd/queue.py            # all of it, in this order
  python docs/benchmarks/2026-12-22-no-ssd/queue.py daily --dry-run                     # one part, printed only

versions The pinned versions against upstream, into the log. Newer ones are pinned and installed by hand first (AGENTS.md).
daily    `make daily`'s setup (Qwen4 STQ 2.5 v3, 256K context, n-gram table in RAM, vision off, --ram-reserve-mib 2048): Basalt
         v0.10.0 against main 807657b (2026-12-22 22:13 UTC, 51 commits after 431e079: a fix for drafting with offloaded experts,
         failed expert copies reported, prefill warm-up), three starts each, alternating. Six tasks, reasoning off and on;
         ~32K and ~135K-token reads. The prompt chunk is what `make daily` picks for the RAM available, 8K at most, the same for all.
margin   `daily` with its RAM copy of the experts capped a little over what a prompt chunk borrows (2.9 GiB at 8K, 1.9 at 4K; it takes 4.2
         and 3.4 by itself), v0.10.0, two starts. It leaves 1.3-1.5 GiB more free, so another program can take that much before Basalt refuses requests (it did on 2026-12-22 17:46). Main read
         a ~135K-token prompt in 8K chunks from a 2.75 GiB copy with nothing off the SSD (17:54).
think    The 3D game 20 times with reasoning on, its thinking saved: on this pack 15 of 58 games thought up to the 21,000-token limit,
         on NVFP4 5 of 60. Is that a loop or long thinking?
recall   60 records copied back out of a ~135K-token prompt, 10 runs, both versions: only v0.7.3 on another pack had this test at the
         user's prompt size (BIBLE B-355).
fulllen  Prompts of ~135K and ~245K tokens, close to the 256K window, with `margin`'s smaller RAM copies: a long conversation takes expert
         slots too, and past the copy those experts would come off the SSD.
loops    The 3D game 40 times, reasoning off, both versions: v0.10.0 did 40 without a loop on the NVFP4 pack only. On this pack all 40 are the
         same game, byte for byte (every expert is on the card, so temperature 0 repeats exactly): it tests one answer. The loop test
         that counts here is `evals`: 694 different answers at temperature 0, on both versions.
million  The same pack at 1M context: how long can a prompt get before its memory takes expert slots that have no copy in RAM (the guard
         stops it there)? ~135K, ~270K, ~410K and ~550K tokens. `fulllen` showed the mechanism: past ~135K tokens every further ~150
         tokens take a slot.
long400  A 400K window that stays off the SSD, if it holds: `million` read ~414K tokens in 68 s with nothing from it and was stopped at ~552K.
         Six tasks and long reads, two starts; recall at ~270K and ~385K tokens, 5 runs each. From 21 GiB available: the copy has to
         cover 1,352 slots for the chunk and ~2,000 for the conversation.
tight    `daily`'s pack with ~18.2 GiB of RAM available, what the user's own apps left at 21:23: there it doesn't start (818 copies for the
         1,352 slots of a 4K chunk). Does a smaller --ram-reserve-mib make room without paging?
small    The smaller models on main 807657b: Inkling 2 Mini, Muse Glimmer 1.5 STQ 2.5 and 3.0 (f4f4a07's results, BIBLE B-309).
llamacpp llama.cpp b13638, the newest, n-gram table in RAM and prompt cache off: two starts from 21.5 GiB available. b13633 made
         Windows page on 2026-12-22 16:38 while the user worked on the PC.
evals    All of HumanEval, MATH-500 and AIME 2025, reasoning off and on, v0.10.0 on `daily`'s setup: the pack had 50 problems each.
"""

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import common  # noqa: E402
import start  # noqa: E402

MAIN = "807657b"
TASKS = ["--workloads", "prose,code,struct,edit,game,agent"]
NONE = ["--workloads", "", "--no-prefill"]
SETUP = "--ram-reserve-mib 2048 --vision off"
MAX_VRAM_USED_MIB = 2000  # the desktop holds 1.0-1.7 GB; Orca's voice dictation holds 4.6 GB more once it was used (2026-12-22 17:08)
DRY = False


def say(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    if not DRY:
        with open(os.path.join(HERE, "queue.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")


def vram_free(hours=10):
    """Wait until other programs hold no more than MAX_VRAM_USED_MIB: with less of the card, experts go to RAM and then the SSD."""
    end, said = time.time() + hours * 3600, False
    while (used := common.gpu_total_mib() - common.gpu_free_mib()) > MAX_VRAM_USED_MIB:
        if time.time() > end:
            say(f"skipped: other programs still hold {used} MiB of VRAM after {hours} h")
            return False
        if not said:
            say(f"waiting: other programs hold {used} MiB of VRAM")
            said = True
        time.sleep(30)
    return True


def held():
    """Wait while a file named HOLD sits in this folder: another benchmark session has the PC (2026-12-22 17:50)."""
    said = False
    while os.path.exists(os.path.join(HERE, "HOLD")):
        if not said:
            say("holding: the PC is lent to another session")
            said = True
        time.sleep(30)


def away(minutes=5):
    """Wait until nobody has used the keyboard or mouse for `minutes`: the tests are for when the user is off the machine."""
    said = False
    while (common.input_idle_s() or 0) < minutes * 60 and common.WIN:
        if not said:
            say(f"waiting: the PC is in use (starts after {minutes} min without input)")
            said = True
        time.sleep(15)


def ram(gib, hours=10):
    """Wait until `gib` GiB of RAM is available: matrix.py's own wait gives up after an hour and starts anyway."""
    end, said = time.time() + hours * 3600, False
    while not DRY and common.ram_available_gib() < gib:
        if time.time() > end:
            say(f"skipped: under {gib} GiB of RAM available for {hours} h")
            return False
        if not said:
            say(f"waiting: {common.ram_available_gib()} GiB of RAM available, this needs {gib}")
            said = True
        time.sleep(30)
    return True


def have(key):
    """Whether this folder already holds a complete session of this config: a queue started again goes on where it was."""
    try:
        with open(os.path.join(HERE, "matrix.json"), encoding="utf-8") as f:
            entry = json.load(f)["results"].get(key)
    except OSError:
        return False
    last = entry["sessions"][-1] if entry else {}
    return "at_end" in last and not last.get("failed") and not entry.get("error")


def matrix(name, config, runtime, tag, engine_args, *args, gib=19, tries=3):
    """One matrix.py session into this folder, its console in console-<name>.log. True when it has a result. A run in which requests
    were refused (another program took RAM: exit 4) is made again, `tries` times in all; the last one stands as it is."""
    cmd = ["--configs", config, "--runtime", runtime, "--tag", tag, *([f"--engine-args={engine_args}"] if engine_args else []),
           *args, "--min-free-ram-gib", str(gib), "--max-wait-min", "60", "--merge", "--out", HERE]
    if have(config + tag):
        say(f"have {name}")
        return True
    if not DRY:
        away()
        held()  # last: a HOLD made while it waited for the user counts too
    if not DRY and not vram_free():
        return True  # nothing to try again with a smaller chunk
    say(f"start {name}: {config} {runtime} {engine_args} {' '.join(args)}; RAM available {common.ram_available_gib()} GiB")
    if DRY:
        return True
    with open(os.path.join(HERE, f"console-{name}.log"), "w", encoding="utf-8") as f:
        code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "matrix.py"), *cmd], cwd=REPO, stdout=f,
                               stderr=subprocess.STDOUT)
    say(f"exit {code} {name}" + {3: ": stopped by the SSD guard, no result", 4: ": incomplete"}.get(code, ""))
    if code == 4 and tries > 1:
        say(f"again {name}: some requests were refused; RAM available {common.ram_available_gib()} GiB")
        return matrix(name, config, runtime, tag, engine_args, *args, gib=gib, tries=tries - 1)
    return code != 3


def qwen(name, version, *args, config="stq25:long", extra="", gib=19):
    """`make daily`'s setup on this version, with the chunk picked once per step; a smaller one if the guard stops the start."""
    while not matrix(f"{name}-{version}", config, f"basalt-{version}", f"@{version}-{name}", f"{SETUP} --prefill {CHUNK[0]}{extra}", *args, gib=gib) \
            and CHUNK[0] > 2048:
        CHUNK[0] //= 2
        say(f"again with --prefill {CHUNK[0]}")


CHUNK = [8192]


def pick_chunk():
    CHUNK[0] = min(8192, start.chunks_for(common.ram_available_gib())[0])
    say(f"--prefill {CHUNK[0]} at {common.ram_available_gib()} GiB available")


def versions():
    out = subprocess.run([sys.executable, os.path.join("scripts", "pin.py"), "--list"], cwd=REPO, capture_output=True, text=True).stdout
    say("versions\n" + out)


def daily():
    for i in (2, 3, 4):  # 1 ran beside another benchmark session that took 2 GB of RAM: requests refused, reads missing
        for v in ("v0.10.0", MAIN):
            qwen(f"daily-{i}", v, *TASKS, "--prefill", "32768,131072")


def margin():
    for i in (1, 2):
        cap = {8192: 2.9, 4096: 1.9}.get(CHUNK[0], 1.4)
        qwen(f"margin{cap}-{i}", "v0.10.0", *TASKS, "--prefill", "32768,131072", extra=f" --resident-budget-gib {cap}")


def think():
    qwen("think", "v0.10.0", "--workloads", "game", "--runs", "20", "--reasoning", "on", "--no-prefill")


def recall():
    for v in ("v0.10.0", MAIN):
        qwen("recall", v, *NONE, "--longctx", "131072", "--prefill-runs", "10")


def fulllen():
    for name, flags in (("base", "--prefill 4096"), ("cap1.9", "--prefill 4096 --resident-budget-gib 1.9"),
                        ("8k-cap2.9", "--prefill 8192 --resident-budget-gib 2.9")):
        matrix(f"full-{name}", "stq25:long", "basalt-v0.10.0", f"@v0.10.0-full-{name}", f"{SETUP} {flags}", "--workloads", "",
               "--prefill", "131072,235000")


def loops():
    for v in ("v0.10.0", MAIN):
        qwen("loops", v, "--workloads", "game", "--runs", "40", "--reasoning", "off", "--no-prefill")


def million():
    qwen("million", "v0.10.0", "--workloads", "code", "--prefill", "131072,262144,393216,524288", config="stq25:max")


def long400():
    setup = f"{SETUP} --prefill 4096 --max-context 409600"
    for i in (1, 2):
        matrix(f"long400-{i}", "stq25:max", "basalt-v0.10.0", f"@v0.10.0-long400-{i}", setup, *TASKS, "--prefill", "131072,370000",
               gib=21)
    matrix("long400-recall", "stq25:max", "basalt-v0.10.0", "@v0.10.0-long400-recall", setup, *NONE, "--longctx", "262144,370000",
           "--prefill-runs", "5", gib=21)


def small():
    for c, gib in (("inkling", 17), ("muse25", 12), ("muse3", 12)):  # the Muse packs sit on the card whole
        matrix(f"small-{c}", f"{c}:long", f"basalt-{MAIN}", f"@{MAIN}", "", *TASKS, "--prefill", "32768,131072",
               "--evals", "math500,humaneval", "--eval-limit", "50", gib=gib)


def llamacpp():
    for i in (1, 2):
        matrix(f"llamacpp-{i}", "llamacpp:h2h", "llamacpp-b13638", f"@b13638-{i}", "-fitt 2048", *TASKS, "--prefill", "32768,61000",
               gib=21.5)


def tight():
    for name, flags in (("4k-r1024", "--ram-reserve-mib 1024 --prefill 4096"), ("2k-r1536", "--ram-reserve-mib 1536 --prefill 2048")):
        if ram(17.8):
            hold = ["--hold-ram-avail-gib", "18.2"] if common.ram_available_gib() > 18.7 else []
            matrix(f"tight-{name}", "stq25:long", "basalt-v0.10.0", f"@v0.10.0-tight-{name}", f"{flags} --vision off", *TASKS,
                   "--prefill", "32768,131072", *hold, gib=17.8)


def evals():
    for name, v, more in (("evals", "v0.10.0", []), ("evals-off", MAIN, ["--reasoning", "off"])):
        if ram(19.5):
            pick_chunk()
            qwen(name, v, *NONE, "--evals", "humaneval,math500,aime25", *more)


STEPS = {f.__name__: f for f in (versions, daily, margin, think, recall, fulllen, loops, million, long400, tight, small, llamacpp, evals)}

if __name__ == "__main__":
    DRY = "--dry-run" in sys.argv
    if not DRY:
        held()
        away()
        vram_free()
    pick_chunk()
    for n in [a for a in sys.argv[1:] if a != "--dry-run"] or list(STEPS):
        say(f"== {n}")
        STEPS[n]()
    say("== done")
