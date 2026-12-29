"""Check this computer against what the engines here need: free VRAM, RAM and disk, which apps hold them, settings, tools,
what is installed. Read-only; changes nothing, closes nothing.

  python scripts/doctor.py        (make check)
  python scripts/doctor.py --need-ram 18.2 --need-vram 13.6     # GiB: fails unless this much is free (every benchmark asks first, memcheck.py)
"""

import argparse
import collections
import csv
import ctypes
import glob
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

ENGINES = re.compile(r"basalt|llama-server|qwen4_fast|rustingstrata|bel-server|strata", re.I)


def out(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def ram_by_app():
    """Resident memory in MB, summed per program name."""
    total = collections.Counter()
    if c.WIN:
        for row in csv.reader(out("tasklist", "/fo", "csv", "/nh").splitlines()):
            if len(row) == 5:  # "1,234 K" (the separator follows the Windows language)
                total[row[0]] += int("0" + re.sub(r"\D", "", row[4])) / 1024
    else:
        for ln in out("ps", "-eo", "rss=,comm=").splitlines():
            rss, name = ln.split(None, 1)
            total[name] += int(rss) / 1024
    return total


def vram_by_app():
    """Dedicated VRAM in MiB, summed per program name."""
    total = collections.Counter()
    if c.WIN:  # nvidia-smi shows N/A per process under WDDM; Windows' own GPU counters have the numbers
        rows = [r for r in csv.reader(out("typeperf", r"\GPU Process Memory(*)\Dedicated Usage", "-sc", "1").splitlines())
                if len(r) > 1]
        names = {pid: os.path.basename(p) for pid, p in c.processes().items()}
        names |= {int(r[1]): r[0] for r in csv.reader(out("tasklist", "/fo", "csv", "/nh").splitlines()) if len(r) == 5}
        for head, value in zip(rows[0][1:], rows[1][1:]) if len(rows) > 1 else ():
            pid = re.search(r"pid_(\d+)_", head)
            if pid and value.strip():
                total[names.get(int(pid[1]), "pid " + pid[1])] += float(value) / 2**20
    else:
        for ln in out("nvidia-smi", "--query-compute-apps=process_name,used_memory",
                      "--format=csv,noheader,nounits").splitlines():
            name, mib = ln.rsplit(",", 1)
            total[os.path.basename(name)] += int("0" + re.sub(r"\D", "", mib))
    return total


def display_adapters():
    class Device(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint32), ("name", ctypes.c_wchar * 32), ("text", ctypes.c_wchar * 128),
                    ("flags", ctypes.c_uint32), ("id", ctypes.c_wchar * 128), ("key", ctypes.c_wchar * 128)]
    found, i = set(), 0
    d = Device(cb=ctypes.sizeof(Device))
    while ctypes.windll.user32.EnumDisplayDevicesW(None, i, ctypes.byref(d), 0):
        found.add(d.text)
        i += 1
    return found


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--need-ram", type=float, default=0, metavar="GIB", help="fail unless this much RAM is available")
    p.add_argument("--need-vram", type=float, default=0, metavar="GIB", help="fail unless this much video memory is free")
    a = p.parse_args()
    problems = 0

    running = sorted({os.path.basename(p) for p in c.processes().values() if ENGINES.search(os.path.basename(p))})
    if running:
        c.warn(f"an engine is running ({', '.join(running)}): the free VRAM and RAM below are what it left over")
    c.step("GPU")
    g = c.nvidia_smi("name,driver_version,compute_cap,memory.total,memory.used,memory.free")
    if not g:
        c.bad("nvidia-smi not found or no NVIDIA GPU")
        problems += 1
    else:
        c.ok(f"{g[0]}, driver {g[1]}, sm_{g[2].replace('.', '')}, {g[3]} MiB total")
        if g[2] != "12.0":
            c.warn("Not a desktop Blackwell (sm_120). The presets here are tuned for RTX 50-series 16 GB.")
        if int(g[1].split(".")[0]) < 580:
            c.bad("Driver older than R580; Basalt and CUDA 13 need R580+")
            problems += 1
        if int(g[4]) > 1500:
            c.warn(f"{g[4]} MiB VRAM already in use. Every GiB here is a GiB of experts that falls back to RAM.")
            c.warn("Biggest fix: plug the monitor into the motherboard (iGPU) so the RTX card only computes. See docs/TUNING.md.")
        c.ok(f"{g[5]} MiB VRAM free")
        apps = [(n, m) for n, m in vram_by_app().most_common() if m > 50 and not ENGINES.search(n)]
        if apps:
            print("  VRAM held by other apps (close them, or turn off their hardware acceleration)." + (
                "\n  Windows counters: they can add up to more than nvidia-smi shows, as WDDM evicts idle apps' memory:"
                if c.WIN else ""))
            for n, m in apps:
                print(f"    {m:6.0f} MiB  {n}" + ("  (Windows desktop; only the iGPU frees this)" if n == "dwm.exe" else ""))
    if c.WIN:
        other = [a for a in display_adapters() if not re.search("NVIDIA|Basic Display|Virtual", a)]
        if other:
            c.ok("Other display adapter(s): " + ", ".join(other))
        else:
            c.warn("No integrated GPU visible to Windows (disabled in BIOS?). Enabling it lets the desktop leave the RTX "
                   "card's VRAM alone.")

    c.step("System memory")
    m = c.memory_gib()
    if m["total"] < 24:
        c.bad(f"{m['total']:.1f} GiB RAM; the 16 GB recipes need >= 24 GiB (32 recommended)")
        problems += 1
    elif m["avail"] < 18:
        c.warn(f"{m['total']:.1f} GiB RAM, {m['avail']:.1f} GiB available now. `make daily` needs ~18.2 GiB available and most of "
               "the card's VRAM to keep the whole model off the SSD; with less, its guard stops it at start.")
        print("  Apps holding the most RAM (summed per app; close or wait for them, this script never does):")
        for n, mb in ram_by_app().most_common(8):
            print(f"    {mb:6.0f} MB   {n}")
    else:
        c.ok(f"{m['total']:.1f} GiB RAM, {m['avail']:.1f} GiB available now: enough for `make daily` (~18.2 GiB)")
    if c.WIN:
        page = m["commit_limit"] - m["total"]
        if page > 0.1:
            c.ok(f"Page file {page:.1f} GiB; free commit now {m['commit_free']:.1f} GiB")
        else:
            c.warn("No page file. Windows charges pinned RAM and GPU allocations to commit; a load may fail to pin.")
        if m["commit_free"] < 20:
            c.warn("Low free commit. If Basalt reports it cannot pin memory, enlarge the page file.")

    c.step(f"Disk ({c.HOME})")
    os.makedirs(c.HOME, exist_ok=True)
    free, need = shutil.disk_usage(c.HOME).free / 2**30, c.PINS["models"]["basalt-stq-2.5-v3"]["bytes"] / 2**30 + 3
    if free < need and not os.path.exists(c.model_file("basalt-stq-2.5-v3")):
        c.bad(f"{free:.1f} GiB free; the default model needs ~{need:.0f}. Free space or set LOCALLM_HOME to another SSD.")
        problems += 1
    else:
        c.ok(f"{free:.1f} GiB free")
    if "OneDrive" in c.HOME:
        c.bad("LOCALLM_HOME is inside OneDrive; models must not sync. Point it elsewhere.")
        problems += 1

    if c.WIN:
        import winreg
        c.step("Windows settings")
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers") as k:
                c.ok(f"TdrDelay = {winreg.QueryValueEx(k, 'TdrDelay')[0]} s")
        except OSError:
            c.warn("TdrDelay not set (Windows default 2 s). A display-attached GPU can hit a driver timeout during long "
                   "kernels. See docs/TUNING.md.")
        if "SeLockMemoryPrivilege" in out(os.path.join(os.environ["SystemRoot"], "System32", "whoami.exe"), "/priv"):
            c.ok("Lock pages in memory: granted (large pages)")
        else:
            c.warn("'Lock pages in memory' not granted: Basalt falls back to 4 KiB pages (works, slightly slower). See "
                   "docs/TUNING.md.")

    c.step("Tools")
    for t in ("uv", "hf", "curl", "git"):
        where = shutil.which(t)
        if where:
            c.ok(f"{t} -> {where}")
        elif t == "uv":
            c.bad("uv missing (Basalt's Python server needs it): https://docs.astral.sh/uv/getting-started/installation/")
            problems += 1
        else:
            c.warn(f"{t} missing" + ("; install.py falls back to uvx" if t == "hf" else ""))
    c.ok(f"python {sys.version.split()[0]} -> {sys.executable}")
    make = next((shutil.which(m) for m in ("make", "gmake", "mingw32-make") if shutil.which(m)), None)
    (c.ok if make else c.warn)(f"GNU make -> {make}" if make else "GNU make missing: the scripts run without it (see DEPENDENCIES.md)")
    for t, what in (("claude", "make claude"), ("gh", "scripts/save_reports.py")):  # optional
        if not shutil.which(t):
            print(f"  -    {t} not found (only for {what})")

    c.step(f"Installed ({c.HOME})")
    pinned = {p["sha256"]: p["version"] for r, pin in c.PINS["runtimes"].items() if "sha256" in pin
              for p in [{**pin, **c.platform_pin(pin, r)}] if c.WIN or "linux" in pin}
    for d in sorted(glob.glob(os.path.join(c.RUNTIME, "*", ""))):
        r, stamp = os.path.basename(os.path.dirname(d)), c.read_stamp(d)
        if stamp in pinned:
            c.ok(f"{r} {pinned[stamp]}")
        elif os.path.exists(os.path.join(d, "locallm-build.json")):
            c.ok(f"{r} (built here)")
        elif stamp:
            c.warn(f"{r} installed but not a pinned version; re-run install.py")
        elif r != "strata":  # it installs itself: its run configs are listed below
            print(f"  -    {r} has no checksum stamp: unpacked before the scripts did it")
    for r in ("cuda13", c.default_pin("basalt")):
        if not os.path.isdir(os.path.join(c.RUNTIME, r)):
            print(f"  --   {r} not installed")
    for f in sorted(glob.glob(os.path.join(c.RUNTIME, "strata", "run-*.json"))):
        c.ok("strata " + os.path.basename(f)[4:-5])
    for name in c.PINS["models"]:
        if os.path.exists(c.model_file(name)):
            c.ok(f"model {name}")

    if a.need_ram or a.need_vram:
        c.step("Memory for this run")
        for what, have, need in (("RAM available", c.memory_gib()["avail"], a.need_ram), ("video memory free", c.gpu_free_mib() / 1024, a.need_vram)):
            enough = have >= need
            (c.ok if enough else c.bad)(f"{have:.1f} GiB of {what}, {need:.1f} needed")
            problems += not enough

    print("\nNo blocking problems." if not problems else f"\n{problems} blocking problem(s).")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
