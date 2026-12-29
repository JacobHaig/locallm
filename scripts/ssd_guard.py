"""Stop this repo's server when it reads from the SSD (the no-SSD rule, docs/BENCHMARKS.md 2026-12-21 20:04).

With Basalt's n-gram table in RAM (`--ple-io ram`) the model is served from the card and RAM only while Basalt's RAM copy
of the experts covers the GPU cache slots a prompt chunk borrows. When it doesn't, every prompt re-reads experts from the
model file: 206 GiB in one benchmark start. Once the server has loaded, the guard compares the two in Basalt's engine log,
then watches what the server processes read (files, and pages read in through faults: a mapped model file) and stops
them past LIMIT_MIB. serve.py runs it beside every server unless --allow-ssd says otherwise, which nothing here passes. Other engines
get the read watch only. That misses a mapped GGUF (llama.cpp read its n-gram table with none of the reads in its counters, BIBLE
B-341), so serve.py also refuses the flags that leave the table on the SSD (common.table_on_ssd).

An engine that unloads its model when idle (start.py --idle) reads the file again for the next request. That is a load, not a
running model that reads (the user, 2026-12-25: "we can unload it if that is an option"): the guard sees the unload (model_state()), waits, and
checks the new load like the first one.

  python scripts/ssd_guard.py                # watch a server that is already running, until it stops
  python scripts/ssd_guard.py --selftest     # the load check against committed engine logs
  python scripts/ssd_guard.py --simulate     # the read watch against fake servers on ports 8099 and up (~1.5 min)
"""
import glob
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

LIMIT_MIB = 256  # reads after load (files, and pages read in through faults) before the guard stops the server
PAGED_WARN_MIB = 1024  # page-file growth after load that gets a warning (it may be other programs paging)
POLL_S = 2
SETTLE_S = 10  # load is over once the server answers and has read under SETTLE_MIB in this long (loading reads GB/s)
SETTLE_MIB = 64
ARM_AFTER_S = 120  # or this long after the API first answers, whatever it reads (a server that reads all the time)
# Basalt answers before it loads, and its reads pause for 10 s and more while it plans (2026-12-22 02:35: the guard armed
# there and stopped the load), so a Basalt start arms only on its end-of-load log line (load_ended), or this long after answering.
BASALT_ARM_AFTER_S = 600
RELOAD_AFTER_S = 30  # an idle unload comes at least a minute after the last request: a load seen sooner than this after the last one is none
SAME_LOAD = 0.05  # a reload reads what the first load read, within 1% (12,011 of 12,123 MiB, 2026-12-29: the rest is the program itself)
URL = "http://127.0.0.1:8090/v1/models"
BORROW = re.compile(r"the prompt path borrows (\d+) CUDA0 cache slots")
COVER = re.compile(r"(\d+) of the prompt path's (\d+) lendable slots|RAM budget [\d.]+ GiB: (\d+) of the")
FREE = re.compile(r"(\d+) MiB of VRAM free with everything loaded")
WINDOW = re.compile(r"\((\d+) at full context\)")
ON_SSD = re.compile(r"RAM floor .*? ([\d.]+) GiB experts on SSD")


def engine_logs():
    return {p: os.path.getsize(p) for p in glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "basalt", "*", "engine.log"))}


def added(before):
    """What Basalt's engine logs gained since `before` (sizes)."""
    text = ""
    for p, size in engine_logs().items():
        if size > before.get(p, 0):
            with open(p, "rb") as f:
                f.seek(before.get(p, 0))
                text += f.read().decode("utf-8", "replace")
    return text


def load_ended(text):
    """Whether the last Basalt start in `text` has everything loaded. Only Qwen4 logs prompt slots (load_verdict); Muse and Inkling say no more
    than this, and without it the guard began 10 minutes late on them (2026-12-25). On 125 starts it never came before the prompt slots."""
    return bool(FREE.search(text[text.rfind("basalt: system: ") + 1:]))


def longest_prompt(text, spare):
    """About how many tokens a conversation can hold before an expert has to come from the SSD, or None when the log doesn't say. A
    conversation's memory (7 KiB a token) takes the VRAM left after loading down to ~826 MiB, then expert slots (0.955 MiB each), and every
    slot it takes needs one of the `spare` RAM copies. On the low side: seven starts of 2026-12-22/23 (selftest) all fit it."""
    free = FREE.search(text)
    return max(0, int((spare * 0.955 + int(free[1]) - 826) * 1024 / 7.0)) if free else None


def load_verdict(text):
    """(kind, why) from a Basalt start's engine log: kind "ok", "load" (experts on the SSD) or "chunk" (the RAM copy doesn't
    cover the slots a prompt chunk borrows; a smaller chunk may fit). None when the log says nothing about prompt slots
    (another engine, or a start that hasn't got that far). Uses the last start in `text`."""
    starts = [m.start() for m in re.finditer(r"basalt: system: ", text)]
    text = text[starts[-1]:] if starts else text
    ssd = ON_SSD.search(text)
    if ssd and float(ssd[1]) > 0:
        return "load", f"Basalt put {ssd[1]} GiB of experts on the SSD at load"
    borrow = BORROW.search(text)
    if not borrow:
        return None
    cover = COVER.search(text)
    copies, need = (int(cover[1] or cover[3]) if cover else 0), int(borrow[1])
    if copies < need:
        return ("chunk" if copies else "load"), (f"only {copies} of the {need} expert slots a prompt chunk borrows have a copy in RAM; "
                       "every prompt would re-read the rest from the SSD")
    tokens, window = longest_prompt(text, copies - need), WINDOW.search(text)
    limit = ("" if tokens is None else ". Conversations of any length stay off the SSD" if window and tokens >= int(window[1]) else
             f". Conversations up to about {tokens // 1000},000 tokens stay off the SSD with the memory free now; much longer ones stop the "
             "server (close programs and start again for more)")
    return "ok", f"{copies} copies in RAM cover the {need} expert slots a prompt chunk borrows{limit}"


def answers():
    """Whether the server answers HTTP at all (a 401 for a missing key counts)."""
    try:
        urllib.request.urlopen(URL, timeout=2).close()
        return True
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, OSError):
        return False


def model_state():
    """"asleep" when the server is up with its model unloaded (idle), "loading" while it loads it again, else "awake". Basalt says so in /health and
    llama.cpp in /props; neither wakes the model nor counts as use. llama.cpp doesn't answer /props while it loads after a sleep (2026-12-27: a request
    came half a second after the unload, and the guard took the load for a running model that reads). Basalt's process list can't tell: its launcher
    has the engine's file name and stays (2026-12-25)."""
    def get(path):
        request = urllib.request.Request(URL.replace("/v1/models", path))
        if os.path.exists(common.API_KEY):
            with open(common.API_KEY, encoding="ascii") as f:
                request.add_header("Authorization", "Bearer " + f.read().strip())
        with urllib.request.urlopen(request, timeout=2) as r:
            return json.load(r)

    try:
        health = get("/health")
        if health.get("service") == "basalt":
            return "loading" if health.get("loading") else "asleep" if health.get("loaded") is False else "awake"
    except (urllib.error.URLError, OSError, ValueError, AttributeError):
        return "awake"
    try:
        return "asleep" if get("/props").get("is_sleeping") is True else "awake"
    except TimeoutError:
        return "loading"
    except (urllib.error.URLError, OSError, ValueError, AttributeError):
        return "awake"


def stop(kind, why):
    """Stop the server; returns `kind`, why it was stopped."""
    then = ("A smaller prompt chunk (--prefill) borrows fewer slots: `make daily` starts again with one." if kind == "chunk"
            else "Free RAM (close apps; `make check` lists what holds it) and start it again, or use a setup that needs "
                 "less memory (`make fit`).")
    print(f"\nSSD guard: {why}.\nSSD guard: stopping the server. {then}", flush=True)
    common.stop_servers()
    return kind


def watch(logs_before, limit_mib=LIMIT_MIB, done=None, page_limit_mib=0):
    """Watch the server until it ends, through every unload and load. Returns None, or why the guard stopped it (watch_load)."""
    done, first_load = done or threading.Event(), []
    while (end := watch_load(logs_before, limit_mib, done, page_limit_mib, first_load)) == "asleep":
        logs_before = engine_logs()
        print("\nSSD guard: the model is unloaded (idle), its memory is free. The next request loads it again.", flush=True)
        while not done.is_set() and common.server_pids() and model_state() == "asleep":
            time.sleep(POLL_S)
    return end


def watch_load(logs_before, limit_mib, done, page_limit_mib, first_load):
    """Wait for the server to load, check it, then stop it past `limit_mib` read (files and faults). Returns "asleep" once it has unloaded
    its model, None when the server ends, or why the guard stopped it ("load", "chunk": see load_verdict; "reads": it read past the
    limit; "paging": the page file grew past `page_limit_mib`, when one is given). `first_load`: the MiB the server read for its first load, filled in here."""
    seen, first_up, verdict, basalt = [], None, None, False
    while not done.is_set():  # loading: the read counter climbs at GB/s; the API can answer before it ends (Basalt)
        now, io = time.time(), common.server_io()["read_bytes"]
        seen = [(t, b) for t, b in seen if now - t <= SETTLE_S] + [(now, io)]
        first_up = first_up or (answers() and now)
        text = added(logs_before)
        basalt = basalt or bool(text)  # Basalt writes its engine log from the start
        verdict = load_verdict(text)  # Basalt logs its prompt slots as loading ends
        settled = now - seen[0][0] >= SETTLE_S - POLL_S and io - seen[0][1] < SETTLE_MIB * 2**20
        if first_up and io and (verdict is not None or load_ended(text) or
                                (now - first_up >= BASALT_ARM_AFTER_S if basalt else now - first_up >= ARM_AFTER_S or settled)):
            break
        time.sleep(POLL_S)
    if verdict and verdict[0] != "ok":
        return stop(*verdict)
    io0, page0, warned = common.server_io(), common.pagefile_used_mib(), False
    first_load += [] if first_load else [io0["read_bytes"] / 2**20]
    end = time.time() + 20
    while verdict and not FREE.search(text := added(logs_before)) and time.time() < end and not done.is_set():
        time.sleep(1)  # Basalt says how much VRAM is left a few seconds after the slots
    verdict = verdict and load_verdict(text)
    print(f"\nSSD guard: on ({verdict[1] if verdict else 'reads watched'}); stops the server past {limit_mib} MiB read "
          "from files or through page faults.", flush=True)
    armed = time.time()
    while not done.is_set():
        time.sleep(POLL_S)
        if not common.server_pids():
            return None
        state = model_state()
        if state == "asleep" or state == "loading" and time.time() - armed > RELOAD_AFTER_S:  # loading: it slept between two looks
            return "asleep"
        io = common.server_io()
        read_mib = (io["read_bytes"] - io0["read_bytes"]) / 2**20
        fault_mib = (io["hard_faults"] - io0["hard_faults"]) * 4 / 1024  # pages of a mapped file or the page file read in
        if abs(read_mib - first_load[0]) < SAME_LOAD * first_load[0]:  # as much as the first load, since the last look: it unloaded and loaded again in under 4 s
            return "asleep"
        if read_mib + fault_mib > limit_mib:
            return stop("reads", f"the server read {read_mib:.0f} MiB from files and at least {fault_mib:.0f} MiB through "
                                 "page faults since it loaded")
        now = common.pagefile_used_mib()
        paged = now - page0 if now is not None and page0 is not None else 0
        if page_limit_mib and paged > page_limit_mib:
            return stop("paging", f"the page file grew {paged:.0f} MiB since load: Windows is writing RAM to the SSD")
        if paged > PAGED_WARN_MIB and not warned:
            print(f"SSD guard: the page file grew {paged:.0f} MiB since load: Windows is writing RAM to the SSD "
                  "(this server or another program).", flush=True)
            warned = True


def start(limit_mib=LIMIT_MIB, page_limit_mib=0):
    """Run the guard beside a server that is about to start. Returns a dict: "thread", and "stopped" (watch's result) once
    that thread ends."""
    before, out = engine_logs(), {}
    out["thread"] = threading.Thread(target=lambda: out.update(stopped=watch(before, limit_mib, page_limit_mib=page_limit_mib)), daemon=True)
    out["thread"].start()
    return out


def selftest():
    """The load check on committed engine logs (2026-12-21 benchmark starts) against what those starts measured."""
    d = os.path.join(common.REPO, "docs", "benchmarks", "2026-12-21-basalt-010")
    cases = {"engine-stq25-long_v0.10.0-ram-c4096.log": True,          # 0.0 KiB a token measured
             "engine-stq25-long_v0.10.0-ram-c2048.log": False,         # 598 KiB a token
             "engine-stq25-long_v0.10.0-ram-c2048-novision.log": True,  # 0.0 KiB
             "engine-stq25-long_v0.10.0-ram-1.log": False,             # 118.6 KiB
             "engine-nvfp4-long_v0.10.0-pleram.log": False,            # 6.8 GiB of experts on the SSD
             "engine-stq4-long_v0.10.0-pleram.log": False}             # 1.0 GiB
    bad = 0
    for name, want in cases.items():
        with open(os.path.join(d, name), encoding="utf-8", errors="replace") as f:
            got = load_verdict(f.read())
        ok = got is not None and (got[0] == "ok") == want
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {got}")
    for name, want in (("engine-muse25-long_f4f4a07-place.log", True), ("engine-inkling-long_v0.10.0.log", True)):  # no prompt slots in these
        with open(os.path.join(d, name), encoding="utf-8", errors="replace") as f:
            text = f.read()
        loading = text[:FREE.search(text).start()] if FREE.search(text) else text
        ok = load_verdict(text) is None and load_ended(text) == want and not load_ended(loading) and not load_ended(text + "basalt: system: next start")
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: loaded {load_ended(text)}, while loading {load_ended(loading)}")
    # (engine log, longest prompt it read with nothing off the SSD, the one it was stopped at)
    for name, held, stopped in (("2026-12-22-no-ssd/engine-stq25-long_v0.10.0-full-base.log", 243000, None),
                                ("2026-12-22-no-ssd/engine-stq25-long_v0.10.0-full-cap1.9.log", 135000, 243000),
                                ("2026-12-22-no-ssd/engine-stq25-long_v0.10.0-full-8k-cap2.9.log", 135000, 243000),
                                ("2026-12-22-no-ssd/engine-stq25-max_v0.10.0-million-c4096.log", 413000, 555000),
                                ("2026-12-23-basalt-011/engine-stq25-long_v0.11.0-daily-1.log", 135000, None),
                                ("2026-12-23-basalt-011/engine-stq25-long_v0.10.0-daily-1.log", 135000, None),
                                ("2026-12-23-basalt-011/engine-stq25-long_v0.11.0-tight-4k-r1024.log", 33000, 135000)):
        with open(os.path.join(common.REPO, "docs", "benchmarks", name), encoding="utf-8", errors="replace") as f:
            text = f.read()
        got = longest_prompt(text, int(COVER.search(text)[1]) - int(BORROW.search(text)[1]))
        ok = got is not None and held <= got and (stopped is None or got < stopped)
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: up to ~{got} tokens (read {held}, stopped at {stopped})")
    return 1 if bad else 0


FAKE = """import http.server, json, os, sys, tempfile, threading, time
load_mib, pause_s, rate_mib, step_s, sleep_s, hold_s, port = map(float, sys.argv[1:8])
sleeping, answering = False, threading.Lock()
path = os.path.join(tempfile.mkdtemp(), "weights")
with open(path, "wb") as f:
    f.write(os.urandom(2**20) * 16)
def read(mib):
    with open(path, "rb", buffering=0) as f:
        for _ in range(int(mib * 1024 // 64) or 1):
            if not f.read(65536 if mib >= 1 else int(mib * 2**20)):
                f.seek(0)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/props":
            with answering: pass
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"is_sleeping": sleeping}).encode())
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", int(port)), H)
server.handle_error = lambda *a: None  # the guard gives up on a silent /props
threading.Thread(target=server.serve_forever, daemon=True).start()
read(load_mib); time.sleep(pause_s)
if sleep_s < 0:
    answering.acquire()
elif sleep_s:
    sleeping = True; time.sleep(sleep_s)
    with answering:
        read(load_mib); time.sleep(hold_s); sleeping = False
    time.sleep(min(pause_s, 15))
while True:
    read(rate_mib * step_s); time.sleep(step_s)
"""


CASES = [  # (what the fake does, its arguments, whether the guard must stop it)
    ("loads, rests, then reads 40 MiB/s", "1024 15 40 0.5 0 4", True),
    ("reads 30 MiB/s from the start (never rests)", "0 0 30 0.5 0 4", True),
    ("loads, then 100 KB every 3 s (Basalt at rest)", "1024 0 0.033 3 0 4", False),
    ("loads, unloads when idle, loads again, rests", "1024 20 0.033 3 10 4", False),
    ("loads, unloads, loads again, then reads 40 MiB/s", "1024 20 40 0.5 10 4", True),
    ("loads, unloads and loads again between two looks", "1024 44.5 0.033 3 0.3 4", False),
    ("the same, loading in under 2 s", "1024 44.5 0.033 3 0.1 0.3", False),
    ("the same, a second later", "1024 45.5 0.033 3 0.1 0.3", False),
    ("the same, then reads 40 MiB/s", "1024 44.5 40 0.5 0.1 0.3", True),
    ("loads, then reads 40 MiB/s and its status page hangs", "1024 15 40 0.5 -1 4", True)]


def simulate(case):
    """The guard against one fake server (another port: a real server may hold 8090). It answers HTTP and reads its own file: a load, a
    pause, for some an idle unload and a second load (its /props silent, as llama.cpp's is), then a steady read rate. Returns whether the guard did the right thing."""
    import subprocess
    global URL, ARM_AFTER_S
    port, (name, args, want) = str(8099 + case), CASES[case]
    URL, ARM_AFTER_S = f"http://127.0.0.1:{port}/v1/models", 30
    proc = subprocess.Popen([sys.executable, "-I", "-c", FAKE, *args.split(), port])
    stopped, t = [], time.time()
    common.server_pids = lambda: [proc.pid] if proc.poll() is None else []
    common.stop_servers = lambda: (stopped.append(time.time() - t), proc.kill())
    done = threading.Event()
    guard = threading.Thread(target=watch, args=(engine_logs(), LIMIT_MIB, done), daemon=True)
    guard.start()
    guard.join(ARM_AFTER_S + 60)
    done.set()
    proc.kill()
    ok = bool(stopped) == want
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {'stopped after %.0f s' % stopped[0] if stopped else 'not stopped'}")
    return ok


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--simulate"] and sys.argv[2:]:
        sys.exit(0 if simulate(int(sys.argv[2])) else 1)
    if "--simulate" in sys.argv:  # every case at once, each in a process of its own
        import subprocess
        runs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--simulate", str(i)], stdout=subprocess.PIPE, text=True)
                for i in range(len(CASES))]
        print("".join(r.communicate()[0].strip().splitlines()[-1] + "\n" for r in runs), end="")
        sys.exit(max(r.returncode for r in runs))
    if not common.server_io()["read_bytes"]:
        common.die("no server of this repo is running")
    logs = engine_logs()
    newest = max(logs, key=os.path.getmtime) if logs else None
    watch({p: (0 if p == newest else size) for p, size in logs.items()})  # the running server's start is in the newest log
