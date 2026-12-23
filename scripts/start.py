"""Start a ready-made server by name. No name = daily. Guide: docs/GUIDE.md. The Makefile wraps this (`make daily`).

  python scripts/start.py                                  # daily: Basalt, 256K context, opens its web page
  python scripts/start.py --list                           # every preset and what it is for
  python scripts/start.py --stop                           # stop a server this repo started
  python scripts/start.py low-ram-ssd                      # the only kind that may read the model from the SSD: *-ssd
  python scripts/start.py daily --dry-run                  # print the command only
  python scripts/start.py daily --listen 0.0.0.0           # other devices may connect, with the key it prints
  python scripts/start.py daily --engine-args="--spec 4"   # extra engine flags, after the preset's own
  python scripts/start.py daily --version latest           # another installed Basalt
"""

import argparse
import os
import re
import secrets
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import doctor  # noqa: E402
import serve  # noqa: E402

# --ram-reserve-mib 2048 is Basalt's own default. serve.py raises it when much RAM is free (4.5-8.5% faster writing on
# v0.7.3), but the value is also the limit under which Basalt refuses requests (docs/BIBLE.md B-263), so for daily use
# beside other programs it stays at the default here.
SAFE = "--ram-reserve-mib 2048"
# The no-SSD rule (the user, 2026-12-22): a preset reads its model from the SSD once, to load it, and never while it runs.
# serve.py refuses any other setup and its guard (scripts/ssd_guard.py) stops a server that reads anyway. Only a preset whose
# name ends in "-ssd" may read from it: main() passes serve.py --allow-ssd for those names and no others.
#   daily: the STQ 2.5 v3 pack keeps every expert on the card and its n-gram table sits in RAM (BENCHMARKS 2026-12-21
#     20:04). The prompt chunk (CHUNKS) borrows few enough expert slots for Basalt's RAM copy to cover them. Vision off: an image
#     borrows up to 3.53 GiB of slots, more than that copy.
#   *-ssd: the NVFP4 pack, whose n-gram table (10.7 GiB) fits no 32 GB PC beside its experts: ~30 KiB read per generated token.
NVFP4 = ["--model", "basalt-nvfp4"]
PRESETS = {  # name: (what it is for, serve.py options, engine flags)
    "daily": ("Qwen4 on Basalt, 256K context, text only: the one to use. Never reads the SSD (~18.2 GiB of RAM available to start)",
              ["--mode", "long"], SAFE + " --vision off --open"),
    "long": ("360K context, for prompts of 256K to 350K tokens, text only. Never reads the SSD (~20 GiB of RAM available to start)",
             ["--mode", "max"], "--ram-reserve-mib 1024 --vision off --max-context 368640 --prefill 4096 --open"),
    "low-ram-ssd": ("for 15-18 GiB of RAM available: READS THE SSD, ~30 KiB per generated token", NVFP4 + ["--mode", "long"],
                    SAFE + " --vision off --open"),
    "million-ssd": ("1M context, for prompts past 350K tokens, with image input: READS THE SSD", NVFP4 + ["--mode", "max"],
                    SAFE + " --resident-budget-gib 10 --conversation-cache-min-free-mib 8192 --open"),
}

# daily's prompt chunk and RAM reserve by RAM available at start, largest first: (GiB, --prefill, --ram-reserve-mib). Larger
# chunks read long prompts faster (a 135K prompt: 32.4 s at 2K, 20.4 s at 4K, 14.5 s at 8K, 11.5 s at 16K) but borrow more expert
# slots (899 / 1,352 / 2,257 / 4,210), and Basalt's RAM copy must cover them; the copies left over decide how long a conversation
# can get. Measured on v0.11.0 (BENCHMARKS 2026-12-23): 4K covered at 19.7 GiB (conversations to ~198K tokens) and not at 18.2,
# where 2K with a 1,024 MiB reserve is, to ~190K tokens, at the same writing speed. 8K and 16K: v0.10.0, at 23.5 and 23.4 GiB, not
# at 20.9. Starts differ by ~1 GiB, so the guard checks each one, and a start it stops for its chunk is made again with the next.
CHUNKS = [(23.0, 16384, 2048), (21.5, 8192, 2048), (19.5, 4096, 2048), (0.0, 2048, 1024)]


# Below this a preset isn't worth loading: `daily` had 602 RAM copies to spare at 18.2 GiB of RAM available on 2026-12-23, ~0.6 GiB,
# with every expert on the card; `long` had enough for its whole window at 19.9 (1,923 to 2,088 to spare). For that the card needs 13.7 GiB free (11.8 left 1.84 GiB of experts over the same day); less must be made up
# in RAM.
MIN_RAM_GIB, MIN_VRAM_GIB = {"daily": 18.0, "long": 19.5}, 13.7


def too_little_memory(preset, ram_gib, vram_gib):
    """How many GiB `daily` or `long` lacks before it is worth loading (0 if it may start)."""
    return round(max(0, MIN_RAM_GIB[preset] - ram_gib + max(0, MIN_VRAM_GIB - vram_gib)), 1)


def explain(preset, short, ram_gib, vram_gib):
    print(f"\nNot started: about {short} GiB of memory is missing, and the model would be read from the SSD instead.\n"
          f"  RAM available        {ram_gib:5.1f} GiB, needs ~{MIN_RAM_GIB[preset]}\n"
          f"  video memory free    {vram_gib:5.1f} GiB, needs ~{MIN_VRAM_GIB}")
    for what, apps in (("RAM", doctor.ram_by_app()), ("video memory", doctor.vram_by_app())):
        top = [(n, m) for n, m in apps.most_common(8) if n.lower() not in ("dwm.exe", "memory compression", "svchost.exe")][:5]
        print(f"  most {what + ':':<14}" + ", ".join(f"{n.removesuffix('.exe')} {m / 1024:.1f} GiB" for n, m in top))
    print("Close some of these and run it again; `make check` shows the whole list.")


def chunks_for(avail):
    """The engine flags to try at `avail` GiB of RAM available: the largest chunk whose line it reaches, then every smaller one."""
    first = next(i for i, (gib, _, _) in enumerate(CHUNKS) if avail >= gib)
    return [f" --prefill {chunk} --ram-reserve-mib {reserve}" for _, chunk, reserve in CHUNKS[first:]]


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
    p.add_argument("--version", default="", help="another installed Basalt for this preset: latest (the newest pinned), or a "
                                                 "build's short commit")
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
        options = with_version(a.preset, options, a.version)
        print(f"  on {options[options.index('--runtime') + 1]} (the preset's own: {common.default_pin('basalt')})")
    if a.listen not in ("127.0.0.1", "localhost", "::1") and not a.dry_run:
        options = [*options, "--api-key-file", api_key()]
    chunks = [""]
    if a.preset in MIN_RAM_GIB:
        avail, vram = common.ram_available_gib(), round(common.gpu_free_mib() / 1024, 1)
        if a.preset == "daily" and not re.search(r"--prefill(\s|$)", a.engine_args):
            chunks = chunks_for(avail)
            print(f"  {avail} GiB RAM available:{chunks[0]} (prompt chunk and RAM reserve; smaller ones if Basalt's RAM copy can't cover it)")
        if short := too_little_memory(a.preset, avail, vram):
            explain(a.preset, short, avail, vram)
            if not a.dry_run:
                return 1
    if a.preset.endswith("-ssd"):
        options = [*options, "--allow-ssd"]
    for i, chunk in enumerate(chunks):
        once = flags if i == 0 else flags.replace(" --open", "")  # the web page is open from the first start
        rc = serve.main([*options, "--listen", a.listen, f"--engine-args={once}{chunk} {a.engine_args}".strip(),
                         *(["--dry-run"] if a.dry_run else [])])
        if rc != serve.GUARD_RC["chunk"] or i + 1 == len(chunks):
            return rc
        print(f"SSD guard: starting again with{chunks[i + 1]}.", flush=True)


if __name__ == "__main__":
    sys.exit(main())
