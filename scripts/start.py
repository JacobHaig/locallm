"""Start a ready-made server by name. No name = daily. Guide: docs/GUIDE.md. The Makefile wraps this (`make daily`).

  python scripts/start.py                                  # daily: Basalt, 256K context, opens its web page
  python scripts/start.py muse                             # another model; it takes the place of the one that is running
  python scripts/start.py --list                           # every preset, the memory it needs, and whether it fits now
  python scripts/start.py --stop                           # stop a server this repo started
  python scripts/start.py low-ram-ssd                      # the only kind that may read the model from the SSD: *-ssd
  python scripts/start.py daily --dry-run                  # print the command only
  python scripts/start.py daily --listen 0.0.0.0           # other devices may connect, with the key it prints
  python scripts/start.py daily --engine-args="--spec 4"   # extra engine flags, after the preset's own
  python scripts/start.py daily --version latest           # another installed Basalt
  python scripts/start.py muse --think 8192                # at most 8,192 thinking tokens before the answer; off: answer directly; free: no limit
  python scripts/start.py daily --idle 60                  # unload the model after an hour without a request (default 15 minutes; 0: never)
"""

import argparse
import json
import os
import re
import secrets
import socket
import sys
import time
from typing import NamedTuple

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


class Preset(NamedTuple):
    what: str
    options: list  # serve.py's
    flags: str  # the engine's
    ram_gib: float = 0  # that must be free to start: RAM and video memory
    vram_gib: float = 0


# Memory needs. daily had 602 RAM copies to spare at 18.2 GiB of RAM available on 2026-12-23, ~0.6 GiB, with every expert on the card;
# long had enough for its whole window at 19.9 (1,923 to 2,088 to spare). For that the card needs 13.7 GiB free (11.8 left 1.84 GiB of experts
# over the same day). The others sit on the card: their need is the most they took on 2026-12-25 (docs/benchmarks/2026-12-25-small-models/summary.py) and
# 0.3 to 0.9 GiB to spare. Speeds in the texts are that run's mean write tok/s over the six usual tasks (daily: 2026-12-23).
# Bonsai and Ornith think for as long as they may: 15 of 24 answers with reasoning on held no code after 24,000 tokens. With this limit all 24 did
# (2026-12-25, BIBLE B-405).
THINK = "--reasoning-budget 8192"


# A model cut off at its limit can go on thinking in its answer (MiniCPM5: 3 of 12 programs at 8,192 tokens, both Tetris answers at 2,048). With this
# sentence, which llama.cpp then adds, it mostly doesn't (2026-12-26, B-412). Muse on Basalt never did, with nothing added.
CLOSING = "\n\nI have thought about this long enough; time to give my answer.\n"


def think_flags(engine, think, model=None):
    """The engine's flags for --think: off (the model's lowest level), free, or a number of tokens. A request that asks for its own reasoning effort still gets it,
    except from Inkling with off: it thinks at effort 0 too, so a limit of 0 tokens stops it, for every request (BIBLE B-426)."""
    if not re.fullmatch(r"off|free|[1-9]\d*", think):
        common.die(f"THINK is off, free, or a number of tokens, not {think!r}")
    if engine == "basalt":
        return {"off": "--reasoning-effort none", "free": "--reasoning-budget-tokens 0"}.get(think, f"--reasoning-budget-tokens {think} --reasoning-wrap-up bare")
    if engine == "l0xre" and think not in ("off", "free"):
        common.die("L0xRE ignores a limit on thinking (asked for 8,192 tokens, it thought for up to 25,800: BIBLE B-436). THINK=off or no THINK works here; "
                   f"`make muse-gguf THINK={think}` keeps to the limit")
    if think == "off" and model and model.startswith("inkling"):
        return "--reasoning-effort none --reasoning-budget 0"
    lowest = common.lowest_effort(model) if model else "none"
    return {"off": "--reasoning off --reasoning-effort none" if lowest == "none" else f"--reasoning-effort {lowest}", "free": "--reasoning-budget -1"}.get(think, f"--reasoning-budget {think}")


def gguf(model, stack="llamacpp"):
    return ["--stack", stack, "--model", model, "--mode", "long"]


PRESETS = {
    "daily": Preset("Qwen4, 256K context, text only: the fastest (679 write tok/s, 499 with reasoning), and it takes most of the PC's memory",
                    ["--mode", "long"], SAFE + " --vision off --open", 18.0, 13.7),
    "long": Preset("Qwen4 with 360K context, for prompts of 256K to 350K tokens, text only",
                   ["--mode", "max"], "--ram-reserve-mib 1024 --vision off --max-context 368640 --prefill 4096 --open", 19.5, 13.7),
    "muse": Preset("Muse Glimmer 1.5, up to 132K context: first of these on the leaderboards; 310 write tok/s, 215 with reasoning",
                   ["--model", "muse15-stq-2.5", "--mode", "long"], "--kv int8 --vram-reserve-mib 700 --open", 7.5, 13.9),
    "muse-gguf": Preset("Muse in a smaller file, 64K or 128K context, on any NVIDIA card: from 9.8 GiB of it at 75 write tok/s; with 13 GiB free its drafter makes that ~200",
                        gguf("muse15-gguf-iq2s"), "", 7, 10.5),
    "muse-l0xre": Preset("Muse in L0xRE's own file, 64K context: 11.2 GiB of the card at 235 write tok/s, RTX 30 cards and newer",
                         ["--stack", "l0xre", "--model", "muse15-l0xre-low", "--mode", "fast"], "", 5, 11.7),
    "minicpm": Preset("MiniCPM5 15B, 128K context: the fastest small one (420 write tok/s, 294 with reasoning), low on the leaderboards",
                      gguf("minicpm5-15b-q4km"), "", 5, 13.2),
    "bonsai": Preset("Ternary Bonsai 2.5 27B, 128K context: 229 write tok/s, 166 with reasoning, which stops at 8,192 tokens",
                     gguf("bonsai25-ptq1", "prism"), THINK, 5, 14.5),
    "inkling": Preset("Inkling 2 Mini, 64K context, 10.9 GiB of the card: 175 write tok/s, 170 with reasoning; it thinks unless you say THINK=off",
                      gguf("inkling2-mini-ora-2.6"), "-c 65536 -fitt 512 --moe-cache-mib 0 -tb 2 -tbd 2", 5, 11.5),
    "ornith": Preset("Ornith 1.5 9B, 128K context: takes the least video memory; 113 write tok/s; reasoning stops at 8,192 tokens",
                     gguf("ornith15-9b-q6k"), THINK, 5, 10.0),
    "low-ram-ssd": Preset("Qwen4 for 15-18 GiB of RAM available: READS THE SSD, ~30 KiB per generated token", NVFP4 + ["--mode", "long"],
                          SAFE + " --vision off --open"),
    "million-ssd": Preset("Qwen4 with 1M context, for prompts past 350K tokens, with image input: READS THE SSD", NVFP4 + ["--mode", "max"],
                          SAFE + " --resident-budget-gib 10 --conversation-cache-min-free-mib 8192 --open"),
}
# The engines' own idle unload, in seconds. It frees the card and the RAM; the next request loads the model again, which reads its file once
# (the user, 2026-12-25: "we can unload it if that is an option"). scripts/ssd_guard.py tells that load from a running model that reads.
IDLE_FLAG = {"basalt": "--idle-unload", "llamacpp": "--sleep-idle-seconds", "prism": "--sleep-idle-seconds", "l0xre": "--sleep-idle-seconds"}
RUNNING = os.path.join(common.HOME, "running.json")  # the preset that runs now, and this script's process id

# daily's prompt chunk and RAM reserve by RAM available at start, largest first: (GiB, --prefill, --ram-reserve-mib). Larger
# chunks read long prompts faster (a 135K prompt: 32.4 s at 2K, 20.4 s at 4K, 14.5 s at 8K, 11.5 s at 16K) but borrow more expert
# slots (899 / 1,352 / 2,257 / 4,210), and Basalt's RAM copy must cover them; the copies left over decide how long a conversation
# can get. Measured on v0.11.0 (BENCHMARKS 2026-12-23): 4K covered at 19.7 GiB (conversations to ~198K tokens) and not at 18.2,
# where 2K with a 1,024 MiB reserve is, to ~190K tokens, at the same writing speed. 8K and 16K: v0.10.0, at 23.5 and 23.4 GiB, not
# at 20.9. Starts differ by ~1 GiB, so the guard checks each one, and a start it stops for its chunk is made again with the next.
CHUNKS = [(23.0, 16384, 2048), (21.5, 8192, 2048), (19.5, 4096, 2048), (0.0, 2048, 1024)]


# muse's context window follows the video memory free at start. Basalt refuses a window that doesn't fit and says what it needs: 1,861 MiB and
# 6.87 KiB a token (2,136 MiB for 40,960 tokens, 2,299 for 65,536, 2,768 for 135,168), beside 11,842 to 11,981 MiB for the model and its
# reserve. 100 MiB are left over. Tested at 14.5, 14.2 and 13.9 GiB free on 2026-12-25 (docs/benchmarks/2026-12-25-small-models/window_test.py).
FULL_WINDOW = {"muse": 135168}
# muse-gguf by the GiB of the card that are free: (from, context window, with its drafter). It took 12.7 and 12.2 GiB with the drafter at ~200 write tok/s,
# 10.4 and 9.8 without it at 75 (2026-12-26, BIBLE B-417)
STEPS = {"muse-gguf": [(13.4, 131072, True), (13.0, 65536, True), (11.1, 131072, False), (0, 65536, False)]}
BESIDE_WINDOW_MIB, WINDOW_KIB_PER_TOKEN = 11981 + 1861 + 100, 6.87


def window_for(name, vram_mib):
    """The largest context window, in steps of 8,192 tokens, that fits `vram_mib` of free video memory; at least 32,768."""
    tokens = (vram_mib - BESIDE_WINDOW_MIB) * 1024 / WINDOW_KIB_PER_TOKEN
    return FULL_WINDOW[name] if tokens >= FULL_WINDOW[name] else max(32768, int(tokens // 8192) * 8192)


def too_little_memory(name, ram_gib, vram_gib):
    """How many GiB a preset lacks before it is worth loading (0 if it may start). Qwen4's experts can sit in RAM where the card has no
    room for them; the other models sit on the card."""
    p = PRESETS[name]
    ram, vram = p.ram_gib - ram_gib, max(0, p.vram_gib - vram_gib)
    return round(max(0, ram + vram) if name in ("daily", "long") else max(0, ram) + vram, 1)


def explain(name, short, ram_gib, vram_gib):
    print(f"\nNot started: about {short} GiB of memory is missing, and nothing here makes up for it by reading the SSD.\n"
          f"  RAM available        {ram_gib:5.1f} GiB, needs ~{PRESETS[name].ram_gib}\n"
          f"  video memory free    {vram_gib:5.1f} GiB, needs ~{PRESETS[name].vram_gib}")
    for what, apps in (("RAM", doctor.ram_by_app()), ("video memory", doctor.vram_by_app())):
        top = [(n, m) for n, m in apps.most_common(8) if n.lower() not in ("dwm.exe", "memory compression", "svchost.exe")][:5]
        print(f"  most {what + ':':<14}" + ", ".join(f"{n.removesuffix('.exe')} {m / 1024:.1f} GiB" for n, m in top))
    fits = [n for n, p in PRESETS.items() if p.vram_gib and not too_little_memory(n, ram_gib, vram_gib)]
    print("Close some of these and run it again (`make check` shows the whole list)"
          + (f", or start one that fits now: {', '.join('make ' + n for n in fits)}." if fits else "."))


def chunks_for(avail):
    """The engine flags to try at `avail` GiB of RAM available: the largest chunk whose line it reaches, then every smaller one."""
    first = next(i for i, (gib, _, _) in enumerate(CHUNKS) if avail >= gib)
    return [f" --prefill {chunk} --ram-reserve-mib {reserve}" for _, chunk, reserve in CHUNKS[first:]]


def last_started():
    """{preset, pid} of the preset that was started last, running or not."""
    try:
        with open(RUNNING, encoding="utf-8") as f:
            r = json.load(f)
        return {"preset": r["preset"], "pid": r["pid"]}
    except (OSError, ValueError, KeyError, TypeError):
        return {"preset": None, "pid": None}


def claim(preset):
    with open(RUNNING, "w", encoding="utf-8") as f:
        json.dump({"preset": preset, "pid": os.getpid()}, f)


def running():
    """The preset that runs now, or None."""
    last = last_started()
    alive = "python" in os.path.basename(common.processes().get(last["pid"], "")).lower()
    return last["preset"] if alive and common.server_pids() else None


def list_presets():
    ram, vram, now = common.ram_available_gib(), common.gpu_free_mib() / 1024, running()
    if pids := common.server_pids():  # another preset takes its place, so what it holds counts as free
        ram, vram = round(ram + common.process_use(pids)[0] / 1024, 1), vram + (common.gpu_mib(pids) or {"dedicated": 0})["dedicated"] / 1024
    vram = round(vram, 1)
    print(f"Free{' once ' + (now or 'the running server') + ' stops' if pids else ' now'}: {ram} GiB of RAM, {vram} GiB of video memory\n")
    print(f"{'preset':<13}{'RAM':>6}{'video':>7}  {'fits':<16}what it is")
    for name, p in PRESETS.items():
        short = too_little_memory(name, ram, vram) if p.vram_gib else None
        fits = "running" if name == now else "-" if short is None else f"{short} GiB short" if short else "yes"
        print(f"{name:<13}{p.ram_gib or '-':>6}{p.vram_gib or '-':>7}  {fits:<16}{p.what}")
    print("\nRAM and video: GiB that must be free to start. Start one with `make <preset>`: it takes the place of the one that is running.")


def make_way(name):
    """Free port 8090: stop the preset that holds it. A server something else started (a benchmark) stays."""
    def taken():
        with socket.socket() as s:
            return s.connect_ex(("127.0.0.1", 8090)) == 0

    if not taken():
        return
    if not (old := running()):
        common.die("port 8090 is in use by a server that no preset started (a benchmark?). Stop it first: Ctrl+C in its window, or make stop")
    print(f"Stopping {old}; {name} takes its place.")
    claim(name)  # before the stop: the old preset's script sees that it was replaced and ends without an error
    common.stop_servers()
    end = time.time() + 30
    while (taken() or common.server_pids()) and time.time() < end:
        time.sleep(1)
    time.sleep(3)  # Windows hands the video memory back a moment later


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
    p.add_argument("--think", default="", help="off, free, or the most tokens the model may think before it answers (default: the preset's own)")
    p.add_argument("--idle", type=float, default=15, help="minutes without a request before the model leaves memory (0: never)")
    a = p.parse_args()
    if a.list:
        list_presets()
        return 0
    if a.stop:
        stopped = common.stop_servers()
        print("stopped " + ", ".join(stopped) if stopped else "No server of this repo is running.")
        return 0
    if not a.dry_run:
        make_way(a.preset)
    what, options, flags, needs_ram, _ = PRESETS[a.preset]
    print(f"Preset {a.preset}: {what}")
    engine = options[options.index("--stack") + 1] if "--stack" in options else "basalt"
    if a.idle:
        flags += f" {IDLE_FLAG[engine]} {round(a.idle * 60)}"
        print(f"  unloads after {a.idle:g} minutes without a request; the next one loads it again (IDLE=0 keeps it loaded)")
    if a.think:
        flags += " " + (thinking := think_flags(engine, a.think, options[options.index("--model") + 1] if "--model" in options else None))
        if re.search(r"--reasoning-budget \d", thinking):
            os.environ["LLAMA_ARG_THINK_BUDGET_MESSAGE"] = CLOSING
        print(f"  thinking: {a.think}" + (" tokens at most" if a.think.isdigit() else "") + ", for requests that don't say")
    if a.version:
        options = with_version(a.preset, options, a.version)
        print(f"  on {options[options.index('--runtime') + 1]} (the preset's own: {common.default_pin('basalt')})")
    if a.listen not in ("127.0.0.1", "localhost", "::1") and not a.dry_run:
        options = [*options, "--api-key-file", api_key()]
    chunks = [""]
    if needs_ram:
        avail, vram = common.ram_available_gib(), round(common.gpu_free_mib() / 1024, 1)
        if a.preset == "daily" and not re.search(r"--prefill(\s|$)", a.engine_args):
            chunks = chunks_for(avail)
            print(f"  {avail} GiB RAM available:{chunks[0]} (prompt chunk and RAM reserve; smaller ones if Basalt's RAM copy can't cover it)")
        if a.preset in FULL_WINDOW and "--max-context" not in a.engine_args:
            window, full = window_for(a.preset, common.gpu_free_mib()), FULL_WINDOW[a.preset]
            chunks = [f" --max-context {window}"]
            more = f"; close programs that use the card for up to {full:,}" if window < full else ""
            print(f"  {vram} GiB of video memory free: a context window of {window:,} tokens{more}")
        if a.preset in STEPS:
            _, window, drafter = next(s for s in STEPS[a.preset] if vram >= s[0])
            flags += f" -c {window}" + ("" if drafter or "--spec-type" in a.engine_args else " --spec-type none")
            print(f"  {vram} GiB of video memory free: a context window of {window:,} tokens"
                  + ("" if drafter else f", without its drafter, at less than half the speed (with it from {min(f for f, _, d in STEPS[a.preset] if d)} GiB)"))
        if short := too_little_memory(a.preset, avail, vram):
            explain(a.preset, short, avail, vram)
            if not a.dry_run:
                return 1
    if a.preset.endswith("-ssd"):
        options = [*options, "--allow-ssd"]
    if not a.dry_run:
        claim(a.preset)
    for i, chunk in enumerate(chunks):
        once = flags if i == 0 else flags.replace(" --open", "")  # the web page is open from the first start
        rc = serve.main([*options, "--listen", a.listen, f"--engine-args={once}{chunk} {a.engine_args}".strip(),
                         *(["--dry-run"] if a.dry_run else [])])
        if rc != serve.GUARD_RC["chunk"] or i + 1 == len(chunks):
            return 0 if last_started()["pid"] != os.getpid() and not a.dry_run else rc  # another start took its place
        print(f"SSD guard: starting again with{chunks[i + 1]}.", flush=True)


if __name__ == "__main__":
    sys.exit(main())
