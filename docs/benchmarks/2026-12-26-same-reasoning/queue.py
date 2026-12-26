"""MiniCPM5 and Muse Glimmer 1.5 with the same reasoning (the user, 2026-12-26).

  python scripts/awake.py python docs/benchmarks/2026-12-26-same-reasoning/queue.py [groups] [--dry-run]

The comparison of 2026-12-25 (BIBLE B-398) had "reasoning on" for both, but not the same amount of it: Basalt keeps a quarter of the output for the answer
(`--answer-room auto`), so Muse stopped thinking after 378 tokens in the short tasks and ~21,000 in the programs, and MiniCPM5 had no limit. With reasoning
"off" Muse still thought (its lowest level is `low`), MiniCPM5 did not.

MiniCPM5 has no levels, only on and off, so the same reasoning can only be the same number of thinking tokens. Muse stays at its default level, xhigh, the one
the leaderboards used. Both: thinking closed without a wrap-up sentence, no room kept for the answer, temperature 1.0, top-p 0.95, top-k 20, the ten prompts of
B-398, two runs each. The short tasks may write the limit + 768 tokens, the agent task 24,000, the programs 28,000.

equal8k   at most 8,192 thinking tokens (what the presets `bonsai` and `ornith` have); Muse on Basalt's newest main and on the release
equal2k   at most 2,048
free      no limit for either
said      added at 03:41: MiniCPM5 again with both limits and Basalt's closing sentence at the limit. Without one it went on thinking in its answer in 3 of 12
          programs at 8,192 tokens, and at 2,048 both Tetris answers never got to the code. Muse did neither.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
from jobs import job, main  # noqa: E402

MAIN, RELEASE, LLAMA = "basalt-1ba35fe", "", "llamacpp-b13718"  # the newest of each on 2026-12-26 02:40
TASKS = "prose,code,struct,edit,game,agent,tetris,kanban,api,bugfix"
FREE = 28000
SENTENCE = {"LLAMA_ARG_THINK_BUDGET_MESSAGE": "\n\nI have thought about this long enough; time to give my answer.\n"}


def muse(limit):
    return "--answer-room 0 --reasoning-wrap-up bare" + (f" --reasoning-budget-tokens {limit}" if limit else "")


def minicpm(limit):
    return f"--reasoning-budget {limit}" if limit else ""


def run(group, name, config, runtime, flags, ram, vram, limit, env=None):
    return job(group, name, ram, vram, "matrix.py", "--configs", config, "--runtime", runtime, "--tag", f"@{name}", f"--engine-args={flags}", "--merge",
               "--workloads", TASKS, "--reasoning", "on", "--runs", "2", "--no-prefill", "--max-tokens", limit + 768 if limit else FREE, env=env)


def pair(group, name, limit):
    return [run(group, f"muse-{name}", "muse25:long", MAIN, muse(limit), 7.5, 14.5, limit),
            run(group, f"minicpm-{name}", "minicpm:long", LLAMA, minicpm(limit), 5, 12.8, limit)]


JOBS = [
    *pair("equal8k", "8k", 8192),
    run("equal8k", "muse-8k-release", "muse25:long", RELEASE, muse(8192), 7.5, 14.5, 8192),
    *pair("equal2k", "2k", 2048),
    *pair("free", "free", 0),
    *(run("said", f"minicpm-{n}-said", "minicpm:long", LLAMA, minicpm(limit), 5, 12.8, limit, SENTENCE) for n, limit in (("8k", 8192), ("2k", 2048))),
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:])
