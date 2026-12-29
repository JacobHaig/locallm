"""What is left of the candidates of 2026-12-29 (BIBLE B-453, B-459): only those that could beat what is in use, a short check first.

check     a few minutes each: does it start, the card it takes, write tok/s over the six usual tasks (one answer each, reasoning off), one 32K-token read
neutrino  the longer test, only if its check passes: at most 8 GiB of the card, 75 write tok/s, the game and the agent answer finished
muse      the same for Muse: on Nest-LLM at most 12.0 GiB of the card with a 40K window (12.6 on Basalt v0.11.0, computed) and at least 295 write tok/s (310);
          on Basalt v0.12.0 at least 5% faster writing or 20% faster reading than v0.11.0

Dropped on paper, the jobs are in the git history: Swift-Qwen4 (off the SSD it needs 20.6 GiB of free RAM, more than this PC has beside the user's programs),
Cascade 3 (2 bits, takes as much of the card as Muse, posted speeds below Muse's, weaker than Qwen4 in NVIDIA's own table) and llama.cpp b13805.

  python docs/benchmarks/2026-12-29-candidates/queue.py [group or job ...] [--dry-run] [--until HH:MM]
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
from jobs import job, main  # noqa: E402

FERMION, NEST, BASALT = "fermion-0.3.46", "nest-62af63b", "basalt-v0.12.0"
TASKS = "prose,code,struct,edit,game,agent,tetris,kanban,api,bugfix"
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


def loops(group, name, config, runtime, flags, ram, vram):
    return job(group, f"loops-{name}", ram, vram, "loopcheck.py", "--config", config, "--runtime", runtime, f"--engine-args={flags}", "--name", name)


JOBS = [
    check("neutrino", "neutrino:64k", FERMION, "", 5, 8.0),
    check("nest-muse", "muse25:long", NEST, f"{MUSE} 40960", 7.5, 13.0, env=SMALL_DRAFTER),
    check("v012-muse", "muse25:long", BASALT, f"{MUSE} 40960", 7.5, 13.9),
    off("neutrino", "neutrino", "neutrino:64k", FERMION, "", 5, 8.0),
    on8k("neutrino", "neutrino", "neutrino:64k", FERMION, "", 5, 8.0, "--thinking-fields", json.dumps({"thinking_budget": 8192, "reasoning_effort": "high"})),
    loops("neutrino", "neutrino", "neutrino:64k", FERMION, "", 5, 8.0),
    off("muse", "nest-muse", "muse25:long", NEST, f"{MUSE} 65536", 7.5, 13.2, env=SMALL_DRAFTER),
    on8k("muse", "nest-muse", "muse25:long", NEST, f"{MUSE} 65536 --answer-room 0 --reasoning-wrap-up bare --reasoning-budget-tokens 8192", 7.5, 13.2, env=SMALL_DRAFTER),
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:])
