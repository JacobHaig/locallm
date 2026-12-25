"""Models that take about half of what `daily` does, or less (the user, 2026-12-25: `daily` makes the PC "a dedicated inferencing machine").
`daily` holds ~13 GiB of the card and 16-18 GiB of RAM, ~30 GiB in all; these are to fit in ~15, most of them on the card alone.

  python scripts/awake.py python docs/benchmarks/2026-12-25-small-models/queue.py            # everything, as memory allows (scripts/jobs.py)
  python docs/benchmarks/2026-12-25-small-models/queue.py speed loops --dry-run               # some groups, printed only

graphs   Is GGML_CUDA_DISABLE_GRAPHS=1 cheap? llama.cpp #27330 (CUDA graphs hang RTX 50 cards) names it as a complete workaround, and this PC's driver
         crashed under llama.cpp on 2026-12-23 (B-391). The same three tasks with and without it on the smallest model and on Bonsai.
speed    Each model with a 128K window: six tasks off and on, reads of ~33K and ~120K tokens, the first 50 of HumanEval and MATH-500 off and on.
loops    24 long answers each: does it get stuck (scripts/loopcheck.py)?
aime     AIME 2025, 30 problems, reasoning on: the first two sets barely tell models apart (48-50 of 50 for all so far).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
from jobs import job, main  # noqa: E402

B = "llamacpp-b13709"
SPLIT = "-fitt 6144 --moe-cache-mib 0"  # Inkling: leave 6 GiB of the card to the desktop, the experts that don't fit in RAM once
MODELS = {  # name: (matrix.py config, runtime, engine flags, GiB of RAM and of video memory that must be free; card: the weights, a 128K cache, 1.2)
    "nanbeige": ("nanbeige:long", B, "", 5, 9.0),
    "ornith": ("ornith:long", B, "", 5, 10.6),
    "bonsai": ("bonsai:long", "", "", 5, 11.6),
    "minicpm": ("minicpm:long", B, "", 5, 12.8),
    "inkling3x": ("inkling-gguf3x:long", B, SPLIT, 10, 13.5),
    "bonsai-q2": ("bonsai-q2:long", B, "", 5, 13.2),
}
TASKS = ["--workloads", "prose,code,struct,edit,game,agent"]
NO_GRAPHS = {"GGML_CUDA_DISABLE_GRAPHS": "1"}


def matrix(group, name, model, *args, env=None):
    config, runtime, flags, ram, vram = MODELS[model]
    return job(group, name, ram, vram, "matrix.py", "--configs", config, "--runtime", runtime, "--tag", f"@{name}", f"--engine-args={flags}", "--merge", *args, env=env)


def loops(model):
    config, runtime, flags, ram, vram = MODELS[model]
    return job("loops", f"loops-{model}", ram, vram, "loopcheck.py", "--config", config, "--runtime", runtime, f"--engine-args={flags}", "--name", model)


JOBS = [
    *(matrix("graphs", f"{m}-graphs-{state}", m, "--workloads", "prose,code,edit", "--reasoning", "off", "--no-prefill", env=env)
      for m in ("nanbeige", "bonsai") for state, env in (("on", None), ("off", NO_GRAPHS))),
    *(matrix("speed", m, m, *TASKS, "--evals", "humaneval,math500", "--eval-limit", "50") for m in MODELS),
    *(loops(m) for m in MODELS if m != "bonsai-q2"),
    *(matrix("aime", f"{m}-aime", m, "--workloads", "", "--no-prefill", "--evals", "aime25", "--reasoning", "on") for m in MODELS if m != "bonsai-q2"),
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:])
