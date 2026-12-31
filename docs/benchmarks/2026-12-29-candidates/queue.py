"""What is left of the candidates of 2026-12-29 (BIBLE B-453, B-459): only those that could beat what is in use, a short check first.

check     a few minutes each: does it start, the card it takes, write tok/s over the six usual tasks (one answer each, reasoning off), one 32K-token read
switch    2026-12-31: what Qwen4 has to pass on v0.12.0 before `daily` and `long` move
v012      2026-12-31, after both checks passed: Muse and Qwen4 on Basalt v0.12.0 against v0.11.0, the version in use
muse      the longer test, only if its check passes: on Nest-LLM at most 12.0 GiB of the card with a 40K window (12.6 on Basalt v0.11.0, computed) and at least 295 write tok/s (310);
          on Basalt v0.12.0 at least 5% faster writing or 20% faster reading than v0.11.0

Done on 2026-12-31: check and v012 (BIBLE B-463 to B-465). Nest-LLM passed its check and is not adopted, so the group muse stays unrun.
Dropped on paper, the jobs are in the git history: Swift-Qwen4 (off the SSD it needs 20.6 GiB of free RAM, more than this PC has beside the user's programs),
Cascade 3 (2 bits, takes as much of the card as Muse, posted speeds below Muse's, weaker than Qwen4 in NVIDIA's own table) and llama.cpp b13805.
Done and dropped on 2026-12-29 at 18:11: Neutrino-2, fast and small, with programs that don't start (BIBLE B-460). Its check is in the git history; the four programs with
thinking on ran with --workloads game,agent,tetris,kanban --reasoning on --runs 1 --max-tokens 8960 --thinking-fields {"thinking_budget": 8192, "reasoning_effort": "high"}.

  python docs/benchmarks/2026-12-29-candidates/queue.py [group or job ...] [--dry-run] [--until HH:MM]
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
from jobs import job, main  # noqa: E402

NEST, BASALT, IN_USE = "nest-62af63b", "basalt-v0.12.0", "basalt-v0.11.0"
TASKS = "prose,code,struct,edit,game,agent,tetris,kanban,api,bugfix"
DAILY = "--vision off --ram-reserve-mib 1024 --prefill 2048"
MUSE = "--kv int8 --vram-reserve-mib 700 --max-context"
SMALL_DRAFTER = {"BASALT_MUSEGLIMMER_DFLASH_QUANT": "nvfp25_mix", "BASALT_MUSEGLIMMER_DFLASH_GRAPH": "1", "BASALT_MUSEGLIMMER_VERIFY_ROWS": "64", "BASALT_CAND_SMEM": "1"}


def run(group, name, config, runtime, flags, ram, vram, *args, env=None):
    return job(group, name, ram, vram, "matrix.py", "--configs", config, "--runtime", runtime, "--tag", f"@{name}", f"--engine-args={flags}", "--merge", *args, env=env)


def off(group, name, config, runtime, flags, ram, vram, reads="32768,60000", env=None):
    return run(group, f"{name}-off", config, runtime, flags, ram, vram, "--workloads", TASKS, "--reasoning", "off", "--runs", 2, "--prefill", reads, env=env)


def on8k(group, name, config, runtime, flags, ram, vram, *args, env=None):
    return run(group, f"{name}-8k", config, runtime, flags, ram, vram, "--workloads", TASKS, "--reasoning", "on", "--runs", 2, "--no-prefill", "--max-tokens", 8192 + 768, *args, env=env)


def check(name, config, runtime, flags, ram, vram, env=None):
    return run("check", f"{name}-check", config, runtime, flags, ram, vram, "--workloads", "prose,code,struct,edit,game,agent", "--reasoning", "off", "--runs", 1,
               "--prefill", 32768, env=env)


JOBS = [
    check("nest-muse", "muse25:long", NEST, f"{MUSE} 40960", 7.5, 13.0, env=SMALL_DRAFTER),
    check("v012-muse", "muse25:long", BASALT, f"{MUSE} 40960", 7.5, 13.9),
    check("v011-muse", "muse25:long", IN_USE, f"{MUSE} 40960", 7.5, 13.9),   # the version in use, for the comparison (2026-12-31)
    # Muse on v0.12.0 with the settings of @muse (2026-12-25-small-models) and @muse-8k-release (2026-12-26-same-reasoning), both on v0.11.0: 132K window
    off("v012", "v012-muse", "muse25:long", BASALT, "", 7.5, 14.0, reads="32768,120000"),
    on8k("v012", "v012-muse", "muse25:long", BASALT, "--answer-room 0 --reasoning-wrap-up bare --reasoning-budget-tokens 8192", 7.5, 14.3),
    # Qwen4 on both versions, one after the other: the stored runs of v0.11.0 are from before Windows build 26300
    *(run("v012", f"{v}-daily", "stq25:long", r, DAILY, 18.2, 13.7, "--workloads", TASKS, "--runs", 1,
          "--prefill", "32768,120000") for v, r in (("v012", BASALT), ("v011", IN_USE))),
    # Before `daily` and `long` move to v0.12.0 (the user, 2026-12-31). Bars, set before the run: the 694 problems no worse than v0.11.0 (148 of 164, 462 of 500, 16 of 30) beyond
    # chance, problem by problem (sign test p >= 0.05 for each set and for all); recall at ~135K tokens in the range of the versions before (96 to 97% on average, 1 run in 10 loses the
    # middle block); `long` off the SSD, ~346K tokens read in about the 54 s of v0.11.0 and written back at about its 679 write tok/s (its recall there: 76%, 3 of 5 runs)
    run("switch", "v012-evals-off", "stq25:long", BASALT, DAILY, 18.2, 13.7, "--workloads", "", "--no-prefill", "--evals", "humaneval,math500,aime25", "--reasoning", "off"),
    run("switch", "v012-recall", "stq25:long", BASALT, DAILY, 18.2, 13.7, "--workloads", "", "--no-prefill", "--longctx", "131072", "--prefill-runs", 6, "--reasoning", "off"),
    run("switch", "v012-long360", "stq25:max", BASALT, "--ram-reserve-mib 1024 --vision off --prefill 4096 --max-context 368640", 19.5, 13.7, "--workloads", "", "--no-prefill",
        "--longctx", "330000", "--prefill-runs", 4, "--reasoning", "off"),
    off("muse", "nest-muse", "muse25:long", NEST, f"{MUSE} 65536", 7.5, 13.2, env=SMALL_DRAFTER),
    on8k("muse", "nest-muse", "muse25:long", NEST, f"{MUSE} 65536 --answer-room 0 --reasoning-wrap-up bare --reasoning-budget-tokens 8192", 7.5, 13.2, env=SMALL_DRAFTER),
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:])
