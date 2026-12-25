"""Models that take about half of what `daily` does, or less (the user, 2026-12-25: `daily` makes the PC "a dedicated inferencing machine").
`daily` holds ~13 GiB of the card and 16-18 GiB of RAM, ~30 GiB in all; these are to fit in ~15, most of them on the card alone.

  python scripts/awake.py python docs/benchmarks/2026-12-25-small-models/queue.py            # everything, as memory allows (scripts/jobs.py)
  python docs/benchmarks/2026-12-25-small-models/queue.py coding loops --dry-run              # some groups, printed only

The PC is shared by turns tonight: `graphs` and `coding` are the first turn here, `rest` and `loops` the second.

graphs   Is GGML_CUDA_DISABLE_GRAPHS=1 cheap? llama.cpp #27330 (CUDA graphs hang RTX 50 cards) names it as a complete workaround, and this PC's driver
         crashed under llama.cpp on 2026-12-23 (B-391). The same three tasks with and without it on the smallest model and on Bonsai.
coding   The same ten prompts for every model, reasoning off and on, two runs each: the six usual tasks, and four whole programs (Tetris and a kanban board as
         one HTML file, a REST API with tests, a module with bugs to fix). Reads of ~33K and ~120K tokens. Peak RAM and video memory of the server
         itself. Muse and Inkling first (the user). No accuracy sets: the user takes quality from the public leaderboards.
rest     The same for `daily`, two larger Inkling setups and the second Bonsai file; the first three need ~18 GiB of RAM.
loops    24 long answers each: does it get stuck (scripts/loopcheck.py)?
budget   Bonsai and Ornith think past every limit with reasoning on (no code in 8 and 7 of 12 answers): does llama.cpp's --reasoning-budget make them answer?

The user allowed closing T3 Code, Steam, Brave and Discord for this night's tests (2026-12-25 00:20). make_room() does it when a job lacks memory and
nobody has used the PC for 15 minutes, asks each to close before ending it, and refuses after 12:00. Orca and everything else stay.
"""

import datetime
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import common  # noqa: E402
from jobs import job, main  # noqa: E402

B = "llamacpp-b13709"
MODELS = {  # name: (matrix.py config, runtime, engine flags, GiB of RAM and of video memory that must be free, prompt sizes to read)
    "muse": ("muse25:long", "", "", 7.5, 14.5, "32768,120000"),
    "inkling-card": ("inkling-gguf3x:long", B, "-c 65536 -fitt 1024 --moe-cache-mib 0", 7, 13.0, "32768,60000"),  # as much of it on the card as fits
    "inkling-half": ("inkling-gguf3x:long", B, "-fitt 6144 --moe-cache-mib 0", 10, 13.0, "32768,120000"),  # 6 GiB of the card left to the desktop
    "bonsai": ("bonsai:long", "", "", 5, 14.5, "32768,120000"),  # holds 11.8, and the card had 14.2 more in use during `edit`
    "ornith": ("ornith:long", B, "", 5, 10.6, "32768,120000"),
    "minicpm": ("minicpm:long", B, "", 5, 12.8, "32768,120000"),
    "nanbeige": ("nanbeige:long", B, "-c 65536", 5, 10.5, "32768,60000"),  # 128K took 15.1 GiB of the card and left 82 MiB (01:38, stopped)
    "daily": ("stq25:long", "", "--vision off --ram-reserve-mib 1024 --prefill 2048", 18.2, 13.7, "32768,120000"),
    "inkling-q4": ("inkling-gguf:64k", B, "-fitt 7270", 17.7, 13.0, "32768,60000"),
    "inkling-basalt": ("inkling:long", "", "", 17.5, 13.7, "32768,120000"),
    "bonsai-q2": ("bonsai-q2:long", B, "", 5, 13.2, "32768,120000"),
}
REST = ("daily", "inkling-basalt", "bonsai-q2", "inkling-q4")
TASKS = "prose,code,struct,edit,game,agent,tetris,kanban,api,bugfix"
NO_GRAPHS = {"GGML_CUDA_DISABLE_GRAPHS": "1"}
MAY_CLOSE = ("steam.exe", "Discord.exe", "brave.exe", "T3 Code (Nightly).exe")


def matrix(group, name, model, *args, env=None, flags=""):
    config, runtime, own, ram, vram, _ = MODELS[model]
    flags = f"{own} {flags}".strip()
    return job(group, name, ram, vram, "matrix.py", "--configs", config, "--runtime", runtime, "--tag", f"@{name}", f"--engine-args={flags}", "--merge", *args, env=env)


def coding(group, model):
    return matrix(group, model, model, "--workloads", TASKS, "--runs", "2", "--prefill", MODELS[model][5])


def loops(model):
    config, runtime, flags, ram, vram, _ = MODELS[model]
    return job("loops", f"loops-{model}", ram, vram, "loopcheck.py", "--config", config, "--runtime", runtime, f"--engine-args={flags}", "--name", model)


def budget(model, tokens=8192):
    config, runtime, flags, ram, vram, _ = MODELS[model]
    return job("budget", f"budget-{model}", ram, vram, "loopcheck.py", "--config", config, "--runtime", runtime,
               f"--engine-args={(flags + f' --reasoning-budget {tokens}').strip()}", "--name", f"{model}-budget", "--modes", "on")


def make_room():
    if datetime.datetime.now() > datetime.datetime(2026, 12, 25, 12):
        return "closing apps: the user's permission was for this night"
    closed = []
    for exe in MAY_CLOSE:
        def running():
            return [pid for pid, path in common.processes().items() if os.path.basename(path).lower() == exe.lower()]
        if not running():
            continue
        subprocess.run(["taskkill", "/IM", exe], capture_output=True)  # asks its windows to close
        for _ in range(20):
            time.sleep(1)
            if not running():
                break
        if running():  # Steam and Discord stay in the tray
            subprocess.run(["taskkill", "/F", "/T", "/IM", exe], capture_output=True)
        closed.append(exe)
    time.sleep(10)
    return f"closed {', '.join(closed) or 'nothing'} (the user allowed it for this night)"


JOBS = [
    *(matrix("graphs", f"{m}-graphs-{state}", m, "--workloads", "prose,code,edit", "--reasoning", "off", "--runs", "2", "--no-prefill", env=env)
      for m in ("nanbeige", "bonsai") for state, env in (("on", None), ("off", NO_GRAPHS))),
    *(coding("coding", m) for m in MODELS if m not in REST),
    # the second turn, what matters most first (the user may be back any time): `daily`, then what has a preset, then the rest
    coding("rest", "daily"),
    *(loops(m) for m in ("muse", "minicpm", "inkling-card", "bonsai", "ornith")),
    *(budget(m) for m in ("bonsai", "ornith")),
    *(matrix("budget", f"{m}-think8k", m, "--workloads", TASKS, "--runs", "2", "--reasoning", "on", "--no-prefill", flags="--reasoning-budget 8192")
      for m in ("bonsai", "ornith")),  # the presets as they are now: the same ten prompts, reasoning on
    *(coding("rest", m) for m in REST[1:]),
    *(loops(m) for m in ("nanbeige", "inkling-half")),
]

if __name__ == "__main__":
    main(HERE, JOBS, sys.argv[1:], make_room)
