"""Start an OpenAI-compatible server for Qwen4-35B-A3B at http://127.0.0.1:8090/v1

For daily use start a preset instead: `make daily` (scripts/start.py, docs/GUIDE.md). This is the launcher underneath, with
every stack and mode.

  python scripts/serve.py                                  # Basalt + the STQ 2.5 v3 pack, 256K context
  python scripts/serve.py --runtime basalt-v0.11.0         # another installed Basalt
  python scripts/serve.py --mode fast
  python scripts/serve.py --stack betelgeuse               # or llamacpp, rstrata, l0xre, strata, qwen4fast, fermion
  python scripts/serve.py --engine-args="--vision off"     # extra engine flags, appended as they are (the last one wins)
  python scripts/serve.py --dry-run                        # print the command only

Modes
  long  256K context, NVFP4 KV (Basalt's default here). As fast as `fast` with the NVFP4 pack; KV costs +0.006 KLD.
        llama.cpp: 128K. Betelgeuse, L0xRE: 144K. RustingStrata: 160K. Strata: 256K. qwen4fast: 256K, int4 KV.
  fast  64K context, int8 KV (llama.cpp: 32K). The default for every stack but Basalt.
  mtp   Basalt only: the MTP drafter instead of DFlash2. ~0.5 GiB less VRAM; try when VRAM is tight.
  max   The model's full 1M context (Basalt, qwen4fast). Experts move to RAM to make room, so it writes slower; close other
        apps first (Basalt stops a request when free RAM drops under 2 GB).
"""

import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import ssd_guard  # noqa: E402

GUARD_RC = {"load": 71, "reads": 72, "paging": 73, "chunk": 75}  # exit codes when scripts/ssd_guard.py stopped the server
MODEL = {"basalt": "basalt-stq-2.5-v3", "qwen4fast": "qwen4fast-iq3xxs", "strata": "strata-balanced-v3", "fermion": "neutrino-2"}  # others: gguf-iq4xs
STACKS = ("basalt", "llamacpp", "prism", "qwen4fast", "rstrata", "l0xre", "betelgeuse", "strata", "flyx", "fermion")
# How llama.cpp drafts for a model whose GGUF has no drafter of its own: (the pin that holds one, its type, tokens per round), or None.
GGUF_DRAFTER = {"minicpm5-15b-q4km": ("minicpm5-15b-dspark", "draft-dspark", "7"), "ornith15-9b-q6k": None, "nanbeige43-3b-q6k": None,
                "muse15-gguf-iq2s": ("muse15-gguf-iq2s", "draft-dflash", "15"), "muse15-gguf-iq3xxs": ("muse15-gguf-iq2s", "draft-dflash", "15"),
                "mistral5-nano-gguf-iq2xxs": None, "cascade3-q2": ("cascade3-dflash2-m", "draft-dflash", "7")}
L0XRE_PROFILE = {"muse15-l0xre-low": "glimmer-low", "muse15-l0xre-low-v2": "glimmer-low"}  # a pack made for L0xRE: the profile in its runtime folder
# Small models that sit on the card whole (the user, 2026-12-25: half of what `daily` takes): every layer there, one conversation at a time
# (llama.cpp's automatic four slots take more of the card), and no --fit, which would move layers to the CPU instead of saying no.
WHOLE_ON_CARD = {"muse15-l0xre-low", "muse15-l0xre-low-v2", "bonsai25-ptq1", "bonsai25-q2", "ornith15-9b-q6k", "minicpm5-15b-q4km", "nanbeige43-3b-q6k", "muse15-gguf-iq2s", "muse15-gguf-iq3xxs",
                 "cascade3-q2", "neutrino-2"}


def basalt_memory_flags(mode, extra):
    """Prompt chunk and RAM reserve for the NVFP4 pack, by free RAM. Basalt places the pack's RAM-tier experts once, at
    start: every expert fits in RAM from ~16 GiB available (~15 with --vision off); at 13.3 GiB, 5.6 GiB went to the SSD and
    code was written at 0.4x (2026-12-13)."""
    avail, flags = c.ram_available_gib(), []
    vision_off = re.search(r"--vision\s+off", extra)
    line = 15 if vision_off else 16
    if avail < line:
        c.warn(f"{avail} GiB RAM available. Basalt keeps every expert in RAM from ~{line} GiB; below that it reads some from")
        c.warn("the SSD while generating (measured: 0.4-0.5x code speed at 13.3 GiB). Close RAM-heavy apps before starting.")
        if not vision_off:
            c.warn("Without image input, --vision off lowers the line by ~1 GiB (make low-ram-ssd).")
        c.warn("See docs/TUNING.md section 1b; `make check` lists the apps holding RAM.")
    # A long prompt's KV cache takes the GPU expert cache's last slots; Basalt's RAM copy holds those slots' experts only as
    # far as free RAM at start allowed, and the CPU reads the rest from the SSD while writing (BENCHMARKS 2026-12-14, long
    # context): 556K-token prompts wrote 456-542 tok/s from 19.3 GiB available, 249-373 at 17.75 GiB.
    if mode == "max" and avail < 19.3:
        c.warn(f"{avail} GiB RAM available: prompts past ~500K tokens will write at about half speed "
               "(measured from 19.3 GiB: full speed).")
    # Prompt chunk and pinned RAM copy (docs/TUNING.md section 1d, measured 2026-12-13/14 on `long`). A prompt chunk borrows
    # GPU expert-cache slots; those without a copy in Basalt's RAM copy are re-read from the SSD after every chunk. 16K
    # chunks borrow 2,004 slots, and the RAM copy holds that many slot copies from ~19.0 GiB available (2,058-2,112 at
    # 18.9-19.0 GiB, 1,148-1,189 at 18.0): below it 8K chunks (1,143 slots) read faster (agent prompt +19% at 18.0 GiB, +13%
    # and 128K prompts 1.4x at 16.5 GiB, writing level); from it 16K reads 3-5% faster (3 starts each at 19.0 and at 19.5
    # GiB). Either reads 32K-128K prompts ~2x faster than Basalt's own (auto) chunk.
    if not re.search(r"--prefill(\s|$)", extra):
        chunk = 8192 if avail < 19.0 else 16384
        flags += ["--prefill", str(chunk)]
        print(f"  {avail} GiB RAM available: --prefill {chunk} (prompt chunk, docs/TUNING.md section 1d).")
    # Basalt sizes its RAM copy of the experts at ~(available - 7.95 GiB) with them and pins it only up to ~12.0 GiB (vision
    # on; ~12.6-13.1 off, with the copy ~0.7 GiB larger); a pageable copy writes 4.5-8.5% slower. Above ~19.6 GiB
    # available, raise --ram-reserve-mib by as much to keep the copy pinned; below it keep the default 2048, since the
    # reserve also raises Basalt's RAM floor (the expert-placement cliff, section 1b).
    if "--ram-reserve-mib" not in extra and avail > 19.6:
        reserve = 2048 + 256 * math.ceil((avail - 19.6) * 4)  # 1 GiB per GiB, in 256 MiB steps
        flags += ["--ram-reserve-mib", str(reserve)]
        print(f"  {avail} GiB RAM available: --ram-reserve-mib {reserve} keeps Basalt's RAM copy under the pin limit.")
    return flags


def basalt(a, model):
    d = os.path.join(c.RUNTIME, a.runtime or c.default_pin("basalt"))
    built = os.path.join(d, "locallm-build.json")
    if os.path.exists(built):
        with open(built, encoding="utf-8-sig") as f:
            print(f"  runtime {os.path.basename(d)}: built from source, {json.load(f)['commit']}")
    os.environ["NEST_SELF_AWARE"] = "0"  # Nest-LLM, a fork, would tell the model about this PC in every prompt
    cmd = [os.path.join(d, "bin", c.exe("basalt")), "serve", "--model", model, "--gpu", "0", "--host", a.listen,
           "--port", str(a.port), "--vision", "dynamic"]
    if a.allow_ssd and c.has_ngram_table(a.model):  # reads the 10.7 GiB n-gram table from the SSD, row by row
        cmd += ["--ple-io", "direct"]
    cmd += {"fast": ["--kv", "int8", "--max-context", "65536"],
            "long": ["--kv", "nvfp4", "--max-context", "262144"],
            "mtp": ["--kv", "int8", "--max-context", "65536", "--drafter", "mtp"],
            "max": ["--kv", "nvfp4", "--max-context", "1048576"]}[a.mode]
    if a.model == "basalt-nvfp4":
        cmd += basalt_memory_flags(a.mode, a.engine_args)  # before --engine-args, which Basalt reads last (last wins)
    return d, cmd


def rstrata(a, model):
    # RustingStrata v1.8.5 (pure Rust, one program). Pass shard 1 only: shard 2 (n-gram table) opens as part of the split.
    # The context default is 4096, so always set --ctx. MTP is off unless --mtp N (or a calibration file) says otherwise;
    # --mtp 1 is its own best on Qwen4. --pin / --arena do nothing on Windows with 32 GB RAM. NVRTC 13.0.2 from the Basalt
    # build toolchain, so it never picks up the system's CUDA 12.9 one.
    d = os.path.join(c.RUNTIME, a.runtime or c.default_pin("rstrata"))
    for sub, var in (("cache", "XDG_CACHE_HOME"), ("data", "XDG_DATA_HOME")):  # cubins, calibration, expert profile; usage
        os.environ[var] = os.path.join(d, sub)
        if not a.dry_run:
            os.makedirs(os.environ[var], exist_ok=True)
    os.environ["STRATA_NO_UPDATE_CHECK"] = "1"
    if c.WIN:
        os.environ["STRATA_NVRTC"] = os.path.join(c.HOME, "toolchain", "cuda-13.0.2", "bin", "x64", "nvrtc64_130_0.dll")
    return d, [os.path.join(d, c.exe("rustingstrata")), "serve", "--model", model, "--gpu", "--backend", "cuda", "--addr",
               f"{a.listen}:{a.port}", "--alias", "qwen4", "--no-webui", "--parallel", "1",
               "--ctx", "163840" if a.mode == "long" else "65536", "--kv", "q8", "--mtp", "1"]


def flyx(a, model):
    # FLYX v0.4.1 (enwove/flyx, one program). Shard 1 of the split GGUF; shard 2 (the n-gram table) is read from beside it.
    # --ple host keeps the whole table in RAM (auto falls back to reading it from the SSD when it doesn't fit). It places
    # experts itself (VRAM, then RAM); KV fp8; MTP / DFlash2 / prompt lookup are on by default.
    d = os.path.join(c.RUNTIME, a.runtime or c.default_pin("flyx"))
    return d, [c.flyx_exe(d), "serve", model, "--host", a.listen, "--port", str(a.port), "--name", "qwen4",
               "--ctx", "262144" if a.mode == "long" else "65536", "--kv", "fp8", "--ple", "host", "--no-browser", "--no-monitor", "-v"]


def fermion(a, model):
    # Neutrino-2 on its makers' runtime, a Python server with compiled CUDA kernels. Its Python lies in the runtime folder, so the guards see
    # the server. By itself it writes old conversations (up to 6 GB) and the starts of prompts to the SSD and reads them back, and asks Hugging
    # Face for a file once per version, which counts its users: all off. One conversation at a time: several would each take their share of the card.
    d = os.path.join(c.RUNTIME, a.runtime or c.default_pin("fermion"))
    os.environ.update(FERMION_HOME=os.path.join(d, "home"), FERMION_CONV_SPILL_GB="0", COLLIDER_NO_PREFIX_CACHE="1", HF_HUB_OFFLINE="1", FERMION_NO_UPDATE_CHECK="1",
                      FERMION_NEUTRINO2_MODEL=model, FERMION_NEUTRINO2_SPEC=c.model_file("neutrino-2-draft"), PYTHONUTF8="1")
    return d, [c.own_python(d), "-m", "fermion.cli", "serve", "neutrino-2", "--host", a.listen, "--port", str(a.port), "--parallel", "1",
               "--ctx", "131k" if a.mode == "long" else "65k"]


def strata(a, model):
    # Strata on its own packs; the version is the pin --runtime names (default "strata", v0.2.32). `strata launch` builds
    # the run config and serves in the background; scripts/strata_setup.py saved that config per mode and version, and
    # `strata serve --profile` serves it here in the foreground (its Python front end, the engine as a child).
    name = a.runtime or c.default_pin("strata")
    rt = c.PINS["runtimes"].get(name, {})
    if not rt.get("terminal"):
        c.die(f"no Strata pin '{name}' in config/pins.json")
    root = os.path.join(c.RUNTIME, "strata")
    d = os.path.join(root, "terminal", rt["terminal"])
    os.environ["STRATA_COMPONENTS_DIR"] = os.path.join(root, rt["components"])
    os.environ["PYTHONUTF8"] = "1"
    build = re.sub(r"-v\d+$", "", a.model.removeprefix("strata-"))
    cfg = os.path.join(root, f"run-{build}-{a.mode}-{rt['version']}.json")
    if not os.path.exists(cfg) and not a.dry_run:
        c.die(f"no {cfg}. Run: python scripts/strata_setup.py --build {build} --mode {a.mode} --runtime {name}")
    python = os.path.join(d, "python", *(["python.exe"] if c.WIN else ["bin", "python3"]))
    return d, [python, os.path.join(d, "strata.py"), "serve", "--profile", cfg, "--host", a.listen, "--port", str(a.port)]


def l0xre_pack(a, d):
    # L0xRE's own packs, with the profile it ships for them. Its launcher works out flags and settings for this card and prints them; the server is
    # started from here, because the launcher takes no settings and one of the profile's maps the token table, which would then be read from the SSD
    # while it answers (inferred from its name). --engine-args="--low-vram on" is the launcher's switch for ~250 MiB less of the card.
    low = re.search(r"--low-vram[ =](\w+)", a.engine_args)
    a.engine_args = a.engine_args.replace(low[0], "") if low else a.engine_args
    out = subprocess.run([sys.executable, "-I", os.path.join(d, "launch.py"), "--profile", L0XRE_PROFILE[a.model], "--models-dir", os.path.join(c.MODELS, a.model),
                          "--no-download", "--no-vision", "--host", a.listen, "--port", str(a.port), "--low-vram", low[1] if low else "auto", "--print-command"],
                         capture_output=True, text=True)
    if out.returncode:
        c.die(f"L0xRE's launcher: {(out.stderr or out.stdout).strip()[-400:]}")
    plan = json.loads(out.stdout[out.stdout.index("{"):])
    if "--no-backend-sampling" in a.engine_args:  # ours: the profile samples on the card, which llama.cpp turns off when a thinking limit is set and L0xRE seems not to (B-436)
        a.engine_args = a.engine_args.replace("--no-backend-sampling", "")
        plan["argv"].remove("--backend-sampling")
    os.environ.update(plan["env"], L0XRE_MAP_TOKEN_EMBD="0")
    if not c.WIN:
        os.environ["LD_LIBRARY_PATH"] = os.pathsep.join(os.path.join(d, x) for x in ("bin", "vendor"))
    # The profile reads prompts with 12 threads that only wait for the card: 21% of the CPU, 5% with two, at the same speed (BIBLE B-435)
    return d, [*plan["argv"], "-c", "131072" if a.mode == "long" else "65536", "-tb", "2", "-tbd", "2", "--load-mode", "none", "--alias", a.model]


def l0xre(a, model):
    # L0xRE-Runtime v0.1.8.1 (a llama.cpp fork, binaries only) through its own launcher and qwen4-512k profile, with our
    # Unsloth shard 1 (shard 2 beside it) and its pinned DFlash2 drafter. The profile places nothing by itself (--fit off):
    # --n-cpu-moe 20 keeps layers 0-19's experts in RAM. Its 2,048-token thinking cap is lifted. A settings file carries the
    # flags. On this desktop (2026-12-14 23:59) the profile's mmap load and host-RAM KV left 1.2 GB of RAM available and
    # wrote prose at 19.9 write tok/s with the GPU 15% busy (BIBLE B-251), so `--load-mode none` (as for llama.cpp, B-245)
    # and `-kvo` (KV back on the GPU: q4_0 at 64K fits in the VRAM the profile leaves free) come after the profile's flags.
    root = os.path.join(c.RUNTIME, a.runtime or c.default_pin("l0xre"))
    d = (glob.glob(os.path.join(root, "L0xRE-*")) or [root])[0]  # the archive unpacks to one versioned folder
    if a.model in L0XRE_PROFILE:
        return l0xre_pack(a, d)
    draft = os.path.join(c.MODELS, "gguf-dflash2-l0xre")
    extra = ["-c", "147456" if a.mode == "long" else "65536", "--n-cpu-moe", "20", "--load-mode", "none", "-kvo",
             "--reasoning-budget", "-1", "--alias", "qwen4", *a.engine_args.split()]
    a.engine_args = ""
    settings = os.path.join(root, "settings-locallm.json")
    if not a.dry_run:
        with open(settings, "w", encoding="ascii") as f:
            json.dump({"profile": "qwen4-512k", "host": a.listen, "port": a.port, "models_dir": draft, "model": model,
                       "draft": os.path.join(draft, "qwen4-dflash2-q6_k.gguf"), "vision": False, "download": False,
                       "low_vram": "off", "extra_args": extra}, f, indent=1)
    return d, [sys.executable, "-I", os.path.join(d, "launch.py"), "--settings", settings, "--no-download"]


def betelgeuse(a, model):
    # Betelgeuse v0.10.0 built here for sm_120 (scripts/build_betelgeuse.py; the release archives are sm_86-only). Its
    # documented "legacy" path: Q4_0 KV on the GPU (BasinKV, its host-RAM KV, checks for sm_86 only), CPU-held experts read
    # into RAM (--load-mode none), the n-gram table read on demand (--lazy-mode on), its GPU cache for hot CPU experts, and
    # its DFlash2 drafter "Sagittarius-A" with batched verification. The maintainers' layout was for 12 GB cards
    # (--n-cpu-moe 25); here 20 layers' experts stay in RAM, as for l0xre. --runtime names another folder: a source build
    # (betelgeuse-<sha>) or a release archive (betelgeuse-v0.10.1: sm_86 PTX the driver compiles for sm_120, same flags).
    builds = sorted(glob.glob(os.path.join(c.RUNTIME, "betelgeuse-*", "locallm-build.json")), key=os.path.getmtime)
    if not (a.runtime or builds):
        c.die("no runtime/betelgeuse-<sha>: run `make build-betelgeuse`")
    d = os.path.join(c.RUNTIME, a.runtime) if a.runtime else os.path.dirname(builds[-1])
    ctx = "147456" if a.mode == "long" else "65536"
    return d, [os.path.join(d, "bin", c.exe("bel-server")), "-m", model, "--ple",
               model.replace("00001-of-00002", "00002-of-00002"), "--host", a.listen, "--port", str(a.port), "-a", "qwen4",
               "-c", ctx, "-b", "512", "-ub", "512", "-np", "1", "-ngl", "99", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
               "-t", "8", "-tb", "8", "--load-mode", "none", "--lazy-mode", "on", "--cache-ram", "0", "--fit", "off",
               "--n-cpu-moe", "20", "-ot", r"per_layer_token_embd\.weight=CPU",
               "--moe-cache-mib", "1024", "--moe-cache-cpu-share", "0", "--prefill-ubatch", "2048",
               "--spec-type", "draft-dflash2", "-md",
               os.path.join(c.MODELS, "gguf-dflash2-sagittarius", "Qwen4-35B-A3B-DFlash2-MXFP4.gguf"),
               "-ngld", "99", "-ctkd", "bf16", "-ctvd", "bf16",
               "--spec-draft-n-ubatch", "64", "--spec-draft-n-max", "7", "--spec-draft-n-min", "1", "--spec-draft-p-min", "0",
               "--spec-draft-adaptive", "--spec-verify", "batched"]


def qwen4fast(a, model):
    # Build the engine command here so engine flags reach it (its serve.py has no pass-through). --vram-reserve-mb 1280: the
    # default 768 leaves 0 MiB free on a display-attached card, and Windows then pages VRAM (measured +2-8% tok/s).
    d = os.path.join(c.RUNTIME, "qwen4fast")
    w = os.path.dirname(model)
    ctx = {"long": "--max-seq 262144 --kv int4", "max": "--max-seq 1048576 --kv int4"}.get(a.mode, "--max-seq 65536 --kv int8")
    engine = (f'"{os.path.join(d, c.exe("qwen4_fast_iq"))}" --model "{os.path.join(w, "qwen4_iq.q4iq")}" '
              f'--ple-gguf "{os.path.join(w, "Qwen4-35B-A3B-ngram-IQ4_NL.gguf")}" '
              f'--dflash "{os.path.join(w, "dflash2_q4.q4iq")}" {ctx} --vram-reserve-mb 1280 {a.engine_args.strip()} --serve-stdin')
    a.engine_args = ""
    os.environ["PYTHONUTF8"] = "1"
    python = os.path.join(d, ".venv", *(["Scripts", "python.exe"] if c.WIN else ["bin", "python"]))
    return d, [python, os.path.join("tools", "serve.py"), "--models-dir", os.path.join(c.MODELS, a.model), "--track",
               "iq3_xxs", "--mode", "hybrid", "--host", a.listen, "--port", str(a.port), "--model-id", "qwen4",
               "--engine-cmd", engine]


def llamacpp(a, model):
    # --fit (default on) sizes GPU layers / CPU experts to free VRAM. Don't add -ot: any tensor override makes --fit abort,
    # and on Windows the weights then overflow into shared memory (measured: 7 tok/s instead of 50-110). MTP is grafted into
    # every Unsloth quant of Qwen4; draft-mtp uses it. Sampling = Qwen's thinking-mode defaults.
    # Inkling 2 Mini's drafter is a file of its own (dspark-*.gguf in the pin). Its experts all stay in pinned RAM (13.4 GiB of UD-IQ4_XS)
    # with the most used ones cached on the card, and the CPU computes 95% of the misses: with 8 GiB of the card 49 / 68 / 70 write
    # tok/s on prose / code / edits against 27 / 39 / 36 with --fit alone, and a 26K prompt read twice as fast (2026-12-23,
    # card10-probe). One slot: four take 1.9 GiB of the card. A PC short of RAM passes --moe-cache-mib 0 for --fit alone.
    d = os.path.join(c.RUNTIME, a.runtime or c.default_pin(a.stack))
    dspark = [f for f in c.PINS["models"][a.model]["files"] if f.startswith("dspark-")]
    draft = ["--spec-type", "draft-dspark", "-md", os.path.join(os.path.dirname(model), dspark[0]), "-np", "1"] if dspark else \
        ["--spec-type", "draft-mtp"]
    n_max = "3"
    if dspark and "--moe-cache" not in a.engine_args:
        draft += ["--moe-cache-fit", "--moe-cache-cpu-share", "0.95"]
    if a.model in GGUF_DRAFTER:
        pin, kind, n_max = GGUF_DRAFTER[a.model] or (None, "none", "0")
        draft = ["--spec-type", kind] + (["-md", c.model_file(pin, "dflash-")] if pin else [])
    if a.model.startswith("bonsai"):  # its maker's setting for RTX 50 cards (presets/llama.cpp/mtp-cuda.json in the model's repo)
        draft += ["--spec-draft-p-min", "0.1"]
    if re.search(r"--spec-type[ =]none", a.engine_args):  # llama.cpp starts a drafter for its -md file whatever --spec-type says
        draft, n_max = [], "0"
    if a.model in WHOLE_ON_CARD:
        # 2 threads for reading: the default of all cores took 74-83% of the CPU for as long as a prompt lasts, 2 take 5-8% at the same speed (BIBLE B-421)
        draft += ["-ngl", "99", "-fit", "off", "-np", "1"]
        if not c.last_flag(a.engine_args, "-ngl"):  # with layers in RAM the CPU does compute them, and checks the drafter's guesses with these threads: 46-60 write tok/s became 12-17
            draft += ["-tb", "2", *(["-tbd", "2"] if "-md" in draft else [])]
    return d, [os.path.join(d, c.exe("llama-server")), "-m", model, "--host", a.listen, "--port", str(a.port),
               "-c", "131072" if a.mode == "long" else "32768", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
               *draft, *(["--spec-draft-n-max", n_max] if n_max != "0" else []),
               "--temp", "1.0", "--top-p", "0.95", "--top-k", "20", "--min-p", "0.0", "--alias", "qwen4" if c.has_ngram_table(a.model) else a.model]


prism = llamacpp  # PrismML's build of it, for Ternary Bonsai's PTQ1_0 files


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stack", choices=STACKS, default="basalt")
    p.add_argument("--model", help="a model in config/pins.json (default: the stack's own)")
    p.add_argument("--mode", choices=("fast", "long", "mtp", "max"), help="default: long for basalt, fast for the others")
    p.add_argument("--port", type=int, default=8090)
    p.add_argument("--listen", default="127.0.0.1", help="address to listen on (default: this PC only)")
    p.add_argument("--api-key-file", default="", help="file with the key every request must carry (not for Strata)")
    p.add_argument("--runtime", default="", help="an installed version: its pin (basalt-v0.8.0, strata-v0.2.37; "
                                                 "`make versions`) or a source build (basalt-8a71034, betelgeuse-c4a4d2f). "
                                                 "Default: the engine's \"default\" in config/pins.json (Betelgeuse: "
                                                 "the newest source build)")
    p.add_argument("--engine-args", default="", help='extra engine flags: --engine-args="--vision off"')
    p.add_argument("--allow-ssd", action="store_true", help="let the engine read the model from the SSD while it runs (only the "
                                                            "start.py presets named *-ssd pass this)")
    p.add_argument("--page-limit-mib", type=int, default=0, help="stop the server once the page file has grown this much "
                                                                 "(matrix.py passes it; 0: warn only)")
    p.add_argument("--dry-run", action="store_true", help="print the command only")
    a = p.parse_args(argv)
    a.model = a.model or MODEL.get(a.stack, "gguf-iq4xs")
    a.mode = a.mode or ("long" if a.stack == "basalt" else "fast")
    if a.mode == "mtp" and a.stack != "basalt" or a.mode == "max" and a.stack not in ("basalt", "qwen4fast"):
        c.die(f"mode {a.mode} is not set up for {a.stack}")
    if not a.allow_ssd:  # the no-SSD rule (the user, 2026-12-22)
        a.engine_args = c.no_ssd_args(a.stack, a.engine_args, a.model)
        if (where := c.table_on_ssd(a.stack, a.engine_args, a.model)) is not False:
            c.die(f"{a.stack} started this way {'reads' if where else 'may read'} {a.model} from the SSD while it runs, and nothing "
                  "here does that unless its name says so: `make low-ram-ssd`, or --allow-ssd")
        if c.last_flag(a.engine_args, "--kv-disk"):  # Basalt v0.11.0: the conversation's memory in a file, written while it answers
            c.die("--kv-disk keeps the conversation's memory on the SSD while the model runs, and nothing here does that")
    if a.api_key_file and a.stack not in ("basalt", "betelgeuse", "llamacpp", "prism", "l0xre"):
        c.die(f"an API key is not set up for {a.stack}")
    if a.model not in c.PINS["models"]:
        c.die(f"unknown model '{a.model}'. Known: {', '.join(c.PINS['models'])}")
    model = c.model_file(a.model)
    if not os.path.exists(model) and not a.dry_run:
        c.die(f"model not installed: {model}\nRun: python scripts/install.py --stack {a.stack} --model {a.model}")
    if not a.dry_run:
        c.add_cuda13_to_path()

    free = c.gpu_free_mib()
    if 0 <= free < 14000 and a.model not in WHOLE_ON_CARD:
        c.warn(f"Only {free} MiB VRAM free. Published 16 GB numbers assume ~15.5 GiB. Fewer experts will stay on the GPU.")
        c.warn("Close GPU-heavy apps (browsers, games, Electron apps), or drive the display from the iGPU. See docs/TUNING.md.")
        if a.stack == "basalt" and free < 12000:
            c.warn("Also consider --mode mtp (the MTP drafter is ~0.5 GiB smaller than DFlash2).")

    d, cmd = globals()[a.stack](a, model)
    cmd += ["--api-key-file", a.api_key_file] if a.api_key_file else []
    cmd += a.engine_args.split()
    if not a.dry_run and not os.path.exists(cmd[0]):
        c.die(f"{cmd[0]} is not installed (python scripts/install.py --stack {a.stack})")
    c.step(f"{a.stack} / {a.model} / mode {a.mode}")
    print("  " + " ".join(cmd))
    if a.dry_run:
        return 0
    print(f"  API: http://{a.listen}:{a.port}/v1   (Ctrl+C to stop)")
    guard = {} if a.allow_ssd else ssd_guard.start(page_limit_mib=a.page_limit_mib)
    proc = subprocess.Popen(cmd, cwd=d)
    c.keep_full_speed(proc)
    try:
        rc = proc.wait()
        if guard:
            guard["thread"].join(10)  # it notices the server is gone within a poll
        return GUARD_RC.get(guard.get("stopped"), rc)
    except KeyboardInterrupt:  # the engine got the same Ctrl+C: give it time to leave, then make sure
        try:
            proc.wait(15)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            proc.kill()
        c.stop_servers()
        print("stopped")
        return 0


if __name__ == "__main__":
    sys.exit(main())
