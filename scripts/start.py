"""Start a ready-made server by name. No name = daily. Guide: docs/GUIDE.md. The Makefile wraps this (`make daily`).

  python scripts/start.py                                  # daily: Basalt v0.10.0, 256K context, opens its web page
  python scripts/start.py --list                           # every preset and what it is for
  python scripts/start.py --stop                           # stop a server this repo started
  python scripts/start.py betelgeuse
  python scripts/start.py daily --dry-run                  # print the command only
  python scripts/start.py daily --listen 0.0.0.0           # other devices may connect, with the key it prints
  python scripts/start.py daily --engine-args="--vision off"   # extra engine flags, after the preset's own
  python scripts/start.py strict --version latest          # a Basalt preset on another installed version
  python scripts/start.py strict                           # nothing read from the SSD; stops itself if it would
"""

import argparse
import os
import re
import secrets
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import serve  # noqa: E402
import ssd_guard  # noqa: E402

# --ram-reserve-mib 2048 is Basalt's own default. serve.py raises it when much RAM is free (4.5-8.5% faster writing on
# v0.7.3), but the value is also the limit under which Basalt refuses requests (docs/BIBLE.md B-263), so for daily use
# beside other programs it stays at the default here.
SAFE = "--ram-reserve-mib 2048"
V8 = ["--runtime", "basalt-v0.8.0"]
# v0.10.0 since 2026-12-21: 11% / 9% faster writing than v0.8.0, 40 of 40 games without a loop, the same accuracy
# (docs/BENCHMARKS.md 2026-12-21 09:50 and 17:14). `million` stays on v0.8.0 until v0.10.0 has run at 1M here.
V10 = ["--runtime", "basalt-v0.10.0"]
PRESETS = {  # name: (what it is for, serve.py options, engine flags)
    "daily": ("Basalt v0.10.0, 256K context: the one to use", V10 + ["--mode", "long"], SAFE + " --open"),
    "low-ram": ("daily without image input: for 15-16 GiB of free RAM", V10 + ["--mode", "long"],
                SAFE + " --vision off --open"),
    "million": ("Basalt v0.8.0, 1M context: only for prompts past 256K tokens", V8 + ["--mode", "max"],
                SAFE + " --conversation-cache-min-free-mib 8192 --open"),
    # The no-SSD rule (BENCHMARKS 2026-12-21 20:04): the STQ 2.5 v3 pack keeps every expert on the card, its n-gram table sits
    # in RAM, and the prompt chunk (STRICT_CHUNKS) borrows few enough expert slots for Basalt's RAM copy to cover them.
    # Vision off: an image borrows up to 3.53 GiB of slots, more than that copy. Runs with scripts/ssd_guard.py.
    "strict": ("Basalt v0.10.0, Qwen4 STQ 2.5 v3, 256K: reads nothing from the SSD and stops if it would (~19 GiB free RAM)",
               V10 + ["--mode", "long", "--model", "basalt-stq-2.5-v3"],
               SAFE + " --ple-io ram --vision off --open"),
    "stable": ("Basalt v0.7.3, 256K context: the fallback, tested far more here", ["--mode", "long"], SAFE),
    "betelgeuse": ("Betelgeuse v0.10.0, 64K context: for GGUF files", ["--stack", "betelgeuse", "--mode", "fast"], ""),
    "betelgeuse-long": ("Betelgeuse v0.10.0, 144K context", ["--stack", "betelgeuse", "--mode", "long"], ""),
    "strata": ("Strata v0.2.32, 256K context", ["--stack", "strata", "--mode", "long"], ""),
    "strata-64k": ("Strata v0.2.32, 64K context: writes short answers faster than at 256K",
                   ["--stack", "strata", "--mode", "fast"], ""),
}

GUARDED = {"strict"}  # presets that run with scripts/ssd_guard.py
# strict's prompt chunk by RAM available at start, largest first. Larger chunks read long prompts faster (a 135K prompt:
# 21.2 s at 4K, 14.5 s at 8K, 11.5 s at 16K) but borrow more expert slots (1,352 / 2,257 / 4,210), and Basalt's RAM copy
# must cover them (BENCHMARKS 2026-12-22 01:08). Measured with vision off: 16K covered at 23.4 GiB and not at 20.9, 8K at
# 23.5, 4K at 19.8, 2K at 18.8; with vision on two 8K starts at 22 GiB got 1,059 and 3,224 copies for 2,257. Starts differ
# that much, so the guard checks each one, and a start it stops for its chunk is made again with the next smaller one.
STRICT_CHUNKS = [(23.0, 16384), (21.5, 8192), (0.0, 4096), (0.0, 2048)]


def strict_chunks(avail):
    """The chunks to try at `avail` GiB of RAM available: the largest whose line it reaches, then every smaller one."""
    first = next(i for i, (gib, _) in enumerate(STRICT_CHUNKS) if avail >= gib)
    return [chunk for _, chunk in STRICT_CHUNKS[first:]]


def with_version(preset, options, version):
    """A Basalt preset's serve.py options with another installed version in place of its own."""
    if "--stack" in options:
        common.die(f"VERSION picks a Basalt version, and {preset} runs another engine")
    built = f"basalt-{version}"  # a source build (scripts/build_basalt.py) is installed but not pinned as a release
    runtime = built if os.path.isdir(os.path.join(common.RUNTIME, built)) else common.resolve_pin("basalt", version)
    if not os.path.isdir(os.path.join(common.RUNTIME, runtime)):
        common.die(f"{runtime} is not installed: make install-basalt VERSION={version} MODEL=none")
    i = options.index("--runtime") if "--runtime" in options else len(options)
    return [*options[:i], "--runtime", runtime, *options[i + 2:]]


def api_key():
    """The key file for servers other devices can reach, made on first use."""
    if not os.path.exists(common.API_KEY):
        os.makedirs(common.HOME, exist_ok=True)
        with open(os.open(common.API_KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(32))
    print(f"Other devices can connect. They need the key in {common.API_KEY}")
    return common.API_KEY


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("preset", nargs="?", default="daily", choices=PRESETS)
    p.add_argument("--list", action="store_true")
    p.add_argument("--stop", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--listen", default="127.0.0.1")
    p.add_argument("--engine-args", default="")
    p.add_argument("--version", default="", help="another installed Basalt for this preset: v0.8.0, latest (the newest pinned), "
                                                 "or a build's commit (431e079)")
    p.add_argument("--ssd-guard", action="store_true", help="stop the server if it reads from the SSD (on for strict)")
    a = p.parse_args()
    if a.list:
        for name, (what, _, _) in PRESETS.items():
            print(f"{name:<16} {what}")
        return 0
    if a.stop:
        stopped = common.stop_servers()
        print("stopped " + ", ".join(stopped) if stopped else "No server of this repo is running.")
        return 0
    if not a.dry_run:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", 8090)) == 0:
                common.die("port 8090 is in use: a server is already running. Stop it first: Ctrl+C in its window, or make stop")
    what, options, flags = PRESETS[a.preset]
    print(f"Preset {a.preset}: {what}")
    if a.version:
        own, options = options, with_version(a.preset, options, a.version)
        if options != own:
            print(f"  on {options[options.index('--runtime') + 1]}, not the version this preset was measured with")
    if a.listen not in ("127.0.0.1", "localhost", "::1") and not a.dry_run:
        options = [*options, "--api-key-file", api_key()]
    chunks = [""]
    if a.preset == "strict" and not re.search(r"--prefill(\s|$)", a.engine_args):
        avail = common.ram_available_gib()
        chunks = [f" --prefill {n}" for n in strict_chunks(avail)]
        print(f"  {avail} GiB RAM available:{chunks[0]} (prompt chunk; a smaller one if Basalt's RAM copy can't cover it)")
    guarded = (a.ssd_guard or a.preset in GUARDED) and not a.dry_run
    stack = options[options.index("--stack") + 1] if "--stack" in options else "basalt"
    if guarded and stack in ("betelgeuse", "llamacpp", "l0xre"):
        common.die(f"the SSD guard can't watch {stack}: it maps its GGUF, and llama.cpp read the n-gram table from it with "
                   "none of the reads in its counters (BIBLE B-341)")
    for i, chunk in enumerate(chunks):
        guard = ssd_guard.start() if guarded else {}
        once = flags if i == 0 else flags.replace(" --open", "")  # the web page is open from the first start
        rc = serve.main([*options, "--listen", a.listen, f"--engine-args={once}{chunk} {a.engine_args}".strip(),
                         *(["--dry-run"] if a.dry_run else [])])
        if guard:
            guard["thread"].join(10)  # it notices the server is gone within a poll
        if guard.get("stopped") != "chunk" or i + 1 == len(chunks):
            return rc
        print(f"SSD guard: starting again with{chunks[i + 1]}.", flush=True)


if __name__ == "__main__":
    sys.exit(main())
