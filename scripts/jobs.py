"""Runs a list of benchmark jobs one after another on a PC that is also in daily use. A run's own queue.py names the jobs and calls main().

A job starts only when no server of this repo runs, nobody has touched the keyboard or mouse for IDLE_MIN minutes, no file named HOLD lies in the
run's folder, its RAM and video memory are free, and other programs leave the CPU and the GPU alone (MAX_CPU_PCT, MAX_GPU_PCT); matrix.py and loopcheck.py then run `make check` for the same figures themselves and don't
start without them (the user, 2026-12-23). The first unfinished job that fits runs next, so a small model can go ahead of one that waits for memory.
A job that didn't finish, or was stopped by a guard, is made again
after the others, TRIES times in all. Started again, the queue goes on where it was. With --until 06:15 it starts nothing after that time and ends, whatever is left;
it also ends when no job left has had enough memory for GIVE_UP_MIN minutes, so that a lent PC isn't held for nothing. With --in-use it starts while somebody works at the
PC: only for tests of answers, not of speed, and only when the user has said so.
"""

import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

IDLE_MIN, ROOM_IDLE_MIN, TRIES, GIVE_UP_MIN = 5, 15, 3, 3
MAX_CPU_PCT, MAX_GPU_PCT = 60, 25
EXIT = {3: "stopped by a guard, no result", 4: "incomplete", 5: "not enough memory, not started"}


def job(group, name, ram_gib, vram_gib, script, *args, env=None):
    """ram_gib and vram_gib: what must be free at its start. args: the script's own, without --out and the memory figures."""
    return {"group": group, "name": name, "ram_gib": ram_gib, "vram_gib": vram_gib, "script": script, "args": [str(x) for x in args], "env": env or {}}


def main(here, jobs, argv, make_room=None):
    """argv: groups or single jobs by name, run in the order given (all of them without, in the order of the list), --dry-run, --in-use, and --until HH:MM.
    make_room(): called once, when a job lacks memory and nobody has used the PC for ROOM_IDLE_MIN; closes what the user allowed and returns a line for the log."""
    end = None
    if "--until" in argv:
        i = argv.index("--until")
        end = time.mktime((*time.localtime()[:3], *time.strptime(argv[i + 1], "%H:%M")[3:5], 0, 0, 0, -1))
        end += 86400 * (end <= time.time())  # the next time the clock shows it
        argv = argv[:i] + argv[i + 2:]
    dry, in_use, groups = "--dry-run" in argv, "--in-use" in argv, [x for x in argv if x not in ("--dry-run", "--in-use")]
    state = os.path.join(here, "queue-state.json")

    def say(msg):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
        print(line, flush=True)
        with open(os.path.join(here, "queue.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def done():
        try:
            with open(state, encoding="utf-8") as f:
                return json.load(f)
        except OSError:
            return {}

    def free():
        return common.ram_available_gib(), round(common.gpu_free_mib() / 1024, 1)

    todo = [j for j in jobs if (not groups or j["group"] in groups or j["name"] in groups) and done().get(j["name"]) != 0]
    todo.sort(key=lambda j: next((i for i, g in enumerate(groups) if g in (j["group"], j["name"])), 0))
    if dry:
        for j in todo:
            print(f"{j['name']:<26} from {j['ram_gib']} GiB of RAM, {j['vram_gib']} of video memory  {j['script']} {' '.join(j['args'])} {j['env'] or ''}")
        return
    tries, said, since, room = {}, None, 0, make_room is None  # said: why it waits, since when
    while todo:
        if end and (time.time() >= end or (said or "").startswith("not enough") and time.time() - since >= GIVE_UP_MIN * 60):
            say(("not enough memory" if time.time() < end else "the time is up") + ", not run: " + ", ".join(j["name"] for j in todo))
            break
        ram, vram = free()
        j = next((j for j in todo if j["ram_gib"] <= ram and j["vram_gib"] <= vram), None)
        why = ("HOLD: the PC is lent out" if os.path.exists(os.path.join(here, "HOLD")) else "a server of this repo is running" if common.server_pids()
               else "the PC is in use" if common.WIN and not in_use and common.input_idle_s() < IDLE_MIN * 60 else "" if j else "not enough memory for any job left")
        if not why.startswith(("HOLD", "a server", "the PC")) and not room and (common.input_idle_s() or 0) >= ROOM_IDLE_MIN * 60 and any(x["ram_gib"] > ram or x["vram_gib"] > vram for x in todo):
            room = True
            say(make_room())
            continue
        if not why:
            cpu, gpu = common.load_now()
            if cpu > MAX_CPU_PCT or gpu > MAX_GPU_PCT:
                why = "other programs keep the CPU or the GPU busy"
        if why:
            if why != said:
                say(f"waiting: {why}; {ram} GiB of RAM and {vram} GiB of video memory free, {len(todo)} jobs left")
                said, since = why, time.time()
            time.sleep(15)
            continue
        said = None
        say(f"start {j['name']}: {ram} GiB of RAM and {vram} GiB of video memory free")
        with open(os.path.join(here, f"console-{j['name']}.log"), "a", encoding="utf-8") as f:
            code = subprocess.call([sys.executable, "-u", os.path.join("scripts", j["script"]), *j["args"], "--out", here, "--min-free-ram-gib", str(j["ram_gib"]),
                                    "--min-free-vram-gib", str(j["vram_gib"]), "--max-wait-min", "1"], cwd=common.REPO, stdout=f, stderr=subprocess.STDOUT,
                                   env={**os.environ, **j["env"]})
        say(f"exit {code} {j['name']}" + (f": {EXIT[code]}" if code in EXIT else ""))
        if code == 5:
            continue
        now = {**done(), j["name"]: code}
        with open(state, "w", encoding="utf-8") as f:
            json.dump(now, f, indent=1)
        tries[j["name"]] = tries.get(j["name"], 0) + 1
        if code == 0 or tries[j["name"]] == TRIES:
            todo.remove(j)
        elif len(todo) > 1:
            todo.append(todo.pop(todo.index(j)))  # after the others
    say("== done")
