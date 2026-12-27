"""The tests of this folder that only look at answers, not at speed, so they may run beside other sessions' builds: what a thinking budget does to
Inkling's "off" (effort_check.py), and whether Muse IQ2_S gets stuck in long answers (loopcheck.py, in batches).

  python docs/benchmarks/2026-12-26-all-models/answers.py [last start, HHMM]

Each starts after 5 minutes without the user, with 10 GiB of RAM free, and is stopped at once when the user comes back or less than 6 GiB is free; then
it is made again later. Finished ones are remembered in answers-state.json.
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import common  # noqa: E402

IDLE_S, START_GIB, STOP_GIB = 300, 10, 6
STATE, LOG = os.path.join(HERE, "answers-state.json"), os.path.join(HERE, "answers.log")
SENTENCE = {"LLAMA_ARG_THINK_BUDGET_MESSAGE": "\n\nI have thought about this long enough; time to give my answer.\n"}


def effort(flags):
    return [os.path.join(HERE, "effort_check.py"), "--quiet-request", flags]


def loops(name, mode, runs):
    return [os.path.join("scripts", "loopcheck.py"), "--config", "muse-gguf2:long", "--runtime", "llamacpp-b13721", "--engine-args=-c 65536", "--name", name, "--modes", mode,
            "--runs", str(runs), "--out", HERE, "--min-free-ram-gib", str(START_GIB), "--min-free-vram-gib", "12.8"]


JOBS = [  # name, video memory it needs, command
    ("inkling-off-budget0-text", 11.5, effort("--reasoning-effort none --reasoning-budget 0")),  # again, with the answers kept: are they answers or thoughts?
    ("inkling-off-budget0", 11.5, effort("--reasoning-effort none --reasoning-budget 0")),
    ("inkling-off-budget512", 11.5, effort("--reasoning-effort none --reasoning-budget 512")),
    ("inkling-off-budget2048", 11.5, effort("--reasoning-effort none --reasoning-budget 2048")),
    ("preset-inkling-off", 11.5, [os.path.join(HERE, "preset_check.py"), "inkling off"]),  # start.py passes the budget of 0 since 23:00; "minimal" was dropped
    ("loops-muse-iq2s-off", 12.8, loops("muse-iq2s", "off", 6)),
    *((f"loops-muse-iq2s-on-{i}", 12.8, loops(f"muse-iq2s-{i}", "on", 2)) for i in (1, 2, 3)),
]


def say(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(name, cmd):
    """The exit code, or why it was stopped."""
    with open(os.path.join(HERE, f"console-{name}.log"), "a", encoding="utf-8") as f:
        p = subprocess.Popen([sys.executable, "-u", *cmd], cwd=common.REPO, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, **SENTENCE})
        why = ""
        while p.poll() is None and not why:
            time.sleep(1)
            why = "the user is back" if common.input_idle_s() < 5 else f"{common.ram_available_gib()} GiB of RAM free" if common.ram_available_gib() < STOP_GIB else ""
        if why:
            p.kill()  # first, so it asks for nothing more
        common.stop_servers()
        p.wait()
        return why or p.returncode


def main():
    last = sys.argv[1] if len(sys.argv) > 1 else "2359"
    done = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else []
    todo = [j for j in JOBS if j[0] not in done]
    tries = {}
    while todo and time.strftime("%H%M") < last:
        ram, vram = common.ram_available_gib(), common.gpu_free_mib() / 1024
        j = next((j for j in todo if j[1] <= vram), None)
        if common.server_pids() or common.input_idle_s() < IDLE_S or ram < START_GIB or not j or common.load_now(3)[1] > 25:
            time.sleep(10)
            continue
        say(f"start {j[0]}: {ram} GiB of RAM and {vram:.1f} GiB of video memory free")
        code = run(j[0], j[2])
        say(f"end {j[0]}: {code}")
        tries[j[0]] = tries.get(j[0], 0) + (code != 0 and isinstance(code, int))
        if code == 0:
            done.append(j[0])
            with open(STATE, "w", encoding="utf-8") as f:
                json.dump(done, f, indent=1)
        if code == 0 or tries[j[0]] == 3:
            todo.remove(j)
    say("== done" if not todo else f"== {len(todo)} left: no start after {last}")


if __name__ == "__main__":
    main()
