"""Basalt v0.11.0 (released 2026-12-22 22:42 local) against v0.10.0 on `make daily`'s setup, then what was left of the 2026-12-22 queue on
the newest versions. Nothing here reads the model from the SSD: matrix.py refuses or stops a setup that would, and a stopped start has no result.

  python scripts/awake.py python docs/benchmarks/2026-12-23-basalt-011/queue.py           # everything, as memory allows
  python docs/benchmarks/2026-12-23-basalt-011/queue.py daily evals --dry-run              # some groups, printed only

The PC is in daily use, so a job starts only when no server of this repo runs, nobody has touched the keyboard or mouse for 5 minutes, other
programs hold no more than 2,000 MiB of VRAM, and the job's own RAM need is met. The first unfinished job that fits the RAM available runs next, so
a smaller model can go ahead of a job that waits for memory. A file named HOLD in this folder pauses the queue after the job in progress. Started
again, it goes on where it was.

daily    v0.11.0 against v0.10.0, three alternating starts each: six tasks, reasoning off and on, ~32K and ~135K-token reads, 4K chunks.
evals    All of HumanEval, MATH-500 and AIME 2025: v0.11.0 off and on, v0.10.0 off. Right answers, and 694 different texts as a loop test.
         AIME with reasoning on twice more: the first run got 24 of 30 against 27-29 on NVFP4.
recall   60 records copied back out of ~135K tokens on v0.11.0, 10 runs (v0.10.0: 96.7%, BIBLE B-365).
spec32   v0.11.0's wider verification (`--spec 32`, for repeating text), three starts.
tight    ~18.2 GiB of RAM available, what the user's apps left on 2026-12-22 21:23, when `daily` didn't start (B-370): v0.11.0 as it is, with a
         1,024 MiB reserve, and with 2K chunks and 1,536 or 1,024 MiB. The last one passed; `floor` is the same at 17.7 GiB.
long360  A 360K-token window: v0.10.0 read ~414K tokens in 68 s with nothing off the SSD at 21.4 GiB available (B-368). This desktop has ~20 GiB with
         the user's apps open, so 360K with a 1,024 MiB reserve (the guard's estimate there: ~390K). Six tasks, long reads, recall at ~270K and ~345K.
small    Inkling 2 Mini, Muse Glimmer 1.5 STQ 2.5 and 3.0 on v0.11.0 (f4f4a07's results: B-309).
llamacpp llama.cpp b13649, table in RAM, prompt cache off, two starts (b13642 until 05:48, when b13649 was out and it hadn't run).
card10   A model for the cards Basalt doesn't run on (RTX 20-40), sized for a 10 GB one: Inkling 2 Mini on llama.cpp b13649, 64K, UD-IQ4_XS and
         ISTA's smaller IQ3_S, with llama.cpp's expert cache (serve.py's settings, from card10-probe/). --fit is told to leave 7,270 MiB of this
         card, so the server takes ~8 GiB. `card10-ram` keeps no second copy of the experts in RAM, for a PC with 16 GB. `card16`: IQ3_S with the
         whole card, and the first 50 problems of MATH-500 and HumanEval. One start each, two runs a task: this is slow work.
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

NEW, OLD = "v0.11.0", "v0.10.0"
TASKS = ["--workloads", "prose,code,struct,edit,game,agent"]
NONE = ["--workloads", "", "--no-prefill"]
ALL_EVALS = [*NONE, "--evals", "humaneval,math500,aime25"]
READS = ["--prefill", "32768,131072"]
SETUP = "--ram-reserve-mib 2048 --vision off --prefill 4096"
LONG360 = "--ram-reserve-mib 1024 --vision off --prefill 4096 --max-context 368640"
MAX_VRAM_USED_MIB, IDLE_MIN = 2000, 5


def job(group, name, gib, config, version, engine_args, *args):
    return {"group": group, "name": name, "gib": gib, "config": config, "tag": f"@{name}", "engine_args": engine_args, "args": list(args),
            "runtime": f"llamacpp-{version}" if version.startswith("b") else f"basalt-{version}"}


def hold(gib):
    return ["--hold-ram-avail-gib", str(gib)]


JOBS = [
    *(job("daily", f"{v}-daily-{i}", 19.5, "stq25:long", v, SETUP, *TASKS, *READS) for i in (1, 2, 3) for v in (NEW, OLD)),
    job("evals", f"{NEW}-evals-off", 19.5, "stq25:long", NEW, SETUP, *ALL_EVALS, "--reasoning", "off"),
    job("evals", f"{OLD}-evals-off", 19.5, "stq25:long", OLD, SETUP, *ALL_EVALS, "--reasoning", "off"),
    job("evals", f"{NEW}-evals-on", 19.5, "stq25:long", NEW, SETUP, *ALL_EVALS, "--reasoning", "on"),
    *(job("evals", f"{NEW}-aime-on-{i}", 19.5, "stq25:long", NEW, SETUP, *NONE, "--evals", "aime25", "--reasoning", "on") for i in (2, 3)),
    job("recall", f"{NEW}-recall", 19.5, "stq25:long", NEW, SETUP, *NONE, "--longctx", "131072", "--prefill-runs", "10"),
    *(job("spec32", f"{NEW}-spec32{i}", 19.5, "stq25:long", NEW, SETUP + " --spec 32", *TASKS, *READS) for i in ("", "-2", "-3")),
    *(job("tight", f"{NEW}-tight-{name}", 18.4, "stq25:long", NEW, f"--vision off {flags}", *TASKS, *READS, *hold(18.2))
      for name, flags in (("4k", "--ram-reserve-mib 2048 --prefill 4096"), ("4k-r1024", "--ram-reserve-mib 1024 --prefill 4096"),
                          ("2k-r1536", "--ram-reserve-mib 1536 --prefill 2048"), ("2k-r1024", "--ram-reserve-mib 1024 --prefill 2048"))),
    job("floor", f"{NEW}-floor-17.7", 17.9, "stq25:long", NEW, "--vision off --ram-reserve-mib 1024 --prefill 2048", *TASKS, *READS, *hold(17.7)),
    *(job("long360", f"{NEW}-long360-{i}", 19.8, "stq25:max", NEW, LONG360, *TASKS, "--prefill", "131072,330000") for i in (1, 2)),
    job("long360", f"{NEW}-long360-recall", 19.8, "stq25:max", NEW, LONG360, *NONE, "--longctx", "262144,330000", "--prefill-runs", "5"),
    *(job("small", f"{NEW}-{c}", gib, f"{c}:long", NEW, "", *TASKS, *READS, "--evals", "math500,humaneval", "--eval-limit", "50")
      for c, gib in (("inkling", 17), ("muse25", 12), ("muse3", 12))),  # the Muse packs sit on the card whole
    *(job("card10", f"b13649-{name}", 15, f"{config}:64k", "b13649", flags, *TASKS, "--runs", "2", "--prefill", "32768,60000", *extra)
      for name, config, flags, extra in (
          ("card10", "inkling-gguf", "-fitt 7270", ()), ("card10-iq3", "inkling-gguf3", "-fitt 7270", ()),
          ("card10-ram", "inkling-gguf3", "-fitt 7270 --moe-cache-mib 0", ()),
          ("card16-iq3", "inkling-gguf3", "-fitt 1536", ("--evals", "math500,humaneval", "--eval-limit", "50")))),
    *(job("llamacpp", f"b13649-{i}", 21.5, "llamacpp:h2h", "b13649", "-fitt 2048", *TASKS, "--prefill", "32768,61000") for i in (1, 2)),
]


def say(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(os.path.join(HERE, "queue.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def have(j):
    """Whether this folder already holds a complete session of this job, or one the SSD guard stopped (that is its result)."""
    try:
        with open(os.path.join(HERE, "matrix.json"), encoding="utf-8") as f:
            entry = json.load(f)["results"].get(j["config"] + j["tag"])
    except OSError:
        return False
    last = entry["sessions"][-1] if entry else {}
    return bool(last.get("ssd_guard")) or ("at_end" in last and not last.get("failed") and not entry.get("error"))


def blocked():
    """Why nothing may start now, or ""."""
    if os.path.exists(os.path.join(HERE, "HOLD")):
        return "HOLD: the PC is lent out"
    if common.server_pids():
        return "a server of this repo is running"
    if common.WIN and common.input_idle_s() < IDLE_MIN * 60:
        return "the PC is in use"
    if common.gpu_total_mib() - common.gpu_free_mib() > MAX_VRAM_USED_MIB:
        return f"other programs hold more than {MAX_VRAM_USED_MIB} MiB of VRAM"
    return ""


def run(j):
    cmd = ["--configs", j["config"], "--runtime", j["runtime"], "--tag", j["tag"], f"--engine-args={j['engine_args']}", *j["args"],
           "--min-free-ram-gib", "0", "--merge", "--out", HERE]
    say(f"start {j['name']}: {j['config']} {j['runtime']} {j['engine_args']} {' '.join(j['args'])}; RAM available {common.ram_available_gib()} GiB")
    with open(os.path.join(HERE, f"console-{j['name']}.log"), "w", encoding="utf-8") as f:
        code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "matrix.py"), *cmd], cwd=REPO, stdout=f, stderr=subprocess.STDOUT)
    say(f"exit {code} {j['name']}" + {3: ": stopped by the SSD guard, no result", 4: ": incomplete"}.get(code, ""))
    return code


def main(groups, dry):
    todo = [j for j in JOBS if (not groups or j["group"] in groups) and not have(j)]
    if dry:
        for j in todo:
            print(f"{j['name']:<26} from {j['gib']} GiB  {j['config']} {j['runtime']} {j['engine_args']} {' '.join(j['args'])}")
        return
    tries, said = {}, None
    while todo:
        ram = common.ram_available_gib()
        j = next((j for j in todo if j["gib"] <= ram), None)
        why = blocked() or ("" if j else f"every job left needs more RAM than is available (the smallest {min(j['gib'] for j in todo)} GiB)")
        if why:
            if why != said:
                say(f"waiting: {why}; {ram} GiB of RAM available, {len(todo)} jobs left")
                said = why
            time.sleep(15)
            continue
        said = None
        tries[j["name"]] = tries.get(j["name"], 0) + 1
        if run(j) in (0, 3) or tries[j["name"]] == 3:  # 4, or a crash: made again, three times in all
            todo.remove(j)
        elif len(todo) > 1:
            todo.append(todo.pop(todo.index(j)))  # after the others
    say("== done")


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if a != "--dry-run"], "--dry-run" in sys.argv)
