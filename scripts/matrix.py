"""Benchmark every stack x mode x reasoning setting in one go.

For each config: start scripts/serve.py, run the short workloads, the one-shot 3D Snake game and the agent task
(read a ~24K-token codebase, write a feature) with reasoning off and then on, measure prompt-read speed at several
sizes, stop the server, move on.

    python scripts/matrix.py --configs nvfp4:fast,nvfp4:long     # about 20 minutes per config
    python scripts/matrix.py --configs nvfp4:long --workloads agent --no-prefill --merge   # add one workload
    python scripts/matrix.py --configs nvfp4:long --engine-args "--vram-reserve-mib 512" --tag @r512

--merge adds to the configs already in matrix.json instead of replacing them, and records each session's
conditions (free VRAM/RAM, time) under "sessions". Every start runs `make check` first and doesn't happen without
enough free memory; a run whose memory falls under memcheck.py's floors is stopped. --tag stores the run under "<config><tag>".

Writes <out>/matrix.json, <out>/matrix.md, the game code each run wrote (<out>/games/) and server logs.
Close GPU-heavy apps and stop training jobs first: the numbers depend on free VRAM.
"""

import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import awake  # noqa: E402
import bench  # noqa: E402
import common  # noqa: E402
import evals  # noqa: E402
import memcheck  # noqa: E402
import serve  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://127.0.0.1:8090/v1"

# Prompt sizes stay under each mode's context window.
CONFIGS = {
    "basalt:fast": {"stack": "basalt", "model": "basalt-stq-3.0", "mode": "fast", "prefill": [4096, 16384, 32768, 60000]},
    "basalt:mtp": {"stack": "basalt", "model": "basalt-stq-3.0", "mode": "mtp", "prefill": [4096, 16384, 32768, 60000]},
    "basalt:long": {"stack": "basalt", "model": "basalt-stq-3.0", "mode": "long", "prefill": [4096, 32768, 131072, 250000]},
    "nvfp4:fast": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "fast", "prefill": [4096, 16384, 32768, 60000]},
    "nvfp4:mtp": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "mtp", "prefill": [4096, 16384, 32768, 60000]},
    "nvfp4:long": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "long", "prefill": [4096, 32768, 131072]},
    "stq4:long": {"stack": "basalt", "model": "basalt-stq-4.0", "mode": "long", "prefill": [4096, 32768, 131072]},
    "stq25:long": {"stack": "basalt", "model": "basalt-stq-2.5-v3", "mode": "long", "prefill": [4096, 32768, 131072]},
    "stq25:max": {"stack": "basalt", "model": "basalt-stq-2.5-v3", "mode": "max", "prefill": [131072, 524288, 950000]},
    "inkling:long": {"stack": "basalt", "model": "inkling2-mini-nvfp4", "mode": "long", "prefill": [4096, 32768, 131072]},
    # Muse: dense 30B, the 3.0 pack whole on the card only without its drafter (research); int8 KV, as Basalt's Muse guide
    # advises for the STQ packs ("to preserve STQ fidelity")
    "muse3:long": {"stack": "basalt", "model": "muse15-stq-3.0", "mode": "long",
                   "engine_args": "--kv int8 --spec 0 --max-context 163840", "prefill": [4096, 32768, 131072]},
    # STQ 2.5 keeps its drafter: at 163,840 tokens it needed 3,352 MiB with 3,215 left after Muse's 1 GiB spare (2026-12-21);
    # 135,168 still takes the 131K read, and 700 MiB is the spare Basalt keeps for Qwen4 on Windows
    "muse25:long": {"stack": "basalt", "model": "muse15-stq-2.5", "mode": "long",
                    "engine_args": "--kv int8 --max-context 135168 --vram-reserve-mib 700", "prefill": [4096, 32768, 131072]},
    "nvfp4:max": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "max", "prefill": [4096, 131072, 524288, 950000]},  # the record generator overshoots ~7% at 1M
    "qwen4fast:fast": {"stack": "qwen4fast", "model": "qwen4fast-iq3xxs", "mode": "fast", "prefill": [4096, 16384, 32768, 60000]},
    "qwen4fast:long": {"stack": "qwen4fast", "model": "qwen4fast-iq3xxs", "mode": "long", "prefill": [4096, 32768, 131072, 250000]},
    "llamacpp:fast": {"stack": "llamacpp", "model": "gguf-iq4xs", "mode": "fast", "prefill": [4096, 16384, 30000]},
    "llamacpp:long": {"stack": "llamacpp", "model": "gguf-iq4xs", "mode": "long", "prefill": [4096, 32768, 120000]},
    # GGUF head-to-head (2026-12-14): every engine on the same Unsloth UD-IQ4_XS file, 64K context. --load-mode none:
    # with mmap the mapped file stays in the working set (15.6 GB) and pages on a 10-17 GB-available desktop.
    "llamacpp:h2h": {"stack": "llamacpp", "model": "gguf-iq4xs", "mode": "fast", "engine_args": "-c 65536 --load-mode none", "prefill": [4096, 32768, 60000]},
    # Inkling 2 Mini for cards Basalt doesn't run on (RTX 20-40): 3.4B active, no n-gram table, experts split over card and RAM
    "inkling-gguf:64k": {"stack": "llamacpp", "model": "inkling2-mini-gguf-iq4xs", "mode": "fast", "engine_args": "-c 65536", "prefill": [4096, 32768, 60000]},
    "inkling-gguf3:64k": {"stack": "llamacpp", "model": "inkling2-mini-gguf-iq3s", "mode": "fast", "engine_args": "-c 65536", "prefill": [4096, 32768, 60000]},
    # Models that take about half of what `daily` does, or less (2026-12-25), with a 128K window
    "bonsai:long": {"stack": "prism", "model": "bonsai25-ptq1", "mode": "long", "prefill": [32768, 120000]},
    "bonsai-q2:long": {"stack": "llamacpp", "model": "bonsai25-q2", "mode": "long", "prefill": [32768, 120000]},
    "ornith:long": {"stack": "llamacpp", "model": "ornith15-9b-q6k", "mode": "long", "prefill": [32768, 120000]},
    "minicpm:long": {"stack": "llamacpp", "model": "minicpm5-15b-q4km", "mode": "long", "prefill": [32768, 120000]},
    "nanbeige:long": {"stack": "llamacpp", "model": "nanbeige43-3b-q6k", "mode": "long", "prefill": [32768, 120000]},
    "inkling-gguf3x:long": {"stack": "llamacpp", "model": "inkling2-mini-gguf-iq3xxs", "mode": "long", "prefill": [32768, 120000]},
    # The models that were only looked at before (2026-12-26)
    "muse-gguf2:long": {"stack": "llamacpp", "model": "muse15-gguf-iq2s", "mode": "long", "prefill": [32768, 120000]},
    "muse-gguf3:long": {"stack": "llamacpp", "model": "muse15-gguf-iq3xxs", "mode": "long", "prefill": [32768, 120000]},
    "inkling-ora:64k": {"stack": "llamacpp", "model": "inkling2-mini-ora-2.6", "mode": "fast", "engine_args": "-c 65536", "prefill": [32768, 60000]},
    "inkling-q2:64k": {"stack": "llamacpp", "model": "inkling2-mini-gguf-q2kxl", "mode": "fast", "engine_args": "-c 65536", "prefill": [32768, 60000]},
    "mistral5:64k": {"stack": "llamacpp", "model": "mistral5-nano-gguf-iq2xxs", "mode": "fast", "engine_args": "-c 65536", "prefill": [32768, 60000]},
    "muse-l0xre:64k": {"stack": "l0xre", "model": "muse15-l0xre-low", "mode": "fast", "prefill": [32768, 60000]},
    "muse-l0xre2:64k": {"stack": "l0xre", "model": "muse15-l0xre-low-v2", "mode": "fast", "prefill": [32768, 60000]},  # needs L0xRE v0.3.0 or newer
    # Found by the owner's agent for posts on X (2026-12-29)
    "cascade:64k": {"stack": "llamacpp", "model": "cascade3-q2", "mode": "fast", "engine_args": "-c 65536", "prefill": [32768, 60000]},
    "neutrino:64k": {"stack": "fermion", "model": "neutrino-2", "mode": "fast", "prefill": [32768, 60000]},
    "swift:long": {"stack": "basalt", "model": "swift-qwen4-iq2s", "mode": "long", "prefill": [32768, 131072]},
    "rstrata:h2h": {"stack": "rstrata", "model": "gguf-iq4xs", "mode": "fast", "prefill": [4096, 32768, 60000]},
    "l0xre:h2h": {"stack": "l0xre", "model": "gguf-iq4xs", "mode": "fast", "prefill": [4096, 32768, 60000]},
    "flyx:h2h": {"stack": "flyx", "model": "gguf-iq4xs", "mode": "fast", "prefill": [4096, 32768, 60000]},
    "flyx:long": {"stack": "flyx", "model": "gguf-iq4xs", "mode": "long", "prefill": [4096, 32768, 131072]},
    "betelgeuse:h2h": {"stack": "betelgeuse", "model": "gguf-iq4xs", "mode": "fast", "prefill": [4096, 32768, 60000]},
    # Strata on its own packs (scripts/strata_setup.py first): 64K like the head-to-head, 256K like nvfp4:long. Compact
    # (15.3 GB) is the build its setup recommends for this PC; Balanced (24.9 GB) is nearer the NVFP4 pack's accuracy.
    "strata:fast": {"stack": "strata", "model": "strata-balanced-v3", "mode": "fast", "prefill": [4096, 32768, 60000]},
    "strata:long": {"stack": "strata", "model": "strata-balanced-v3", "mode": "long", "prefill": [4096, 32768, 131072]},
    "strata-compact:fast": {"stack": "strata", "model": "strata-compact-v3", "mode": "fast", "prefill": [4096, 32768, 60000]},
    "strata-compact:long": {"stack": "strata", "model": "strata-compact-v3", "mode": "long", "prefill": [4096, 32768, 131072]},
}
GAME_MAX = (16384, 28000)  # max_tokens for the game, reasoning (off, on)


def gpu_used_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=30).stdout
        return int(out.split()[0])
    except Exception:
        return -1


ram_free_mib = bench.ram_free_mib


PLACEMENT = re.compile(r"expert|cuda0|VRAM|resident|offload|model buffer|fit|ram\s+floor|ple-io=|did not start", re.I)


def placement_lines(log_path, limit=12, start=0):
    """What the engine says about where the weights went (GPU vs RAM): the key fact on a 16 GB card.
    `start` is the byte offset where this server start's output begins (logs are appended to with --merge)."""
    with open(log_path, "rb") as fh:
        fh.seek(start)
        text = fh.read().decode("utf-8", errors="replace")
    hits = [ln.strip() for ln in text.splitlines() if PLACEMENT.search(ln) and len(ln) < 400]
    return hits[:limit]


RAM_LINE = re.compile(r"ram\s+floor ([\d.]+) GiB \(([\d.]+) file cache\) of ([\d.]+) GiB free, ([\d.]+) GiB experts on SSD")
LOADED = re.compile(r"loaded\s+([\d.]+)GiB .*cuda0=([\d.]+)GiB(?: ram=([\d.]+)GiB)?")


def placement_numbers(lines):
    """Basalt's start lines as numbers: what it saw free, its floor, and where the experts went."""
    out = {}
    for ln in lines:
        if "did not start" in ln:  # Basalt retries a failed engine start: only the last attempt serves
            out = {"prefill": out["prefill"]} if "prefill" in out else {}
            continue
        m = RAM_LINE.search(ln)
        if m:
            out.update(floor_gib=float(m[1]), file_cache_gib=float(m[2]), engine_free_gib=float(m[3]), ssd_gib=float(m[4]))
        m = LOADED.search(ln)
        if m:
            out.update(loaded_gib=float(m[1]), cuda0_gib=float(m[2]), ram_gib=float(m[3] or 0))
        if "ple-io=" in ln:  # Basalt's settings line: the prompt chunk it runs with (no prefill= means auto)
            m = re.search(r"\bprefill=(\S+)", ln)
            out["prefill"] = m[1] if m else "auto"
    retries = sum("did not start" in ln for ln in lines)
    if retries:
        out["engine_retries"] = retries
    return out


ENGINE_FACTS = {
    # Basalt's RAM copy of the experts the GPU cache doesn't hold (plus copies of the slots it lends to prompts)
    "complement_gib": (re.compile(r"allocating ([\d.]+) GiB (?:page-locked|pageable resident) cache complement"), float),
    # pinned through host VMM, or registered/refused against the GPU's DXGI non-local budget (then kept pageable)
    "pin": (re.compile(r"mapped pinned cache complement ready: .*?; (.*)"), str),
    "pin_budget_gib": (re.compile(r"non-local budget ([\d.]+) GiB"), float),
    "pin_used_gib": (re.compile(r"non-local budget [\d.]+ GiB, mapping allowance [\d.]+ GiB, used ([\d.]+) GiB"), float),
    "pin_reserve_gib": (re.compile(r"non-local budget [\d.]+ GiB, mapping allowance [\d.]+ GiB, used [\d.]+ GiB, reserve ([\d.]+) GiB"), float),
    "lend_ram_copies": (re.compile(r"FileExpertSource: (\d+) of the prompt path's \d+ lendable slots"), int),
    "lendable_slots": (re.compile(r"of the prompt path's (\d+) lendable slots"), int),
    "chunk_auto_tokens": (re.compile(r"prompt chunk auto: (\d+) tokens"), int),
    "prompt_borrow_gib": (re.compile(r"the prompt path borrows \d+ CUDA0 cache slots \(([\d.]+) GiB\)"), float),
    "prompt_borrow_slots": (re.compile(r"the prompt path borrows (\d+) CUDA0 cache slots"), int),
    "cache_slots": (re.compile(r"(?:expert cache |pre-filled \d+ of )(\d+) slots"), int),   # v0.7.3, main
    # Basalt main (after v0.7.3): the RAM copy is capped at the pinnable RAM minus a 4 GiB reserve
    "pin_room_gib": (re.compile(r"RAM room for the complement: ([\d.]+) GiB"), float),
    "pinnable_gib": (re.compile(r"RAM room for the complement: [\d.]+ GiB \(([\d.]+) GiB pinnable"), float),
    "ram_copy_experts": (re.compile(r"FileExpertSource: RAM budget [\d.]+ GiB: (\d+) of the"), int),
    # Basalt main: on a hybrid CPU the first decode windows measure two pool sizes and keep the faster
    "pool_workers": (re.compile(r"(\d+) expert-pool workers \+ the host thread"), int),
    "pool_active": (re.compile(r"expert pool: (\d+) active workers"), int),
    "pool_measured": (re.compile(r"expert pool: \d+ active workers \(measured (.*?)\)"), str),
}


def engine_facts(text):
    """Basalt's engine-log facts that decide prompt-read and write speed, from the last engine start in `text`
    (the server retries an engine that did not start; the earlier attempt's facts would be wrong)."""
    starts = [m.start() for m in re.finditer(r"basalt: system: ", text)]
    if starts:
        text = text[starts[-1]:]
    out = {"engine_starts": len(starts)} if len(starts) > 1 else {}
    for k, (rx, typ) in ENGINE_FACTS.items():
        m = rx.search(text)
        if m:
            out[k] = typ(m[1].strip()) if typ is str else typ(m[1])
    if "pin" in out:
        out["pinned"] = "CUDA-pinned" in out["pin"] or "page-locked and mapped" in out["pin"]
    return out


def engine_log_delta(before):
    """What this server start has added to Basalt's engine log so far."""
    text = ""
    for p, size in engine_log_sizes().items():
        start = before.get(p, 0)
        if size > start:
            with open(p, "rb") as src:
                src.seek(start)
                text += src.read().decode("utf-8", errors="replace")
    return text


def engine_log_sizes():
    """Basalt appends every run to ~/.cache/basalt/<pack>/engine.log (prompt-read times, RAM guard, cache lending)."""
    return {p: os.path.getsize(p) for p in glob.glob(os.path.join(os.path.expanduser("~"), ".cache", "basalt", "*", "engine.log"))}


def save_engine_log(before, dest):
    """Copy what this server start added to Basalt's engine log next to the results."""
    for p, size in engine_log_sizes().items():
        start = before.get(p, 0)
        if size > start:
            with open(p, "rb") as src, open(dest, "ab") as out:
                src.seek(start)
                out.write(src.read())


def kill_servers(proc=None):
    if proc and proc.poll() is None:
        common.kill_tree(proc.pid)
    common.stop_servers()
    time.sleep(5)


def main():
    common.full_speed()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--configs", default="stq25:long", help="comma list of: " + ",".join(CONFIGS))
    p.add_argument("--workloads", default=",".join(bench.ALL), help="comma list of: " + ",".join(bench.ALL))
    p.add_argument("--no-prefill", action="store_true")
    p.add_argument("--merge", action="store_true", help="add to existing results for these configs")
    p.add_argument("--engine-args", default="", help="extra engine flags for every config in this run")
    p.add_argument("--tag", default="", help="suffix for the stored config name, e.g. @r512")
    p.add_argument("--runtime", default="", help="Basalt runtime folder under <LOCALLM_HOME>\\runtime (default: the "
                   "release, 'basalt'), e.g. basalt-8a71034 from scripts/build_basalt.py")
    p.add_argument("--agent-context", type=int, default=24000)
    p.add_argument("--min-free-ram-gib", type=float, default=18.2, help="`make check` must find this much RAM available before each "
                   "start (default: what the default pack needs; give a smaller model's own figure)")
    p.add_argument("--min-free-vram-gib", type=float, default=None, help="and this much video memory free (default: all but "
                   f"{memcheck.OTHERS_VRAM_MIB} MiB of the card)")
    p.add_argument("--max-wait-min", type=float, default=180, help="wait this long for it; then the config is not run")
    p.add_argument("--load-only", action="store_true", help="start, record placement and memory, stop (no benchmark)")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--thinking-fields", type=json.loads, default={}, help='JSON sent with every request that thinks, for a server that takes its thinking limit there: {"thinking_budget": 8192}')
    p.add_argument("--max-tokens", type=int, default=768, help="output limit of the four short tasks. With reasoning on and a thinking limit N, "
                   "N + 768 leaves every model the same room to answer")
    p.add_argument("--prefill-runs", type=int, default=2)
    p.add_argument("--prefill", default="", help="comma list of prompt sizes, overriding each config's own")
    p.add_argument("--reasoning", default="off,on", help="off, on, off,on, or none (skip the workloads)")
    p.add_argument("--longctx", default="", help="comma list of prompt sizes: read one, then copy out 60 records from "
                   "it (write speed with the context full, and recall); --prefill-runs runs each")
    p.add_argument("--evals", default="", help="accuracy sets to run per reasoning mode: " + ",".join(evals.EVALS))
    p.add_argument("--eval-limit", type=int, default=0, help="first N problems of each set (0: all)")
    p.add_argument("--vram-ballast-mib", type=int, default=0,
                   help="once the server is ready, hold this much VRAM (scripts/vram_ballast.py) while it is benchmarked")
    p.add_argument("--hold-vram-free-gib", type=float, default=0,
                   help="before each server starts, hold VRAM until only this much is free, so the engine sizes itself as "
                        "on a smaller card (10 GB card driving a desktop: ~8.5); released after its session")
    p.add_argument("--hold-ram-avail-gib", type=float, default=0,
                   help="before each server starts, hold RAM until only this much is available (scripts/ballast.py), as "
                        "on a PC with less RAM; released after its session")
    p.add_argument("--hold-any-engine", action="store_true",
                   help="hold memory for engines that don't size themselves to it too (they page when it is short)")
    p.add_argument("--out", default=os.path.join("docs", "benchmarks", datetime.date.today().isoformat() + "-matrix"))
    p.add_argument("--selftest", action="store_true", help="check the no-SSD verdicts against committed sessions (no server)")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    os.makedirs(os.path.join(a.out, "games"), exist_ok=True)
    jpath = os.path.join(a.out, "matrix.json")
    data = json.load(open(jpath)) if os.path.exists(jpath) else {"started": time.strftime("%Y-%m-%d %H:%M"), "results": {}}

    def log(s):
        print(s, flush=True)

    # the exit code: 3 once a guard (SSD, memory) stopped a server (no valid result), 4 when only some tests finished, 5 not enough memory to start
    stopped = 0
    kill_servers()
    workloads = bench.ALL if a.workloads == "all" else [w for w in a.workloads.split(",") if w]
    unknown = [w for w in workloads if w not in bench.WORKLOADS] + [e for e in a.evals.split(",") if e and e not in evals.EVALS]
    if unknown:
        sys.exit(f"unknown workload(s) or eval(s): {', '.join(unknown)}; choose from {', '.join(bench.ALL)} or all, "
                 f"and {', '.join(evals.EVALS)}")
    for base in a.configs.split(","):
        cfg = dict(CONFIGS[base])
        if (a.hold_vram_free_gib or a.hold_ram_avail_gib) and cfg["stack"] not in SIZES_ITSELF and not a.hold_any_engine:
            log(f"\n=== {base + a.tag}: not run. {cfg['stack']} takes a fixed amount of memory instead of sizing itself to "
                f"what it finds; with memory held it would make Windows page (SSD writes, the desktop slowed, and with RAM held "
                f"the commit limit in reach). --hold-any-engine runs it anyway.")
            continue
        need_vram = memcheck.vram_needed_gib() if a.min_free_vram_gib is None else a.min_free_vram_gib
        if not memcheck.check(a.min_free_ram_gib, need_vram, a.max_wait_min, log):
            stopped = stopped or 5
            continue
        # The no-SSD rule (the user, 2026-12-22): no way around it here. serve.py refuses a setup that keeps weights on the SSD, and
        # its guard stops one that reads or pages while it is measured.
        cfg["engine_args"] = common.no_ssd_args(cfg["stack"], f"{cfg.get('engine_args', '')} {a.engine_args}".strip(), cfg["model"])
        bench.lowest_effort, bench.thinking_fields = common.lowest_effort(cfg["model"]), a.thinking_fields
        key = base + a.tag
        slug = key.replace(":", "-").replace("@", "_")
        logpath = os.path.join(a.out, f"server-{slug}.log")
        logstart = os.path.getsize(logpath) if a.merge and os.path.exists(logpath) else 0
        logf = open(logpath, "a" if a.merge else "w", encoding="utf-8", errors="replace")
        used0 = gpu_used_mib()
        log(f"\n=== {key}  (VRAM used before load: {used0} MiB) ===")
        cmd = [sys.executable, os.path.join(HERE, "serve.py"), "--stack", cfg["stack"], "--model", cfg["model"],
               "--mode", cfg["mode"], "--page-limit-mib", str(PAGED_MIB)]
        if cfg.get("engine_args"):
            cmd += ["--engine-args=" + cfg["engine_args"]]
        if a.runtime:
            cmd += ["--runtime", a.runtime]
        held = hold_memory(a.hold_vram_free_gib, a.hold_ram_avail_gib, log)
        eng0 = engine_log_sizes()
        t_start = time.time()
        proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT)
        session = {"at": time.strftime("%Y-%m-%d %H:%M"), "workloads": [] if a.load_only else workloads,
                   "load_only": a.load_only, "vram_used_before_mib": used0, "vram_total_mib": common.gpu_total_mib(),
                   **ram_free_mib(),
                   "make_check": {"ram_gib": a.min_free_ram_gib, "vram_gib": need_vram}, "engine_args": cfg.get("engine_args", ""),
                   **({"held": held["facts"]} if held["facts"] else {})}
        session["runtime"] = a.runtime or common.default_pin(cfg["stack"])
        if a.runtime:  # a Basalt built from source (scripts/build_basalt.py): which commit, what was reverted
            built = os.path.join(common.RUNTIME, a.runtime, "locallm-build.json")
            if os.path.exists(built):
                with open(built, encoding="utf-8-sig") as f:
                    session["runtime_build"] = json.load(f)
        vb, io0, watch, failed = None, None, None, []  # failed: tests that didn't finish every run
        old = data["results"].get(key) if a.merge else None
        entry = data["results"][key] = old or {"vram_used_before_mib": used0, **{k: session[k] for k in ("ram_free_mib", "commit_free_mib")}}
        entry["config"] = cfg
        entry.setdefault("sessions", []).append(session)
        try:
            t = time.time()
            bench.wait_ready(URL, "default", 600, alive=lambda: proc.poll() is None)
            model = bench.pick_model(URL, 30)
            entry["model"] = model
            entry["load_s"] = round(time.time() - t, 1)
            entry["vram_used_after_load_mib"] = gpu_used_mib()
            entry["after_load"] = session["after_load"] = ram_free_mib()
            session["windows_build"] = sys.getwindowsversion().build if common.WIN else None
            session["full_speed"] = common.at_full_speed(common.server_pids())  # off: Windows 26300 picks the slow cores (B-441)
            watch = memcheck.Watch(log)
            logf.flush()
            entry["placement"] = session["placement"] = placement_lines(logpath, 20, logstart)
            session["placed"] = placement_numbers(session["placement"])
            try:
                session["engine"] = engine_facts(engine_log_delta(eng0))
                log(f"  engine: {session['engine']}")
            except Exception as e:  # never lose a run over a log parse
                log(f"  engine facts unavailable: {e}")
            session["vram_used_after_load_mib"] = entry["vram_used_after_load_mib"]
            session["server_gpu_mib"] = common.gpu_mib()
            if held["facts"].get("vram_free_mib") and (over := vram_over_hold(held["facts"])):
                session["vram_over_hold"] = over
                raise RuntimeError(f"{over}: Windows pages memory between them, so this run measures no such card. Give "
                                   "the engine a smaller GPU share (--n-cpu-moe, -fitt).")
            log(f"ready in {entry['load_s']}s: {model}  VRAM used {entry['vram_used_after_load_mib']} MiB, "
                f"RAM free {entry['after_load']['ram_free_mib']} MiB")
            for ln in entry["placement"]:
                log("  | " + ln)
            log(f"  placed: {session['placed']}")
            io0, made = common.server_io(), 0  # from here on, a file read by the server comes off the SSD
            if a.vram_ballast_mib:  # another program takes VRAM after the server has sized itself
                vb = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "vram_ballast.py"), "--mib",
                                       str(a.vram_ballast_mib)], stdout=subprocess.PIPE, text=True)
                line = vb.stdout.readline().rstrip() or "vram ballast: no output"
                time.sleep(3)
                session["vram_ballast"] = {"mib": a.vram_ballast_mib, "line": line, "vram_used_mib": gpu_used_mib()}
                log(f"  {line}; VRAM used now {session['vram_ballast']['vram_used_mib']} MiB")
            for rmode in ([] if a.load_only else [r for r in a.reasoning.split(",") if r not in ("", "none")]):
                think = rmode == "on"
                log(f"--- reasoning {rmode}")
                bench.wait_ready(URL, model, 60, think)
                if workloads:
                    res = bench.run_suite(URL, model, workloads, a.runs, a.max_tokens, GAME_MAX[think], think, [], 3600,
                                          os.path.join(a.out, "games"), f"-{slug}-reason-{rmode}", log, a.agent_context)
                    for w in res.values():
                        w["session"] = session["at"]
                        made += sum(r.get("tokens") or 0 for r in w.get("runs", []))
                    failed += [f"{w} {rmode}" for w in workloads if w not in res or res[w].get("errors")]
                    entry.setdefault(f"reasoning_{rmode}", {}).update(res)
                    save_json(data, jpath)
                for name in [e for e in a.evals.split(",") if e]:
                    res = evals.run_eval(name, URL, model, think, a.eval_limit, 3600, os.path.join(a.out, "evals"),
                                         f"-{slug}-reason-{rmode}", log)
                    res["session"] = session["at"]
                    made += res.get("tokens_total") or 0
                    failed += [f"{name} {rmode}"] if res.get("aborted_at") is not None else []
                    entry.setdefault(f"evals_{rmode}", {})[name] = res
                    save_json(data, jpath)
            # before the prompt-only tests: their reads would count against no generated tokens
            session["disk_in_tests"] = disk_in_tests(io0, common.server_io(), session.get("placed", {}), made, session.get("engine"),
                                                     common.table_on_ssd(cfg["stack"], cfg.get("engine_args", ""), cfg.get("model")))
            log(f"  disk in tests: {session['disk_in_tests']}")
            io0 = None
            io1, read = common.server_io(), 0
            if not a.no_prefill and not a.load_only:
                log("--- prefill")
                sizes = [int(x) for x in a.prefill.split(",") if x] or cfg["prefill"]
                res = bench.run_suite(URL, model, [], a.prefill_runs, 0, 0, False, sizes, 3600, log=log)
                for w in res.values():
                    w["session"] = session["at"]
                entry.setdefault("prefill", {}).update(res)
                failed += [k for k, w in res.items() if w.get("error")]
                read += prompt_tokens(res)
            longctx = [int(x) for x in a.longctx.split(",") if x]
            if longctx and not a.load_only:
                log("--- long context: read, then copy out 60 records")
                res = bench.run_suite(URL, model, [], a.prefill_runs, 0, 0, False, [], 3600, os.path.join(a.out, "longctx"),
                                      f"-{slug}", log=log, longctx=longctx)
                for w in res.values():
                    w["session"] = session["at"]
                entry.setdefault("longctx", {}).update(res)
                failed += [k for k, w in res.items() if w.get("error")]
                read += prompt_tokens(res)
            if read:
                session["disk_in_reads"] = disk_in_reads(io1, common.server_io(), read)
                log(f"  disk in reads: {session['disk_in_reads']}")
            try:  # again at the end: some facts (the pool count Basalt main keeps) come after the first requests
                session["engine"] = engine_facts(engine_log_delta(eng0))
            except Exception as e:
                log(f"  engine facts at the end: {type(e).__name__}: {e}")
            entry.pop("error", None)
        except Exception as e:
            entry["error"] = f"{type(e).__name__}: {e}"
            log("ERROR " + entry["error"])
            traceback.print_exc()
        finally:
            if proc.poll() is None and (guard_stops(logpath, logstart) or not common.server_pids()):  # serve.py is about to say why
                try:
                    proc.wait(60)
                except subprocess.TimeoutExpired:
                    pass
            if watch:
                session["lowest"], session["peak"] = watch.end(), watch.peak
                log(f"  the server at its fullest: {watch.peak['ram_mib'] / 1024:.1f} GiB of RAM, {watch.peak['vram_mib'] / 1024:.1f} GiB of video memory; "
                    f"other programs used {watch.peak['others_cpu_pct']}% of the CPU")
                log(f"  least memory free during the run: {session['lowest']['ram_gib']} GiB of RAM, {session['lowest']['vram_mib']} MiB of video memory")
            if watch and watch.why:
                session["memory_guard"] = entry["error"] = f"stopped by the memory guard: {watch.why}"
                log(f"NO RESULT: {entry['error']}")
                stopped = 3
            elif proc.poll() in serve.GUARD_RC.values():
                kind = next(k for k, rc in serve.GUARD_RC.items() if rc == proc.returncode)
                session["ssd_guard"] = entry["error"] = f"stopped by the SSD guard: {kind} (server log)"
                log(f"NO RESULT: {entry['error']}")
                stopped = 3
            elif failed or entry.get("error"):  # e.g. another program took RAM and Basalt's guard refused requests
                session["failed"] = failed or [entry["error"]]
                log(f"INCOMPLETE: {', '.join(session['failed'])}")
                stopped = stopped or 4
            session["at_end"] = ram_free_mib()  # before the server stops: what the run left (page file in use, RAM)
            if io0 is not None:  # the run failed during its tests
                session["disk_in_tests"] = disk_in_tests(io0, common.server_io(), session.get("placed", {}), made, session.get("engine"),
                                                     common.table_on_ssd(cfg["stack"], cfg.get("engine_args", ""), cfg.get("model")))
                log(f"  disk in tests: {session['disk_in_tests']}")
            for h in [vb] + held["procs"]:
                if h:
                    h.terminate()  # through its own handle: never by image name (python.exe runs this too)
                    h.wait()
            idle = common.input_idle_s()
            session["pc_in_use"] = None if idle is None else idle < time.time() - t_start  # keyboard or mouse used during this run
            session["standby_events"] = awake.standby_events(t_start)  # the display went off; clocks hold (BIBLE B-260)
            if session["standby_events"]:
                log(f"  note: the display went off or on {session['standby_events']} times during this run")
            save_json(data, jpath)
            kill_servers(proc)
            logf.close()
            save_engine_log(eng0, os.path.join(a.out, f"engine-{slug}.log"))
    data["finished"] = time.strftime("%Y-%m-%d %H:%M")
    save_json(data, jpath)
    write_md(data, os.path.join(a.out, "matrix.md"))
    log(f"\nwrote {jpath} and matrix.md")
    return stopped


# File reads per generated token during the tests. Basalt's n-gram table read with --ple-io direct measured 49-74 KiB
# per token (2026-12-21); experts streamed from the SSD are megabytes per token (each NVFP4 expert is ~1.7 MB).
NO_SSD_KIB, TABLE_KIB = 4, 512
SIZES_ITSELF = {"basalt"}  # engines that place their weights by the free VRAM and RAM they find at start
PAGED_MIB = 256  # page file data grown during a session's tests: paging wrote at least that to the SSD


def vram_over_hold(facts):
    """Why a server under a VRAM hold is no measure of a card with that much free ("" if it is): it took more dedicated
    VRAM than was free, or Windows evicted part of the hold to make room for it. llama.cpp's --fit doesn't see the
    hold's allocation and wrote 3-6 tok/s that way (BIBLE B-316); Basalt sizes itself under it."""
    free, ballast = facts.get("vram_free_mib"), facts.get("ballast_gpu_mib")
    server = common.gpu_mib()
    if not free or not server:
        return ""
    if server["dedicated"] > free:
        return f"the server holds {server['dedicated']} MiB of dedicated VRAM with {free} MiB free under the hold"
    now = common.gpu_mib([facts["ballast_pid"]]) if ballast else None
    if now and now["dedicated"] < ballast["dedicated"] - 256:
        return (f"Windows evicted {ballast['dedicated'] - now['dedicated']} MiB of the VRAM hold to make room for the server "
                f"({server['dedicated']} MiB dedicated, {free} MiB was free)")
    return ""


def hold_memory(vram_free_gib, ram_avail_gib, log):
    """Hold VRAM and RAM before a server starts, so it sizes itself as on a machine with only this much free. Returns
    {"procs": [...] to stop after the session, "facts": {...} for the session}."""
    procs, facts = [], {}
    if vram_free_gib:
        hold = common.gpu_free_mib() - int(vram_free_gib * 1024)
        facts["vram_free_target_gib"] = vram_free_gib
        if hold > 0:
            vb = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "vram_ballast.py"), "--mib", str(hold),
                                   "--minutes", "720"], stdout=subprocess.PIPE, text=True)
            facts["vram_line"] = vb.stdout.readline().rstrip() or "vram ballast: no output"
            procs.append(vb)
            facts["ballast_pid"], facts["ballast_gpu_mib"] = vb.pid, common.gpu_mib([vb.pid])
        facts["vram_free_mib"] = common.gpu_free_mib()
        log(f"  holding VRAM: {facts.get('vram_line', 'nothing to hold')}; free now {facts['vram_free_mib']} MiB")
    if ram_avail_gib:
        rb = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "ballast.py"), "--target-avail-gib",
                               str(ram_avail_gib), "--minutes", "720"], stdout=subprocess.PIPE, text=True)
        facts["ram_line"] = rb.stdout.readline().rstrip() or "ballast: no output"
        facts["ram_avail_target_gib"] = ram_avail_gib
        procs.append(rb)
        log(f"  holding RAM: {facts['ram_line']}")
    return {"procs": procs, "facts": facts}


def ssd_class(disk, placed, engine, on_ssd):
    """What came off the SSD in a run: "none" (passes the no-SSD rule), "lookup table" (only Basalt's or Betelgeuse's
    n-gram rows, the table known to be on the SSD, even when the server's counters see none of it: B-341), "weights"
    (experts placed on the SSD; prompt reads that lend more expert slots than have a RAM copy, so the rest are re-read from
    the file; any reads with the table in RAM; or reads at expert size), or "unexplained reads" (an engine whose table
    placement isn't known)."""
    kib = (disk.get("read_kib_per_token") or 0) + (disk.get("fault_kib_per_token") or 0)  # file reads, and pages read in
    lend, borrow = engine.get("lend_ram_copies"), engine.get("prompt_borrow_slots")
    if kib < 0:  # stored before disk_in_tests checked for a restart: the server's counters reset mid-run
        return "not measured"
    if placed.get("ssd_gib") or kib >= TABLE_KIB or (kib >= NO_SSD_KIB and (on_ssd is False or (lend is not None and borrow and lend < borrow))):
        return "weights"
    if on_ssd:
        return "lookup table"
    return "none" if kib < NO_SSD_KIB else "unexplained reads"


def session_ssd(session, cfg):
    """A session's disk check with its class worked out again from the stored numbers (sessions recorded before the
    classes changed keep their figures). A start that generated nothing keeps its stored verdict. "paging": the run
    passed on file reads, but the page file gained PAGED_MIB or more of data between load and the end (Windows, or swap
    on Linux, wrote it to the SSD because RAM ran out)."""
    d = dict(session.get("disk_in_tests") or {})
    if "read_kib_per_token" in d:
        d["ssd"] = ssd_class(d, session.get("placed", {}), session.get("engine", {}),
                             common.table_on_ssd(cfg.get("stack", "basalt"), session.get("engine_args", ""), cfg.get("model")))
        start, end = ((session.get(k) or {}).get("pagefile_used_mib") for k in ("after_load", "at_end"))
        if start is not None and end is not None:
            d["page_file_grew_mib"] = end - start
            if end - start >= PAGED_MIB and d["ssd"] in ("none", "lookup table"):
                d["ssd"] = "paging"
        if d["ssd"] == "none" and "fault_kib_per_token" not in d and cfg.get("stack", "basalt") != "basalt":
            # Recorded before page faults were counted (B-330): an engine that maps its GGUF reads it back through
            # faults the file counter misses (B-325, B-329). Basalt reads its packs as files (0.0 KiB of faults, B-336).
            d["ssd"] = "not measured"
        d["no_ssd"] = None if d["ssd"] == "not measured" else d["ssd"] == "none"
    return d


SELFTEST = {  # docs/benchmarks/2026-12-21-basalt-010/matrix.json: config -> the no-SSD verdict its session must get
    "stq25:long@v0.10.0-ram-2": "none",  # Basalt, table and expert copy in RAM
    "stq25:long@v0.10.0-ram-1": "weights",  # the same, with too small a RAM copy for the slots a prompt borrows
    "stq25:long@v0.10.0-direct-1": "lookup table",  # Basalt --ple-io direct
    "llamacpp:h2h@b13569-cold": "lookup table",  # 0.0 KiB counted, the table read through PrefetchVirtualMemory (B-341)
    "llamacpp:h2h@b13569-lazyoff": "paging",  # table resident; the page file grew ~5 GiB
    "l0xre:h2h@v0.1.8.2-faults": "lookup table",  # 28 KiB of hard faults a token
    "l0xre:h2h@v0.1.8.2-lazyoff": "none",
    "rstrata:h2h@v1.8.7": "lookup table",  # its own counters at 0; it maps the table and reads it on demand (B-344)
}


def guard_stops(logpath, offset):
    """Whether the SSD guard has said, in the server log from `offset` on, that it is stopping the server. It says so before it does;
    the server's processes can outlive the request that failed by seconds (2026-12-22 20:34: that stop passed for a refused request)."""
    with open(logpath, "rb") as f:
        f.seek(offset)
        return b"SSD guard: stopping the server" in f.read()


def selftest():
    data = json.load(open(os.path.join(common.REPO, "docs", "benchmarks", "2026-12-21-basalt-010", "matrix.json"), encoding="utf-8"))
    bad = []
    for name, want in SELFTEST.items():
        cfg = CONFIGS[name.split("@")[0]]
        got = [session_ssd(s, cfg).get("ssd") for s in data["results"][name]["sessions"]]
        if got != [want]:
            bad.append(f"{name}: {got}, expected [{want!r}]")
    old = {"disk_in_tests": {"read_kib_per_token": 0.0}, "engine_args": ""}  # a GGUF engine's pass from before faults were counted
    if session_ssd(old, CONFIGS["flyx:h2h"]).get("ssd") != "not measured":
        bad.append("a non-Basalt pass recorded without a fault count is not 'not measured' (B-338)")
    for stack, args, want in (("llamacpp", "-fitt 2048 --lazy-mode=off", False), ("basalt", "--ple-io ram --ple-io direct", True)):
        if common.table_on_ssd(stack, args) is not want:
            bad.append(f"table_on_ssd({stack!r}, {args!r}) is not {want}: the last flag, with a space or '=', decides")
    for stack, given in (("basalt", "--vision off"), ("llamacpp", "-fitt 2048"), ("l0xre", ""), ("betelgeuse", "")):
        if common.table_on_ssd(stack, common.no_ssd_args(stack, given, "gguf-iq4xs")) is not False:
            bad.append(f"no_ssd_args({stack!r}) leaves the n-gram table on the SSD")
    if common.table_on_ssd("basalt", common.no_ssd_args("basalt", "--ple-io direct", None)) is not True:
        bad.append("no_ssd_args hides a --ple-io direct that was asked for, so serve.py wouldn't refuse it")
    stopped = os.path.join(common.REPO, "docs", "benchmarks", "2026-12-22-no-ssd", "server-stq25-max_v0.10.0-million.log")
    if (guard_stops(stopped, 0), guard_stops(stopped, os.path.getsize(stopped))) != (True, False):
        bad.append("guard_stops misreads the log of a server the SSD guard stopped")
    print("\n".join(bad) if bad else f"matrix: {len(SELFTEST)} recorded sessions and one made-up one get their no-SSD verdict; flags read as the engines read them")
    return 1 if bad else 0


def volume(before, after, tokens, per):
    """What the whole volume read and wrote between two server_io() calls (every program, so the server's mapped-file
    reads too: BIBLE B-325), with reads per token under the key `per`; None without the counter."""
    v0, v1 = before.get("volume"), after.get("volume")
    if not (v0 and v1):
        return None
    read, written = v1["read_bytes"] - v0["read_bytes"], v1["write_bytes"] - v0["write_bytes"]
    return {"read_gib": round(read / 2**30, 2), "write_gib": round(written / 2**30, 2),
            **({per: round(read / 1024 / tokens, 1)} if tokens else {})}


def disk_in_tests(before, after, placed, tokens, engine=None, on_ssd=None):
    """What the server read and wrote from files between load and the end of its generation tests, per generated token,
    and what that was (ssd_class). The no-SSD rule passes only on "none". "volume": the same span for every program."""
    read, written = (after[k] - before[k] for k in ("read_bytes", "write_bytes"))
    out = {"read_gib": round(read / 2**30, 2), "write_gib": round(written / 2**30, 3), "tokens": tokens, "table_on_ssd": on_ssd,
           "volume": volume(before, after, tokens, "read_kib_per_token")}
    gone = sorted(set(before.get("pids", [])) - set(after.get("pids", [])))
    if gone or read < 0:  # a server process ended (a restart): its reads left the count, so this is no measure
        return {**out, "ssd": "not measured", "no_ssd": None, "ended_pids": gone}
    if not tokens:  # a load-only start: only the placement can say
        return {**out, "ssd": "weights" if placed.get("ssd_gib") else "not measured",
                "no_ssd": False if placed.get("ssd_gib") else None}
    out["read_kib_per_token"] = round(read / 1024 / tokens, 1)
    if "hard_faults" in before and "hard_faults" in after:  # at least a 4 KiB page each (B-325)
        out["fault_kib_per_token"] = round((after["hard_faults"] - before["hard_faults"]) * 4 / tokens, 1)
    out["ssd"] = ssd_class(out, placed, engine or {}, on_ssd)
    return {**out, "no_ssd": out["ssd"] == "none"}


def prompt_tokens(res):
    return sum(r.get("prompt_tokens") or 0 for w in res.values() for r in w.get("runs", []))


def disk_in_reads(before, after, tokens):
    """What the server read from files during the prompt-only tests, per prompt token: the n-gram table's rows when the
    engine keeps it on the SSD, otherwise weights (Basalt re-reads the experts it lent to a prompt chunk and has no RAM
    copy of)."""
    read = after["read_bytes"] - before["read_bytes"]
    out = {"read_gib": round(read / 2**30, 2), "prompt_tokens": tokens,
           "volume": volume(before, after, tokens, "read_kib_per_prompt_token")}
    gone = sorted(set(before.get("pids", [])) - set(after.get("pids", [])))
    if gone or read < 0:  # a server process ended: as in disk_in_tests
        return {**out, "ended_pids": gone}
    faults = {"fault_kib_per_prompt_token": round((after["hard_faults"] - before["hard_faults"]) * 4 / tokens, 2)} \
        if "hard_faults" in before and "hard_faults" in after else {}
    return {**out, "read_kib_per_prompt_token": round(read / 1024 / tokens, 2), **faults}


def save_json(data, path):
    """Write beside the file, then swap it in: a run cut off mid-write (sleep, reboot) leaves the last complete one."""
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    for _ in range(20):  # OneDrive or a reader can hold the old file for a moment
        try:
            return os.replace(tmp, path)
        except PermissionError:
            time.sleep(0.5)
    os.replace(tmp, path)


def write_md(data, path):
    f = bench.fmt
    lines = ["Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s "
             "and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "
             "\"lookup table\" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's "
             "reads of its mapped table never reach its counters (BIBLE B-341).", "",
             "| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |",
             "|---|---|---:|---:|---:|---|"]
    for key, e in data["results"].items():
        for rmode in ("off", "on"):
            r = e.get(f"reasoning_{rmode}")
            av = bench.averages(r) if r else {"tasks": 0}
            if av["tasks"] == len(bench.ALL):
                disk = [d for d in (session_ssd(ss, e.get("config", {})) for ss in e.get("sessions", [])
                                    if "read_kib_per_token" in ss.get("disk_in_tests", {})) if d["ssd"] != "not measured"]
                rank = {"weights": 3, "paging": 2, "unexplained reads": 1, "lookup table": 1}
                kib = lambda d: d["read_kib_per_token"] + (d.get("fault_kib_per_token") or 0)  # noqa: E731
                worst = max(disk, key=lambda d: (rank.get(d["ssd"], 0), kib(d))) if disk else None
                ssd = ("yes" if worst["ssd"] == "none" else f"**no**: {worst['ssd']}") + \
                    f" ({kib(worst):.0f} KiB/token)" if worst else "not measured"
                lines.append(f"| {key} | {rmode} | {f(av['write'], '.0f')} | {f(av['total'], '.0f')} | {av['tasks']}/6 | {ssd} |")
    lines += ["", "| Config | Reasoning | " + " | ".join(bench.SHORT) + " | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |",
             "|---|---|" + "---:|" * (len(bench.SHORT) + 5)]
    for key, e in data["results"].items():
        for rmode in ("off", "on"):
            r = e.get(f"reasoning_{rmode}")
            if not r or "game" not in r or not all(w in r for w in bench.SHORT):
                continue
            g = r["game"]["median"]
            cells = [f(r[w]["median"]["decode_tps"], ".0f") for w in bench.SHORT]
            lines.append(f"| {key} | {rmode} | " + " | ".join(cells) +
                         f" | {f(g['decode_tps'], '.0f')} | {int(g['tokens'])} ({f(g['reasoning_tokens'], '.0f')}) | {g['total_s']:.0f}s | {g['parses']}/{len(r['game']['runs'])} |"
                         f" {f((g.get('gpu') or {}).get('util_avg'), '.0f')} / {f((g.get('gpu') or {}).get('power_avg_w'), '.0f')} |")
    lines += ["", "Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output "
              "tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.", "",
              "| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for key, e in data["results"].items():
        for rmode in ("off", "on"):
            ag = (e.get(f"reasoning_{rmode}") or {}).get("agent")
            if not ag:
                continue
            m = ag["median"]
            lines.append(f"| {key} | {rmode} | {int(m['prompt_tokens'] or 0):,} | {f(m['read_tps'], ',.0f')} | {f(m['decode_tps'], '.0f')} | "
                         f"{f(m['e2e_tps'], '.0f')} | {f(m['answer_tps'], '.0f')} | {f(m['ttft_s'], '.1f')}s | {f(m['total_s'], '.0f')}s | "
                         f"{int(m['tokens'])} ({f(m['reasoning_tokens'], '.0f')}) | {m.get('parses', '-')}/{len(ag['runs'])} |")
    lines += ["", "| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |", "|---|---:|---:|---:|---:|"]
    for key, e in data["results"].items():
        for name, v in (e.get("prefill") or {}).items():
            if "median" not in v:
                lines.append(f"| {key} | {name} | failed: {v.get('error', '?')} | | |")
                continue
            m = v["median"]
            lines.append(f"| {key} | {int(m['prompt_tokens'] or 0):,} | {f(m['prefill_tps'], ',.0f')} | {f(m['server_prompt_tps'], ',.0f')} | {f(m['ttft_s'], '.1f')}s |")
    lc = [(key, name, v) for key, e in data["results"].items() for name, v in (e.get("longctx") or {}).items()]
    if lc:
        lines += ["", "Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the "
                  "way in. Recall = share of those 60 lines written word for word.", "",
                  "| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall "
                  "(median) | each run | by place, all runs (10% / 50% / 90%) |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
        for key, name, v in lc:
            if "median" not in v:
                lines.append(f"| {key} | {name} | failed: {v.get('error', '?')} | | | | | | | | |")
                continue
            m = v["median"]
            each = " ".join(f"{r['recall']:.0%}" for r in v["runs"] if r.get("recall") is not None)
            pl = [r["recall_places"] for r in v["runs"] if r.get("recall_places")]
            places = " / ".join(f"{sum(p[j] for p in pl) / len(pl):.0%}" for j in range(3)) if pl else "-"
            lines.append(f"| {key} | {int(m['prompt_tokens'] or 0):,} | {f(m['read_tps'], ',.0f')} | {f(m['ttft_s'], '.1f')}s | "
                         f"{f(m['decode_tps'], '.0f')} | {f(m['server_tps'], '.0f')} | {f(m['draft_accept'], '.0%')} | "
                         f"{int(m['tokens'] or 0)} | {f(m['recall'], '.0%')} | {each} | {places} |")
    ev = [(key, rmode, name, v) for key, e in data["results"].items() for rmode in ("off", "on")
          for name, v in (e.get(f"evals_{rmode}") or {}).items()]
    if ev:
        lines += ["", "Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the "
                  "function written, MATH-500 and AIME 2025 on the last \\boxed{} answer. Public sets, likely in the "
                  "training data: compare modes, not models. Write = median "
                  "output tok/s per answer; overall = all output tokens / wall time.", "",
                  "| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | "
                  "hit max_tokens | failed |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for key, rmode, name, v in ev:
            m = v["median"]
            lines.append(f"| {key} | {rmode} | {name} | {v['correct']}/{v['problems']} | {v['accuracy']:.1%} | "
                         f"{f(m['decode_tps'], '.0f')} | {f(v['tokens_per_wall_s'], '.0f')} | {f(m['tokens'], '.0f')} "
                         f"({f(m['reasoning_tokens'], '.0f')}) | {v['hit_max_tokens']} | {v['failed_requests']} |")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(main())
    with awake.keep_awake() as granted:
        if not granted:
            print("Windows refused the power request: the PC may go to standby during this run", flush=True)
        sys.exit(main())
