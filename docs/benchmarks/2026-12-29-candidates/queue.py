"""Four candidates the owner's agent for posts on X sent for a test on 2026-12-29 14:13 (BIBLE B-453). All must fit the RTX 5080 16 GB; what counts is
write tok/s, and for Swift the time to a whole program with reasoning on.

  python docs/benchmarks/2026-12-29-candidates/queue.py [group or job ...] [--dry-run]     # scripts/jobs.py: when a job may start

cascade   Nemotron Cascade 3 30B-A3B at 2.5 bits (9.7 GB) on llama.cpp, with and without its DFlash 2 drafter. The drafter's own card says it pays only for greedy code
neutrino  Neutrino-2, Inkling 2 Mini in 4.8 GB, on its makers' runtime
llama     llama.cpp b13805 against b13792 (b13792-* of 2026-12-26-all-models), before it becomes the default
nest      Nest-LLM, a fork of Basalt v0.12.0, with our own files: it shrinks the drafter while it loads, 830 MiB by its makers. Muse needs 13.9 GiB of the card on Basalt.
          First `python scripts/build_basalt.py --source nest-src --models "qwen4exp;museglimmer"`
swift     Qwen4 tuned to think less, 2.5 GB larger than `daily`'s file: from ~20.6 GiB of RAM (daily's 18.2 and the difference; inferred)
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
from jobs import job, main  # noqa: E402

LLAMA, FERMION, NEST, BASALT = "llamacpp-b13805", "fermion-0.3.46", "nest-62af63b", "basalt-v0.12.0"
TASKS = "prose,code,struct,edit,game,agent,tetris,kanban,api,bugfix"
SENTENCE = {"LLAMA_ARG_THINK_BUDGET_MESSAGE": "\n\nI have thought about this long enough; time to give my answer.\n"}
ONE_CARD = "-c 65536 -fitt 1024 --moe-cache-mib 0"
DAILY = "--vision off --ram-reserve-mib 1024 --prefill 2048"
DAILY_8K = DAILY + " --answer-room 0 --reasoning-wrap-up bare --reasoning-budget-tokens 8192"
MUSE = "--kv int8 --vram-reserve-mib 700 --max-context"
SMALL_DRAFTER = {"BASALT_MUSEGLIMMER_DFLASH_QUANT": "nvfp25_mix", "BASALT_MUSEGLIMMER_DFLASH_GRAPH": "1", "BASALT_MUSEGLIMMER_VERIFY_ROWS": "64", "BASALT_CAND_SMEM": "1"}


def run(group, name, config, runtime, flags, ram, vram, *args, env=None):
    return job(group, name, ram, vram, "matrix.py", "--configs", config, "--runtime", runtime, "--tag", f"@{name}", f"--engine-args={flags}", "--merge", *args, env=env)


def off(group, name, config, runtime, flags, ram, vram, reads="32768,60000", env=None):
    return run(group, f"{name}-off", config, runtime, flags, ram, vram, "--workloads", TASKS, "--reasoning", "off", "--runs", 2, "--prefill", reads, env=env)


def on8k(group, name, config, runtime, flags, ram, vram, *args, env=None):
    return run(group, f"{name}-8k", config, runtime, flags, ram, vram, "--workloads", TASKS, "--reasoning", "on", "--runs", 2, "--no-prefill", "--max-tokens", 8192 + 768, *args, env=env)


def quick(group, name, config, runtime, flags, ram, vram, env=None):
    return run(group, name, config, runtime, flags, ram, vram, "--workloads", "code,game,agent", "--reasoning", "off", "--runs", 1, "--no-prefill", env=env)


def loops(group, name, config, runtime, flags, ram, vram):
    return job(group, f"loops-{name}", ram, vram, "loopcheck.py", "--config", config, "--runtime", runtime, f"--engine-args={flags}", "--name", name)


NO_DRAFTER = "-c 65536 --spec-type none"
JOBS = [
    off("cascade", "cascade", "cascade:64k", LLAMA, "", 5, 11.7),
    off("cascade", "cascade-nodraft", "cascade:64k", LLAMA, NO_DRAFTER, 5, 11.3),
    on8k("cascade", "cascade-nodraft", "cascade:64k", LLAMA, NO_DRAFTER + " --reasoning-budget 8192", 5, 11.3, env=SENTENCE),
    on8k("cascade", "cascade", "cascade:64k", LLAMA, "--reasoning-budget 8192", 5, 11.7, env=SENTENCE),
    loops("cascade", "cascade", "cascade:64k", LLAMA, NO_DRAFTER, 5, 11.3),
    off("neutrino", "neutrino", "neutrino:64k", FERMION, "", 5, 8.0),
    on8k("neutrino", "neutrino", "neutrino:64k", FERMION, "", 5, 8.0, "--thinking-fields", json.dumps({"thinking_budget": 8192, "reasoning_effort": "high"})),
    loops("neutrino", "neutrino", "neutrino:64k", FERMION, "", 5, 8.0),
    quick("llama", "b13805-ornith", "ornith:long", LLAMA, "", 5, 10.0),
    quick("llama", "b13805-minicpm-64k", "minicpm:long", LLAMA, "-c 65536", 5, 12.2),
    quick("llama", "b13805-muse-iq2s", "muse-gguf2:long", LLAMA, "-c 65536", 5, 13.0),
    quick("llama", "b13805-inkling-ora", "inkling-ora:64k", LLAMA, ONE_CARD, 5, 11.8),
    off("nest", "nest-muse", "muse25:long", NEST, f"{MUSE} 65536", 7.5, 13.2, env=SMALL_DRAFTER),
    off("nest", "nest-muse-plain", "muse25:long", NEST, f"{MUSE} 65536", 7.5, 14.0),  # the fork without its switches
    off("nest", "v012-muse-64k", "muse25:long", BASALT, f"{MUSE} 65536", 7.5, 14.0),
    off("nest", "nest-daily", "stq25:long", NEST, DAILY, 18.2, 13.7, reads="32768,131072"),
    off("swift", "swift", "swift:long", BASALT, DAILY, 20.6, 13.7, reads="32768,131072"),
    on8k("swift", "swift", "swift:long", BASALT, DAILY_8K, 20.6, 13.7),
    on8k("swift", "qwen4", "stq25:long", BASALT, DAILY_8K, 18.2, 13.7),  # what Swift is measured against, on the same engine
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:])
