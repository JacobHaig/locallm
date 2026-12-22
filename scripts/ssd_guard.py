"""Stop this repo's server when it reads from the SSD (the no-SSD rule, docs/BENCHMARKS.md 2026-12-21 20:04).

With Basalt's n-gram table in RAM (`--ple-io ram`) the model is served from the card and RAM only while Basalt's RAM copy
of the experts covers the GPU cache slots a prompt chunk borrows. When it doesn't, every prompt re-reads experts from the
model file: 206 GiB in one benchmark start. Once the server has loaded, the guard compares the two in Basalt's engine log,
then watches what the server processes read and stops them past LIMIT_MIB. Other engines get the read watch only.

  python scripts/start.py strict             # the preset that runs with the guard
  python scripts/start.py daily --ssd-guard  # any preset (daily reads its n-gram table from the SSD: it will stop)
  python scripts/ssd_guard.py                # watch a server that is already running, until it stops
  python scripts/ssd_guard.py --selftest     # the load check against committed engine logs
"""
import glob
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

LIMIT_MIB = 256  # file reads after load before the guard stops the server
PAGED_WARN_MIB = 1024  # page-file growth after load that gets a warning (it may be other programs paging)
POLL_S = 2
SETTLE_S = 10  # load is over once the server answers and has read nothing for this long
URL = "http://127.0.0.1:8090/v1/models"
BORROW = re.compile(r"the prompt path borrows (\d+) CUDA0 cache slots")
COVER = re.compile(r"(\d+) of the prompt path's \d+ lendable slots|RAM budget [\d.]+ GiB: (\d+) of the")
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


def load_verdict(text):
    """(ok, why) from a Basalt start's engine log, or None when it says nothing about prompt slots (another engine, or a
    start that hasn't got that far). Uses the last start in `text`."""
    starts = [m.start() for m in re.finditer(r"basalt: system: ", text)]
    text = text[starts[-1]:] if starts else text
    ssd = ON_SSD.search(text)
    if ssd and float(ssd[1]) > 0:
        return False, f"Basalt put {ssd[1]} GiB of experts on the SSD at load"
    borrow = BORROW.search(text)
    if not borrow:
        return None
    cover = COVER.search(text)
    copies, need = (int(cover[1] or cover[2]) if cover else 0), int(borrow[1])
    if copies < need:
        return False, (f"only {copies} of the {need} expert slots a prompt chunk borrows have a copy in RAM; "
                       "every prompt would re-read the rest from the SSD")
    return True, f"{copies} copies in RAM cover the {need} expert slots a prompt chunk borrows"


def answers():
    """Whether the server answers HTTP at all (a 401 for a missing key counts)."""
    try:
        urllib.request.urlopen(URL, timeout=2).close()
        return True
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, OSError):
        return False


def stop(why):
    print(f"\nSSD guard: {why}.\nSSD guard: stopping the server. Free RAM (close apps; `make check` lists what holds it) "
          "and start it again, or use a setup that needs less RAM (`make fit`).", flush=True)
    common.stop_servers()


def watch(logs_before, limit_mib=LIMIT_MIB, done=None):
    """Wait for the server to load, check it, then stop it past `limit_mib` of file reads. Returns when it stops."""
    done = done or threading.Event()
    last, quiet_since = None, None
    while not done.is_set():  # loading: the read counter climbs at GB/s, then stands still and the API answers
        io = common.server_io()["read_bytes"]
        if io and io == last and answers():
            quiet_since = quiet_since or time.time()
            if time.time() - quiet_since >= SETTLE_S:
                break
        else:
            quiet_since = None
        last = io
        time.sleep(POLL_S)
    verdict = load_verdict(added(logs_before))
    if verdict and not verdict[0]:
        return stop(verdict[1])
    base, page0, warned = common.server_io()["read_bytes"], common.pagefile_used_mib(), False
    print(f"\nSSD guard: on ({verdict[1] if verdict else 'reads watched'}); stops the server past {limit_mib} MiB of "
          "file reads.", flush=True)
    while not done.is_set():
        time.sleep(POLL_S)
        names = [p for p in common.processes().values()
                 if os.path.normcase(p).startswith(os.path.normcase(os.path.abspath(common.RUNTIME)) + os.sep)]
        if not names:
            return None
        read_mib = (common.server_io()["read_bytes"] - base) / 2**20
        if read_mib > limit_mib:
            return stop(f"the server read {read_mib:.0f} MiB from files since it loaded")
        now = common.pagefile_used_mib()
        paged = now - page0 if now is not None and page0 is not None else 0
        if paged > PAGED_WARN_MIB and not warned:
            print(f"SSD guard: the page file grew {paged:.0f} MiB since load: Windows is writing RAM to the SSD "
                  "(this server or another program).", flush=True)
            warned = True


def start(limit_mib=LIMIT_MIB):
    """Run the guard beside a server that is about to start."""
    before = engine_logs()
    threading.Thread(target=watch, args=(before, limit_mib), daemon=True).start()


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
        ok = got is not None and got[0] == want
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {got}")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if not common.server_io()["read_bytes"]:
        common.die("no server of this repo is running")
    logs = engine_logs()
    newest = max(logs, key=os.path.getmtime) if logs else None
    watch({p: (0 if p == newest else size) for p, size in logs.items()})  # the running server's start is in the newest log
