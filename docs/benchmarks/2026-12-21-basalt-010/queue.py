"""Basalt v0.10.0, the STQ 4.0 pack, and the no-SSD question (2026-12-21). Each step waits for free RAM before every start,
keeps the PC awake, and needs the GPU to itself. Every session records its average write / total tok/s over the six tasks
(reasoning off and on) and what it read from files per generated token (matrix.py's no-SSD verdict).

  make queue                         # all of it, in this order
  make queue ONLY=placement          # one part (or several: ONLY="placement versions")
  make queue ONLY="versions --dry-run"

placement  Where does Basalt put the experts with its n-gram table in RAM (--ple-io ram, +10.73 GiB) instead of read from
           the SSD per token (direct, serve.py's default)? Load-only starts of NVFP4 and STQ 4.0, both ways. The research
           (docs/archive/2026-12-21-research-models.md) computes "experts on the SSD" for both packs; a start settles it.
versions   v0.10.0 against v0.8.0 (the `daily` preset's), NVFP4 `long`, three starts each, alternating: the six tasks
           reasoning off and on, then 32K / 131K-token reads.
strict     Can Basalt's own settings make room for the table in RAM? STQ 4.0 and NVFP4 load-only with --vision off (0.8 GiB
           less pinned), and STQ 4.0 also with --ram-reserve-mib 1024 (its floor; 1024 with vision on fails to start).
stq25      The STQ 2.5 v3 pack (KLD 0.166, top-1 90.15%; downloads 26.5 GB): its experts nearly all fit the card, so the table
           in RAM may pass. Load-only both ways, then two full runs each way, alternating, and MATH-500 (50) per run.
chunks     STQ 2.5 with the table in RAM re-read experts from the SSD on every long prompt: a prompt chunk lends 2,257 GPU
           expert slots (8K chunks) and only 1,059 had a RAM copy. Smaller chunks lend fewer: --prefill 4096 and 2048,
           and 2048 with --vision off (0.8 GiB more RAM for copies). Is there a chunk that reads no weights?
rstrata    RustingStrata v1.8.8 (2026-12-21) and v1.8.7 (2026-12-20; their notes name nothing for Qwen4 speed) against the
           installed v1.8.5, same GGUF and 64K context, one start each. Where it keeps the n-gram table isn't documented: the disk check says.
flyx2      FLYX again: its first run (engines) returned empty replies from the second reasoning-on agent request on, with
           2.5 GiB of RAM free after load. Now the benchmark keeps the server's error and FLYX logs every request (-v);
           once as serve.py starts it, once with --host-cache 0 (no host memory kept for parked conversations).
flyx3      FLYX v0.4.2 (2026-12-22, "critical paged K/V fixes"), one start as flyx2's first.
tiers-gguf The GGUF engines that passed the no-SSD check, as on a 10 GB card with 32 GB of RAM (VRAM held at 8.5 GiB
           free, RAM left alone; --hold-any-engine). They take a fixed amount of RAM; by what they took at full memory
           plus the experts a 10 GB card can't hold they fit 21 GiB (llama.cpp ~16, L0xRE ~13: computed). With 16 GB of
           RAM they need more than there is: not run (it would page).
tiers-gguf2 tiers-gguf again with each engine's GPU share set by hand: llama.cpp's --fit didn't see the VRAM hold and took
           8,965 MiB with 8,476 free (3-6 write tok/s, BIBLE B-316). gguf_layers.py reads the file's tensor table: 16.77 GiB
           of experts in 41 layers (419 MiB each); with --n-cpu-moe 32 the GPU keeps 6.10 GiB of weights (+ ~1.6 GiB KV,
           drafter and buffers: L0xRE took ~12.6 GiB at 20, i.e. 10.97 of weights). matrix.py now stops a held run whose
           server takes more dedicated VRAM than was free, or makes Windows evict the hold; then 34, then 36.
strict-live `make strict` as a person runs it (start.py, the SSD guard on; Basalt's --open dropped so no browser opens):
           the six tasks off and on and 32K / 135K reads through bench.py. Then with 16K prompt chunks (more borrowed
           slots than the RAM copy covers), where the guard must stop the server.
strict-chunks `make strict` with 8K and 16K prompt chunks (guard on, arming fixed): whether a chunk is safe depends on
           the RAM copies Basalt makes at load, and those follow free RAM (4K start, 6.7 GiB free in Basalt: 2,426
           copies; 16K start, 7.6 GiB: 3,303). 8K chunks borrow 2,257 slots, 16K 4,210. Where the guard lets it run:
           32K / 135K reads and the six tasks, reasoning off. Larger chunks read faster (16K: 10,413 read tok/s at 32K
           against 4K's 5,694).
inkling-late  Inkling 2 Mini's runs from `small` and `tiers`: its download hung in `hf` (0 bytes in 69 minutes) and was
           fetched again with curl while the queue went on.
engines    FLYX v0.4.1 (new: one Windows program, the n-gram table in RAM with --ple host), L0xRE v0.1.8.2 and llama.cpp
           b13569, and Betelgeuse with the table in RAM (--lazy-mode off), all on the UD-IQ4_XS GGUF at 64K: the six tasks
           off and on, reads, MATH-500 (50), like the 2026-12-15 GGUF head-to-head.
build-main Basalt main f4f4a07 (2026-12-21) from source with the Qwen4, Inkling 2 and Muse Glimmer families: Muse's dense STQ
           packs need main from 386cf02; v0.10.0 can't read them. CPU-heavy for ~10 min, so it runs between benchmarks.
small      Smaller models that fit this card whole or nearly (docs/archive/2026-12-21-research-models.md; downloads 47.8 GB):
           Inkling 2 Mini NVFP4-MX8 (v0.10.0), Muse Glimmer 1.5 30B STQ 3.0 (--spec 0) and 2.5 (main). Load-only, then the
           six tasks off and on, 32K / 131K reads, MATH-500 and HumanEval (50 each).
small-runs The same runs without the installs: the first pass stopped at start (serve.py passed Qwen4's --ple-io to these
           packs, which refuse it). Muse now with int8 KV (Basalt's Muse guide).
tiers      Other machines' memory on this one, labelled as imitations (the chip stays a 5080): a 10 GB card driving a
           desktop (8.5 GiB VRAM free), a 16 GB-RAM PC (7 GiB available), and both; every candidate that passes the no-SSD
           check here: the six tasks off and on, 32K reads.
aime-on    AIME 2025 with reasoning on, again with the presets' --ram-reserve-mib 2048: in `evals` the raised reserve
           (serve.py's, 5,376 MiB) stopped it at problem 13 when other programs took 1.5 GiB. Then HumanEval with reasoning
           on a second time (153 of 164 against v0.7.3's 157-159).
tiers-small The small models on the 8.5 GiB-VRAM profiles at a context such a card holds: in `tiers` none loaded at its usual
           one (Inkling 262,144 tokens, Muse 163,840). Inkling at 64K; Muse at 40K, STQ 2.5 also with --spec 0.
ple-ram    One full run of each pack with --ple-io ram, whatever placement said: what the table in RAM costs or buys.
stq4       The STQ 4.0 pack (KLD 0.0628 against NVFP4's 0.0721; 1.7 GiB fewer bytes of experts) on v0.10.0, two starts.
           serve.py's prompt-chunk rule is calibrated on NVFP4 only, so these pass --prefill 8192 (its choice below 19 GiB).
loops      v0.10.0's 3D game 40 times, reasoning off: v0.8.0 looped to the 16,384-token limit in 1 of 3 (v0.7.3: 1 of 234).
evals      Accuracy on v0.10.0: HumanEval, MATH-500, AIME 2025, reasoning off and on (hours).
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import awake  # noqa: E402
import common  # noqa: E402

TASKS = ["--workloads", "prose,code,struct,edit,game,agent"]
READS = ["--prefill", "32768,131072"]
STQ = "--prefill 8192"
DRY = False


def say(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    if not DRY:
        with open(os.path.join(HERE, "queue.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")


def matrix(console, config, version, tag, engine_args, *args, gib=16, wait=60, runtime=None):
    """One matrix.py session into this folder, its console in console-<name>.log; returns its exit code. `version` is a
    Basalt version unless `runtime` names another engine's pin."""
    cmd = ["--configs", config, "--runtime", runtime or f"basalt-{version}", "--tag", f"@{version}{tag}",
           *([f"--engine-args={engine_args}"] if engine_args else []), *args,
           "--min-free-ram-gib", str(gib), "--max-wait-min", str(wait), "--merge", "--out", HERE]
    say(f"start matrix.py {' '.join(cmd)}; RAM available {common.ram_available_gib()} GiB")
    if DRY:
        return 0
    with open(os.path.join(HERE, f"console-{console}.log"), "w", encoding="utf-8") as f:
        code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "matrix.py"), *cmd], cwd=REPO, stdout=f,
                               stderr=subprocess.STDOUT)
    say(f"exit {code}")
    return code


def placement():
    for config in ("nvfp4:long", "stq4:long"):
        for ple in ("direct", "ram"):
            extra = " ".join(x for x in (STQ if config.startswith("stq4") else "", f"--ple-io {ple}") if x)
            matrix(f"place-{config.split(':')[0]}-{ple}", config, "v0.10.0", f"-place-{ple}", extra, "--load-only")


def versions():
    for i in (1, 2, 3):
        for v in ("v0.10.0", "v0.8.0"):
            matrix(f"nvfp4-{v}-{i}", "nvfp4:long", v, f"-{i}", "", *TASKS, *READS)


def strict():
    for console, config, extra in (("stq4-ram-novision", "stq4:long", f"{STQ} --ple-io ram --vision off"),
                                   ("stq4-ram-novision-res1024", "stq4:long", f"{STQ} --ple-io ram --vision off --ram-reserve-mib 1024"),
                                   ("nvfp4-ram-novision", "nvfp4:long", "--ple-io ram --vision off")):
        matrix(f"place-{console}", config, "v0.10.0", f"-place-{console.split('-', 1)[1]}", extra, "--load-only")


def stq25():
    say(f"start install.py basalt-stq-2.5-v3; RAM available {common.ram_available_gib()} GiB")
    if not DRY and subprocess.call([sys.executable, "-u", os.path.join("scripts", "install.py"), "--stack", "basalt",
                                    "--version", "v0.10.0", "--model", "basalt-stq-2.5-v3"], cwd=REPO):
        return say("install failed")
    for ple in ("direct", "ram"):
        matrix(f"place-stq25-{ple}", "stq25:long", "v0.10.0", f"-place-{ple}", f"{STQ} --ple-io {ple}", "--load-only")
    for i in (1, 2):
        for ple in ("ram", "direct"):
            matrix(f"stq25-{ple}-{i}", "stq25:long", "v0.10.0", f"-{ple}-{i}", f"{STQ} --ple-io {ple}", *TASKS, *READS,
                   "--evals", "math500", "--eval-limit", "50")


def ple_ram():
    matrix("nvfp4-v0.10.0-pleram", "nvfp4:long", "v0.10.0", "-pleram", "--ple-io ram", *TASKS, *READS)
    matrix("stq4-v0.10.0-pleram", "stq4:long", "v0.10.0", "-pleram", f"{STQ} --ple-io ram", *TASKS, *READS)


def chunks():
    for name, extra in (("c4096", "--prefill 4096"), ("c2048", "--prefill 2048"), ("c2048-novision", "--prefill 2048 --vision off")):
        matrix(f"stq25-ram-{name}", "stq25:long", "v0.10.0", f"-ram-{name}", f"{extra} --ple-io ram", *TASKS, *READS)


def rstrata():
    for v in ("v1.8.7", "v1.8.8"):  # v1.8.7 failed at 00:54: install.py unpacked the single .exe as an archive (fixed)
        if install("--stack", "rstrata", "--version", v, "--skip-model"):
            return say(f"install of rustingstrata-{v} failed")
    for version, runtime in (("v1.8.8", "rustingstrata-v1.8.8"), ("v1.8.7", "rustingstrata-v1.8.7"), ("v1.8.5", "rustingstrata")):
        matrix(f"rstrata-{version}", "rstrata:h2h", version, "", "", *TASKS, "--evals", "math500", "--eval-limit", "50",
               gib=14, runtime=runtime)


def flyx3():
    """FLYX v0.4.2 (2026-12-22: "critical paged K/V fixes"), as `flyx2` ran v0.4.1."""
    if install("--stack", "flyx", "--version", "v0.4.2", "--skip-model"):
        return say("install of flyx-v0.4.2 failed")
    matrix("flyx-v0.4.2", "flyx:h2h", "v0.4.2", "", "", *TASKS, "--evals", "math500", "--eval-limit", "50", gib=14,
           runtime="flyx-v0.4.2")


def betelgeuse_101():
    """Betelgeuse v0.10.1's release build (B-326): sm_86 code and PTX, so the driver compiles it for sm_120 on the first
    start. As `serve.py --stack betelgeuse` runs the v0.10.0 source build (c4a4d2f, sm_120): does it run, how fast."""
    if install("--stack", "betelgeuse", "--version", "v0.10.1", "--skip-model"):
        return say("install of betelgeuse-v0.10.1 failed")
    matrix("betelgeuse-v0.10.1", "betelgeuse:h2h", "v0.10.1", "", "", *TASKS, "--evals", "math500", "--eval-limit", "50",
           gib=14, runtime="betelgeuse-v0.10.1")


def strata_237():
    """Strata v0.2.37 (B-326; its table claims 2.36x writing on a Windows RTX 5070) on its Balanced pack at 256K, as
    v0.2.32 ran on 2026-12-15: its run config first (strata_setup.py needs the GPU), then the six tasks and reads."""
    if install("--stack", "strata", "--version", "v0.2.37", "--skip-model"):
        return say("install of strata-v0.2.37 failed")
    say("start strata_setup.py --mode long --runtime strata-v0.2.37")
    if not DRY:
        with open(os.path.join(HERE, "console-strata-setup-v0.2.37.log"), "w", encoding="utf-8") as f:
            code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "strata_setup.py"), "--mode", "long",
                                    "--runtime", "strata-v0.2.37"], cwd=REPO, stdout=f, stderr=subprocess.STDOUT)
        common.stop_servers()
        say(f"exit {code}")
        if code:
            return
    matrix("strata-v0.2.37", "strata:long", "v0.2.37", "", "", *TASKS, *READS, "--evals", "math500", "--eval-limit", "50",
           gib=14, runtime="strata-v0.2.37")


def flyx2():
    for tag, extra in (("-2", ""), ("-hc0", "--host-cache 0")):
        matrix(f"flyx-v0.4.1{tag}", "flyx:h2h", "v0.4.1", tag, extra, *TASKS, "--evals", "math500", "--eval-limit", "50",
               gib=14, runtime="flyx")


def tiers_gguf():
    hold = ["--prefill", "32768", "--hold-vram-free-gib", "8.5", "--hold-any-engine"]
    matrix("tier-vram8.5-llamacpp", "llamacpp:h2h", "b13569", "-vram8.5", "-fitt 2048", *TASKS, *hold,
           runtime="llamacpp-b13569")
    matrix("tier-vram8.5-l0xre", "l0xre:h2h", "v0.1.8.2", "-vram8.5", "", *TASKS, *hold, runtime="l0xre-v0.1.8.2")


def over_hold(key):
    """The VRAM-hold verdict matrix.py stored for the last session of `key` ("" if it fit)."""
    import json
    with open(os.path.join(HERE, "matrix.json"), encoding="utf-8") as f:
        sessions = json.load(f)["results"].get(key, {}).get("sessions") or [{}]
    return sessions[-1].get("vram_over_hold", "")


def tiers_gguf2():
    hold = ["--prefill", "32768", "--hold-vram-free-gib", "8.5", "--hold-any-engine"]
    for stack, config, version, runtime, base in (("llamacpp", "llamacpp:h2h", "b13569", "llamacpp-b13569", "--fit off -ngl all"),
                                                  ("l0xre", "l0xre:h2h", "v0.1.8.2", "l0xre-v0.1.8.2", "")):
        for n in (32, 34, 36):
            tag = f"-vram8.5-ncm{n}"
            matrix(f"tier-vram8.5-{stack}-ncm{n}", config, version, tag, f"{base} --n-cpu-moe {n}".strip(), *TASKS, *hold,
                   runtime=runtime)
            why = "" if DRY else over_hold(f"{config}@{version}{tag}")
            if not why:
                break
            say(f"--n-cpu-moe {n} is over the hold ({why}); next: more layers' experts in RAM")


def gguf_faults():
    """L0xRE and llama.cpp again, now that sessions count the server's hard page faults (B-330): do their no-SSD passes
    (B-291, B-292, B-321) hold, or do they read the mapped GGUF back in as RustingStrata does (B-329)? As B-291 / B-292 at
    full memory, then L0xRE on the 10 GB-card profile (`--n-cpu-moe 32`, VRAM held at 8.5 GiB free) as B-321."""
    for name, config, version, runtime, extra in (("l0xre", "l0xre:h2h", "v0.1.8.2", "l0xre-v0.1.8.2", ""),
                                                  ("llamacpp", "llamacpp:h2h", "b13569", "llamacpp-b13569", "-fitt 2048")):
        matrix(f"{name}-{version}-faults", config, version, "-faults", extra, *TASKS, "--prefill", "32768,61000",
               gib=14, runtime=runtime)
    matrix("tier-vram8.5-l0xre-ncm32-faults", "l0xre:h2h", "v0.1.8.2", "-vram8.5-ncm32-faults", "--n-cpu-moe 32", *TASKS,
           "--prefill", "32768", "--hold-vram-free-gib", "8.5", "--hold-any-engine", runtime="l0xre-v0.1.8.2")



def evict_cache(dirs):
    """Read files larger in total than this PC's RAM through Windows' file cache, so older cached pages (the GGUF's) leave
    the standby list: a cold start without admin rights. Reads only: the user's programs keep their working sets."""
    total, t0 = 0, time.time()
    for d in dirs:
        for root, _, fs in os.walk(d):
            for f in sorted(fs):
                with open(os.path.join(root, f), "rb", buffering=0) as fh:
                    while chunk := fh.read(8 << 20):
                        total += len(chunk)
    say(f"cache eviction: read {total / 2**30:.1f} GiB in {time.time() - t0:.0f} s")


def gguf_cold():
    """`gguf-faults` ran L0xRE (03:28) with the GGUF out of Windows' file cache: 28 KiB of hard faults per generated token.
    llama.cpp ran next (03:47) on the same file: no file reads, no hard faults, and its free RAM fell 9.8 GiB in the tests,
    most likely the n-gram table's pages taken from the cache L0xRE left (inferred). Both servers' `--lazy-mode` defaults to
    `auto`: tensors over 4 GiB (the 10.7 GiB table) are read from the file on demand through a mapping (their --help).
    Here llama.cpp as before after evicting the cache (cold), then llama.cpp and L0xRE with `--lazy-mode off` (the table
    read at load and kept), at full memory as in `gguf-faults`."""
    if not DRY:
        evict_cache([os.path.join(common.MODELS, "basalt-nvfp4")])
    matrix("llamacpp-b13569-cold", "llamacpp:h2h", "b13569", "-cold", "-fitt 2048", *TASKS, "--prefill", "32768,61000",
           gib=14, runtime="llamacpp-b13569")
    matrix("llamacpp-b13569-lazyoff", "llamacpp:h2h", "b13569", "-lazyoff", "-fitt 2048 --lazy-mode off", *TASKS,
           "--prefill", "32768,61000", gib=20, runtime="llamacpp-b13569")
    matrix("l0xre-v0.1.8.2-lazyoff", "l0xre:h2h", "v0.1.8.2", "-lazyoff", "--lazy-mode off", *TASKS,
           "--prefill", "32768,61000", gib=20, runtime="l0xre-v0.1.8.2")


def gguf_probe():
    """llama.cpp ran "cold" at 04:30 with no reads and no hard faults, yet without `--lazy-mode off` it holds 10.5 GiB less
    RAM after load, so its n-gram table shard is not resident. Was the eviction real? Evict, time random reads of the
    shard (cache_probe.py: cached pages answer in microseconds), then llama.cpp as at 04:30."""
    shard = os.path.join(common.MODELS, "gguf-iq4xs", "UD-IQ4_XS", "Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf")
    if not DRY:
        evict_cache([os.path.join(common.MODELS, "basalt-nvfp4")])
        out = subprocess.run([sys.executable, os.path.join(HERE, "cache_probe.py"), shard], capture_output=True, text=True)
        say(f"cache probe after the eviction: {out.stdout.strip() or out.stderr.strip()}")
    matrix("llamacpp-b13569-cold2", "llamacpp:h2h", "b13569", "-cold2", "-fitt 2048", *TASKS, "--prefill", "32768,61000",
           gib=14, runtime="llamacpp-b13569")


def gguf_lazyoff():
    """Only `--lazy-mode off` keeps the n-gram table off the SSD for llama.cpp and L0xRE (B-341: llama.cpp's default read
    it during cold2 with nothing counted). L0xRE passed that way at 05:08 from 24.3 GiB available; llama.cpp paged ~5 GiB at
    04:51 with its prompt cache on (--cache-ram, 8 GiB by default). llama.cpp without that cache, then L0xRE from the
    ~21.5 GiB this desktop usually has available (held by ballast.py)."""
    matrix("llamacpp-b13569-lazyoff-cr0", "llamacpp:h2h", "b13569", "-lazyoff-cr0", "-fitt 2048 --lazy-mode off --cache-ram 0",
           *TASKS, "--prefill", "32768,61000", gib=20, runtime="llamacpp-b13569")
    matrix("l0xre-v0.1.8.2-lazyoff-ram21", "l0xre:h2h", "v0.1.8.2", "-lazyoff-ram21", "--lazy-mode off", *TASKS,
           "--prefill", "32768,61000", "--hold-ram-avail-gib", "21.5", "--hold-any-engine", gib=22, runtime="l0xre-v0.1.8.2")


def rstrata_probe():
    """RustingStrata v1.8.7 wrote ~150 tok/s at 01:31 with its own counters at 0 while the drive read 474 KiB a generated
    token (B-329), recorded before faults were counted ("not measured", B-338). Probe its GGUF as llama.cpp's was (B-341):
    evict, look at both shards, run it with faults counted; mid-run looks and mapped_files.py are taken by hand."""
    shards = [os.path.join(common.MODELS, "gguf-iq4xs", "UD-IQ4_XS", f"Qwen4-35B-A3B-UD-IQ4_XS-0000{i}-of-00002.gguf") for i in (1, 2)]
    if not DRY:
        evict_cache([os.path.join(common.MODELS, "basalt-nvfp4")])
        for shard in shards:
            out = subprocess.run([sys.executable, os.path.join(HERE, "cache_probe.py"), shard, "--seed", "21"],
                                 capture_output=True, text=True)
            say(f"cache probe after the eviction: {out.stdout.strip() or out.stderr.strip()}")
    matrix("rstrata-v1.8.7-probe", "rstrata:h2h", "v1.8.7", "-probe", "", *TASKS, "--prefill", "32768,61000", gib=14,
           runtime="rustingstrata-v1.8.7")


def gguf_lazyoff2():
    """llama.cpp passed with `--lazy-mode off --cache-ram 0` at 05:47 from 23.1 GiB available (116 / 108 write / total
    tok/s, the page file unchanged), with 1.0 GiB of commit left after load. The same from 21.5 GiB available."""
    matrix("llamacpp-b13569-lazyoff-cr0-ram21", "llamacpp:h2h", "b13569", "-lazyoff-cr0-ram21",
           "-fitt 2048 --lazy-mode off --cache-ram 0", *TASKS, "--prefill", "32768,61000", "--hold-ram-avail-gib", "21.5",
           "--hold-any-engine", gib=22, runtime="llamacpp-b13569")


# start.py's strict preset without Basalt's --open (a browser tab on the user's desktop); everything else as `make strict`
STRICT = ("import sys; sys.path.insert(0, 'scripts'); import start; w, o, f = start.PRESETS['strict']; "
          "start.PRESETS['strict'] = (w, o, f.replace(' --open', '')); sys.argv = ['start.py', 'strict', *sys.argv[1:]]; "
          "sys.exit(start.main())")
# the step-down from 16K, after STRICT has put scripts/ on the path (02:37: imported before it, start.py never ran)
FORCE_16K = STRICT.replace("import start;", "import start; start.STRICT_CHUNKS = [(0.0, n) for n in (16384, 8192, 4096, 2048)];")


def strict_live():
    strict_runs([("strict-live", "", True), ("strict-live-c16384", "--prefill 16384", False)])


def strict_chunks():
    strict_runs([("strict-c8192", "--prefill 8192", "reads-off"), ("strict-c16384", "--prefill 16384", "reads-off")])


def strict_auto():
    """`make strict` as it starts since B-328: the prompt chunk from free RAM at start (16K from 23 GiB available, 8K from
    21.5, 4K below), then the 32K / 131K reads and the six tasks with reasoning off."""
    strict_runs([("strict-auto", "", "reads-off")])


def strict_auto2():
    """`strict-auto` again: at 02:35 the guard armed while Basalt was still planning its load and stopped it (B-332)."""
    strict_runs([("strict-auto-2", "", "reads-off")])


def strict_retry():
    """The step-down, live: 16K first with RAM held at 20.5 GiB available (16K failed at 20.9, B-319). The guard should
    stop that start at load, before any prompt, and start.py start again with 8K, then 4K if 8K fails too; one 32K read
    on the server that stays."""
    strict_runs([("strict-retry", "", False)], hold_avail_gib=20.5, harness=FORCE_16K)


def strict_runs(runs_, hold_avail_gib=None, harness=STRICT):
    """Each: (console name, extra engine flags, tests: True = off, on and reads; "reads-off" = reads, then off; False = one
    32K read). Tests start once the guard is on (it prints "SSD guard: on" when it arms): Basalt answers before loading
    ends, and a start the guard stops for its chunk is made again. `hold_avail_gib`: RAM held by scripts/ballast.py."""
    import urllib.request
    for name, extra, tests in runs_:
        t = time.time()
        while not DRY and common.ram_available_gib() < max(19.0, (hold_avail_gib or 0) + 0.5) and time.time() - t < 3600:
            time.sleep(30)
        ballast = None
        if hold_avail_gib and not DRY:
            ballast = subprocess.Popen([sys.executable, "-u", os.path.join("scripts", "ballast.py"), "--target-avail-gib",
                                        str(hold_avail_gib), "--minutes", "30"], cwd=REPO, stdout=subprocess.PIPE, text=True)
            say(f"{name}: {ballast.stdout.readline().strip()}")
        io0 = common.server_io()
        say(f"start {name}: start.py strict {extra}; RAM available {common.ram_available_gib()} GiB")
        if DRY:
            continue
        log = open(os.path.join(HERE, f"console-{name}.log"), "w", encoding="utf-8")
        proc = subprocess.Popen([sys.executable, "-u", "-c", harness, *([f"--engine-args={extra}"] if extra else [])], cwd=REPO,
                                stdout=log, stderr=subprocess.STDOUT)
        up, t = False, time.time()
        while proc.poll() is None and time.time() - t < 1200 and not up:
            time.sleep(5)
            with open(os.path.join(HERE, f"console-{name}.log"), encoding="utf-8", errors="replace") as f:
                if any(ln.startswith("SSD guard: on") for ln in f):
                    try:
                        urllib.request.urlopen("http://127.0.0.1:8090/v1/models", timeout=5)
                        up = True
                    except Exception:
                        pass
        say(f"{name}: {'answering' if up else 'not answering'} after {time.time() - t:.0f}s; start.py "
            f"{'running' if proc.poll() is None else f'exited {proc.returncode}'}")
        reads = ("reads", ["--workloads=", "--prefill", "32768,131072", "--runs", "2"])
        runs = ([("off", []), ("on", ["--thinking"]), reads] if tests is True else [reads, ("off", [])] if tests else
                [("reads", ["--workloads=", "--prefill", "32768", "--runs", "1"])])
        for part, args in runs if up else ():
            if proc.poll() is not None:
                break
            say(f"{name}: bench.py {part}")
            subprocess.call([sys.executable, "-u", os.path.join("scripts", "bench.py"), *(["--workloads", "all"] if part != "reads" else []),
                             *args, "--save-dir", os.path.join(HERE, "games", name), "--json", os.path.join(HERE, f"{name}-{part}.json")],
                            cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
        time.sleep(15)  # the guard polls every 2 s
        io1 = common.server_io()
        log.flush()
        with open(os.path.join(HERE, f"console-{name}.log"), encoding="utf-8", errors="replace") as f:
            guard = [ln.strip() for ln in f if ln.startswith("SSD guard")]
        say(f"{name}: start.py {'running' if proc.poll() is None else f'exited {proc.returncode}'}; server file reads "
            f"{(io1['read_bytes'] - io0['read_bytes']) / 2**20:.0f} MiB since start (load included); guard: {' | '.join(guard) or 'nothing'}")
        common.stop_servers()
        try:
            proc.wait(120)
        except subprocess.TimeoutExpired:
            common.kill_tree(proc.pid)
        log.close()
        if ballast:
            ballast.terminate()  # its own handle, never by image name
            ballast.wait(30)


def inkling_late():
    name, config, model, runtime = SMALL[0]
    matrix(f"place-{name}", config, "v0.10.0", "-place", "", "--load-only", gib=12)
    matrix(name, config, "v0.10.0", "", "", *TASKS, *READS, *QUICK, gib=12)
    for prof, hold in PROFILES:
        matrix(f"tier-{prof}-{name}", config, "v0.10.0", f"-{prof}", "", *TASKS, "--prefill", "32768", *hold, gib=16)


def stq4():
    for i in (1, 2):
        matrix(f"stq4-v0.10.0-{i}", "stq4:long", "v0.10.0", f"-{i}", STQ, *TASKS, *READS)


def install(*args):
    say(f"start install.py {' '.join(args)}")
    return 0 if DRY else subprocess.call([sys.executable, "-u", os.path.join("scripts", "install.py"), *args], cwd=REPO)


def engines():
    """The GGUF engines on the same Unsloth UD-IQ4_XS file, 64K context: FLYX with the n-gram table in RAM (--ple host),
    L0xRE v0.1.8.2 and llama.cpp b13569 (the Qwen4 DFlash2 fix; --load-mode none keeps its files out of the working set)."""
    for pin, stack, version in (("l0xre-v0.1.8.2", "l0xre", "v0.1.8.2"), ("llamacpp-b13569", "llamacpp", "b13569")):
        if install("--stack", stack, "--version", version, "--skip-model"):
            say(f"install of {pin} failed")
    matrix("flyx-v0.4.1", "flyx:h2h", "v0.4.1", "", "", *TASKS, "--evals", "math500",
           "--eval-limit", "50", gib=14, runtime="flyx")
    matrix("l0xre-v0.1.8.2", "l0xre:h2h", "v0.1.8.2", "", "", *TASKS, "--evals", "math500", "--eval-limit", "50", gib=14,
           runtime="l0xre-v0.1.8.2")
    matrix("llamacpp-b13569", "llamacpp:h2h", "b13569", "", "-fitt 2048", *TASKS, "--evals", "math500", "--eval-limit",
           "50", gib=14, runtime="llamacpp-b13569")
    # Betelgeuse as serve.py starts it reads the n-gram table on demand (--lazy-mode on); off loads it into RAM (~11.5 GB)
    matrix("betelgeuse-lazyoff", "betelgeuse:h2h", "c4a4d2f", "-lazyoff", "--lazy-mode off", *TASKS, "--evals", "math500",
           "--eval-limit", "50", gib=14, runtime="betelgeuse-c4a4d2f")


MAIN = "basalt-f4f4a07"


def build_main():
    say("start build_basalt.py f4f4a07 (qwen4exp;inkling2;museglimmer)")
    if not DRY:
        with open(os.path.join(HERE, "build-main.log"), "w", encoding="utf-8") as f:
            code = subprocess.call([sys.executable, "-u", os.path.join("scripts", "build_basalt.py"), "--commit",
                                    "f4f4a075803372aa23522a6b54a913ac59bc3efb", "--models", "qwen4exp;inkling2;museglimmer"],
                                   cwd=REPO, stdout=f, stderr=subprocess.STDOUT)
        say(f"exit {code}")


SMALL = [("inkling", "inkling:long", "inkling2-mini-nvfp4", None), ("muse3", "muse3:long", "muse15-stq-3.0", MAIN),
         ("muse25", "muse25:long", "muse15-stq-2.5", MAIN)]
QUICK = ["--evals", "math500,humaneval", "--eval-limit", "50"]


def small():
    for _, _, model, _ in SMALL:
        if install("--stack", "basalt", "--version", "v0.10.0", "--model", model):
            say(f"install of {model} failed")
    small_runs()


def small_runs():
    for name, config, _, runtime in SMALL:
        matrix(f"place-{name}", config, "v0.10.0" if not runtime else "f4f4a07", "-place", "", "--load-only", gib=12,
               runtime=runtime)
        matrix(name, config, "v0.10.0" if not runtime else "f4f4a07", "", "", *TASKS, *READS, *QUICK, gib=12,
               runtime=runtime)


PROFILES = [("vram8.5", ["--hold-vram-free-gib", "8.5"]), ("ram7", ["--hold-ram-avail-gib", "7"]),
            ("vram8.5-ram7", ["--hold-vram-free-gib", "8.5", "--hold-ram-avail-gib", "7"])]


def tiers():
    runs = [("nvfp4", "nvfp4:long", "v0.10.0", "", None), ("stq4", "stq4:long", "v0.10.0", STQ, None),
            ("stq25-ram", "stq25:long", "v0.10.0", f"{STQ} --ple-io ram", None),
            ("flyx", "flyx:h2h", "v0.4.1", "", "flyx")] + \
           [(name, config, "v0.10.0" if not rt else "f4f4a07", "", rt) for name, config, _, rt in SMALL]
    for prof, hold in PROFILES:
        for name, config, version, extra, runtime in runs:
            matrix(f"tier-{prof}-{name}", config, version, f"-{prof}", extra, *TASKS, "--prefill", "32768", *hold, gib=16,
                   runtime=runtime)


def tiers_small():
    """The small models at 8.5 GiB of free VRAM did not load in `tiers` at their usual context. Basalt: Inkling fits up to
    174,080 tokens (262,144 asked); Muse STQ 3.0 had 748 MiB for a 163,840-token cache and its buffers that need 3,288, STQ
    2.5 none. Again at 64K for Inkling and 40K for Muse (the 32K read still fits), STQ 2.5 also without its drafter."""
    runs = [("inkling", "inkling:long", "v0.10.0", "--max-context 65536", None),
            ("muse3", "muse3:long", "f4f4a07", "--max-context 40960", MAIN),
            ("muse25", "muse25:long", "f4f4a07", "--spec 0 --max-context 40960", MAIN)]
    for prof, hold in (PROFILES[0], PROFILES[2]):
        for name, config, version, extra, runtime in runs:
            matrix(f"tier-{prof}-{name}-small-ctx", config, version, f"-{prof}-small-ctx", extra, *TASKS, "--prefill", "32768",
                   *hold, gib=16, runtime=runtime)


def loops():
    matrix("nvfp4-v0.10.0-loops", "nvfp4:long", "v0.10.0", "-loops", "", "--workloads", "game", "--runs", "40",
           "--reasoning", "off", "--no-prefill")


def aime_on():
    """AIME 2025 with reasoning on again: in `evals` Basalt's RAM guard stopped it at problem 13 (5,123 MiB free against
    serve.py's raised 5,376 MiB reserve, after other programs took 1.5 GiB). With the presets' 2,048, as `make daily` runs.
    HumanEval with reasoning on a second time: 153 of 164 in `evals` against v0.7.3's 159 and 157 (2026-12-14), misses
    that differ from run to run."""
    matrix("nvfp4-v0.10.0-aime-on", "nvfp4:long", "v0.10.0", "-evals-aime-on", "--ram-reserve-mib 2048", "--workloads=",
           "--evals", "aime25,humaneval", "--reasoning", "on", "--no-prefill")


def evals():
    matrix("nvfp4-v0.10.0-evals", "nvfp4:long", "v0.10.0", "-evals", "", "--workloads=", "--evals",
           "humaneval,math500,aime25", "--no-prefill")


STEPS = {"placement": placement, "versions": versions, "strict": strict, "stq25": stq25, "chunks": chunks, "rstrata": rstrata,
         "flyx2": flyx2, "flyx3": flyx3, "tiers-gguf": tiers_gguf, "tiers-gguf2": tiers_gguf2, "strict-live": strict_live,
         "strict-chunks": strict_chunks, "strict-auto": strict_auto, "strict-auto-2": strict_auto2, "strict-retry": strict_retry,
         "betelgeuse-v0.10.1": betelgeuse_101, "gguf-faults": gguf_faults, "gguf-cold": gguf_cold, "gguf-probe": gguf_probe, "gguf-lazyoff": gguf_lazyoff, "gguf-lazyoff2": gguf_lazyoff2, "rstrata-probe": rstrata_probe, "strata-v0.2.37": strata_237, "inkling-late": inkling_late,
         "engines": engines, "build-main": build_main, "small": small, "small-runs": small_runs, "tiers-small": tiers_small, "aime-on": aime_on, "tiers": tiers,
         "ple-ram": ple_ram, "stq4": stq4, "loops": loops, "evals": evals}

if __name__ == "__main__":
    DRY = "--dry-run" in sys.argv
    names = [a for a in sys.argv[1:] if a != "--dry-run"] or list(STEPS)
    if unknown := [n for n in names if n not in STEPS]:
        sys.exit(f"unknown: {', '.join(unknown)}; choose from {', '.join(STEPS)}\n\n{__doc__}")
    with awake.keep_awake("locallm benchmark queue"):
        for n in names:
            say(f"{n} start")
            STEPS[n]()
            say(f"{n} done")
