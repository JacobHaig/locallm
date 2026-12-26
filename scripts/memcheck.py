"""Enough memory for a test, before and while it runs (the user, 2026-12-23, after a blue screen in the NVIDIA driver: "Every time you do
these tests, make sure there's always enough memory by using the make check command").

check() runs `make check` (doctor.py) with what the test needs and says no when it isn't there. Watch() then follows free RAM and free video
memory while the test runs and stops this repo's server when either stays under its floor. matrix.py uses both on every start.

The video memory floor: the run that ended in the blue screen had 181 MiB free at its fullest (15,797 of 16,303 MiB in use), the fullest of
129 recent runs. `daily` never left less than 777, and the fullest Basalt run that finished the same night left 391 (BIBLE B-392).

  python scripts/memcheck.py --selftest     # the floors against made-up readings (no server)
"""
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

RAM_FLOOR_GIB, VRAM_FLOOR_MIB = 1.5, 300
GPU_EVERY = 10  # polls between readings of the server's own video memory (Windows' counters take over a second)
POLL_S, LOW_POLLS = 2, 3  # under a floor for this many polls in a row: a short dip doesn't count
OTHERS_VRAM_MIB = 2000  # what other programs may hold when a test starts


def vram_needed_gib():
    """Free video memory a test asks for when it names no figure: all of the card but what the driver keeps (~0.4 GiB) and OTHERS_VRAM_MIB."""
    return round((common.gpu_total_mib() - 400 - OTHERS_VRAM_MIB) / 1024, 1)


def check(ram_gib, vram_gib, max_wait_min, log):
    """Run `make check` for this much free RAM and video memory; wait up to max_wait_min for it. False: the test must not start."""
    deadline, said = time.time() + max_wait_min * 60, False
    while True:
        r = subprocess.run([sys.executable, os.path.join(common.REPO, "scripts", "doctor.py"), "--need-ram", str(ram_gib), "--need-vram", str(vram_gib)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if r.returncode == 0 or not said:
            log("--- make check\n" + (r.stdout + r.stderr).strip())
        if r.returncode == 0:
            return True
        if time.time() >= deadline:
            log(f"NOT RUN: make check doesn't pass for {ram_gib} GiB of RAM and {vram_gib} GiB of video memory")
            return False
        if not said:
            log(f"waiting up to {max_wait_min:g} min for make check to pass")
            said = True
        time.sleep(30)


def readings():
    """(GiB of RAM available, MiB of video memory free; None when nvidia-smi doesn't answer)."""
    vram = common.gpu_free_mib()
    return common.memory_gib()["avail"], vram if vram >= 0 else None


class Watch:
    """Follow memory from now until end(). `lowest` is what the test left at its fullest; `peak` the most this repo's server itself held, with its own
    mean CPU use and that of every other program meanwhile (% of all cores); `why` says why the server was stopped, or is None."""

    def __init__(self, log=print, read=readings, stop=common.stop_servers, poll_s=POLL_S, server=True):
        self.lowest, self.why = {"ram_gib": None, "vram_mib": None}, None
        self.peak, self._server = {"ram_mib": 0, "vram_mib": 0, "shared_vram_mib": 0, "cpu_pct": None, "others_cpu_pct": None}, server
        self._log, self._read, self._stop, self._poll = log, read, stop, poll_s
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        low, polls = 0, 0
        pids = common.server_pids() if self._server else []
        (busy0, all0), cpu0, cpu = common.cpu_busy_s(), common.process_use(pids)[1], 0.0
        while not self._done.wait(self._poll):
            ram, vram = self._read()
            if pids:
                used, cpu = common.process_use(pids)
                self.peak["ram_mib"] = max(self.peak["ram_mib"], used)
                if cpu >= cpu0:  # 0 once the server has ended
                    busy, every = common.cpu_busy_s()
                    self.peak["cpu_pct"] = round(100 * (cpu - cpu0) / max(1, every - all0), 1)
                    self.peak["others_cpu_pct"] = round(100 * max(0, busy - busy0 - (cpu - cpu0)) / max(1, every - all0))
                if polls % GPU_EVERY == 0:
                    gpu = common.gpu_mib(pids) or {}
                    self.peak["vram_mib"] = max(self.peak["vram_mib"], gpu.get("dedicated", 0))
                    self.peak["shared_vram_mib"] = max(self.peak["shared_vram_mib"], gpu.get("shared", 0))
            polls += 1
            for key, now in (("ram_gib", round(ram, 2)), ("vram_mib", vram)):
                if now is not None and (self.lowest[key] is None or now < self.lowest[key]):
                    self.lowest[key] = now
            short = ram < RAM_FLOOR_GIB or (vram is not None and vram < VRAM_FLOOR_MIB)
            low = low + 1 if short else 0
            if low == LOW_POLLS:
                self.why = (f"{ram:.1f} GiB of RAM and {vram} MiB of video memory free (the floors are {RAM_FLOOR_GIB} GiB and {VRAM_FLOOR_MIB} MiB)")
                self._log(f"MEMORY GUARD: {self.why}: stopping the server")
                self._stop()
                return

    def end(self):
        self._done.set()
        self._thread.join(30)
        return self.lowest


def selftest():
    bad = 0
    for name, seq, want in (
            ("daily at its fullest", [(2.3, 777)] * 8, False),
            ("the fullest Basalt run that finished", [(4.3, 391)] * 8, False),
            ("the run before the blue screen", [(5.5, 700), (5.5, 400)] + [(5.5, 181)] * 6, True),
            ("RAM running out", [(2.3, 800)] * 2 + [(1.2, 800)] * 6, True),
            ("a dip of two polls", [(2.3, 800), (1.2, 100), (1.2, 100), (2.3, 800)] * 3, False),
            ("nvidia-smi doesn't answer", [(4.0, None)] * 8, False)):
        left, stops, over = list(seq), [], threading.Event()

        def read():
            if len(left) == 1:
                over.set()
            return left.pop(0) if len(left) > 1 else left[0]

        w = Watch(log=lambda s: None, read=read, stop=lambda: stops.append(1), poll_s=0.01, server=False)
        over.wait(5)
        w.end()
        ok = bool(stops) == bool(w.why) == want
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {'stopped' if stops else 'left running'}, lowest {w.lowest}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else __doc__)
