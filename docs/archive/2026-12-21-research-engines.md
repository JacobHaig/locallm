# Engines for Qwen4-35B-A3B: new versions and new projects (research, 2026-12-21)

Research only: nothing here was downloaded, installed or measured. Versions, dates, asset names, sizes and SHA-256
come from the GitHub releases API on 2026-12-21 (afternoon, UTC). Every speed below is **posted by** someone else and
not reproduced on this PC. The repo last checked releases on 2026-12-15 ([LANDSCAPE.md](../LANDSCAPE.md),
`config/pins.json`).

On "SHA-256 published?": since 2025 GitHub's API returns a `digest` (SHA-256) for every release asset, so a hash can
always be pinned from the API, as `pins.json` already does for Linux builds. The column below says whether **the project
itself** publishes a checksum file or a signed manifest beside the assets.

## The finding that matters most: the n-gram table, not the experts, is what reads the SSD

The operator rejects SSD reads during generation. Qwen4-35B-A3B has a ~20B-parameter n-gram embedding table (PLE /
Engram; 10.7 GiB at IQ4_NL, 19-21 GB at Q8) read a few rows per token. Most engines read it **from the SSD by default**,
whatever they do with the experts:

- **Basalt, as `serve.py` starts it today, reads the SSD on every token.** `scripts/serve.py` line 86 passes
  `--ple-io direct`, and Basalt's own configuration page (v0.10.0) says: "`direct`: rows are read from the SSD in 4 KiB
  reads, so the table takes no RAM of its own; `ram`: the whole table is locked in RAM at start". Basalt's Qwen4 model
  page (main, 2026-12-20, 42b42fd) adds: "the 10.73 GiB n-gram table stays on NVMe".
- So "no SSD" with Basalt means `--ple-io ram`: **+10.73 GiB of locked RAM**. With the stock NVFP4 pack, ~7 GiB of
  experts already sit in RAM on this PC (STACKS.md), and AGENTS.md says Basalt needs ≥16 GiB available just to keep
  every expert in RAM. 7 + 10.7 GiB plus Basalt's 2 GiB RAM guard is about what this desktop has available on a good
  day (16-21 GiB). Inferred, not measured: `--ple-io ram` with the NVFP4 pack would likely push experts to the SSD
  instead, which defeats the point. A pack with fewer bytes of experts (STQ 3.0 or 4.0, below) is the likely way to fit
  "every weight in VRAM + RAM" on 32 GB.
- The same pattern holds elsewhere: Betelgeuse as started here (`--lazy-mode on`) reads the table on demand; SmallTide
  reads it "zero-copy" from NVMe with a 64 MiB hot-row cache; Extensa streams it from NVMe by design; LiteRT-LM
  demand-pages it from storage; Strata's Qwen4 tiers keep it on the SSD (PC Watch, 2026-12-14). Engines with a documented
  whole-table-in-RAM switch: Basalt `--ple-io ram`, FLYX `--ple host`, seppia `--ple-io ram`, YASAKANI's host-RAM
  `.ple4` sidecar (the default; `--ple-mode mmap` is the low-RAM option), llama.cpp / ik_llama.cpp / Betelgeuse with
  `--load-mode none` and without `--lazy-mode`.

Recommendation: before any engine test, decide whether the existing default counts as SSD streaming. If it does, the
first test is Basalt v0.10.0 with `--ple-io ram`, on NVFP4 and on the STQ 3.0 / 4.0 packs, reading
`[server] ram floor ... experts on SSD` and the `placed` numbers each time.

## Summary table

Pinned versions are from `config/pins.json`. "No-SSD": can every weight sit in VRAM + RAM with nothing read from the
SSD during generation, on 16 GB VRAM + 32 GB RAM, and how.

### Engines already in LANDSCAPE

| Engine | Newest (date) | vs pinned | Windows x64 asset (size) | SHA-256 by project? | Min GPU | No-SSD possible + how | Install needs (Windows) | Recommendation |
|---|---|---|---|---|---|---|---|---|
| Basalt | **v0.10.0** (2026-12-19); v0.9.0 (2026-12-18) | v0.7.3 default, v0.8.0 beside it | `basalt-v0.10.0-windows-x64.zip` (98.3 MB) | signed `release.json` + `.minisig`; no SHA256SUMS | sm_120 (Blackwell only) | Yes, tight: `--ple-io ram` (+10.73 GiB locked); experts in RAM need ≥16 GiB available | Prebuilt zip; cuBLAS 13 DLLs beside `basalt.exe`; driver R580+; Python 3.12-3.14 `.venv` via `uv sync` | **Test first** (v0.10.0): Qwen4 fixes for long greedy output, agent resume, layer split, WDDM pin budget |
| Strata (Niko1221) | **v0.2.36** (2026-12-20; engine hotfix 0.1.88) | v0.2.32 | `Strata-0.2.36-windows-x64-setup.exe` (102.0 MB), `strata-control-0.1.87-windows-x86_64.zip` (66.1 MB); Qwen4 engine for NVIDIA still `strata-engine-0.1.84-windows-x86_64-cuda-cuda13.tar.gz` (533.0 MB, v0.2.34) | SHA256SUMS.txt + install-manifest.txt + signed feed | CUDA 13 engine: RTX 20+ (sm_75), driver 580.65+ | Not documented for Qwen4; PC Watch (2026-12-14) reports its n-gram table on the SSD | Installer or `install.ps1` + `strata launch`; the app fetches engines from the feed | Watch: no NVIDIA Qwen4 code change since 0.2.34; re-test only to try `STRATA_SM120_PERF` on Compact |
| Betelgeuse | v0.10.0 (2026-12-10); main says 0.10.1 since 2026-12-14, **no tag** | same | `betelgeuse-0.10.0-windows-x86_64-cuda13.zip` (491.7 MB) | SHA256SUMS.txt + install-manifest.txt | Release zips sm_86 only; sm_120 only by source build (`build_betelgeuse.py`) | Yes: `--load-mode none` without `--lazy-mode` (the PLE shard then takes ~11.5 GB of RAM) | Source build: CUDA 13.0.2 redistributables + VS 2022 Build Tools (repo script) | Watch for a v0.10.1 tag |
| RustingStrata | **v1.8.7** (2026-12-20); v1.8.6 (2026-12-17) | v1.8.5 | `rustingstrata-windows-x86_64.exe` (37.2 MB) | No (API digest only) | sm_61 (Pascal) and newer, via NVRTC | Not documented; GGUF placement flags not checked | One exe; needs `nvrtc64_130_0.dll` or `nvrtc64_120_0.dll` on PATH | Watch: 1.8.6/1.8.7 add `--kv q5`, DeepSeek and NemoChonk; nothing for Qwen4 |
| L0xRE-Runtime | **v0.1.8.2** (2026-12-15 14:55) | v0.1.8.1 | `L0xRE-v0.1.8.2-windows-sm120.zip` (655.5 MB) | SHA256SUMS + release manifest | per-arch zips: sm_86 / sm_89 / sm_120 | Yes as run here: no mmap (`serve.py`), KV on GPU; PLE placement in its profile not checked | Prebuilt zip, binary only (no licence file) | Test (cheap): the "CUDA 13.3 prefill fix" names native-Windows 10K prefill 3,335 → 7,879 tok/s (posted by seanyourhighness, RTX 5090) |
| llama.cpp | **b13569** (2026-12-21 13:10) | b12977 | `llama-b13569-bin-win-cuda-13.5-x64.zip` (239.8 MB) + `cudart-llama-bin-win-cuda-13.5-x64.zip` (426.3 MB) | No (API digest only) | CUDA 13.5 zip has native sm_120 | Yes: `--load-mode none`, no `--lazy-mode` | Prebuilt zip + cudart zip | Test as the fallback: Qwen4 DFlash2 fix merged (b13382, #33695), `--moe-cache-fit` (b13435), MoE cache warmup (b13563), wider Blackwell MoE tiles (b13344) |
| ik_llama.cpp | no releases (only tag `t0002`, 2025-07-22); main active 2026-12-20 | not installed | none | – | source build | Yes: same flags as llama.cpp | Source build: CUDA toolkit + VS Build Tools + CMake | Watch: Windows PLE / Engram row prefetch (#3166), faster Qwen4 indexer top-k (#3177) |
| qwen4_fast | v0.4.1 (2026-12-13), main idle since 2026-12-14 | same | `qwen4_fast-windows-x86_64.zip` (595.8 MB) | SHA256SUMS.txt + release manifest | sm_86 / sm_89 / sm_120 | Partly: maps the n-gram table into RAM (mmap; pages can be dropped and re-read) | Prebuilt zip + the tag's `tools/serve.py` | Watch (no release) |
| QEngine | **v2.5.0** (2026-12-19); v2.4.0 (2026-12-15) | not installed (2.3.0 watched) | `QEngine-2.5.0-win-x64.zip` (352.2 MB), `-setup.exe` (259.6 MB, unsigned) | `QEngine-2.5.0-win-x64.sha256` | sm_86+ (tested on RTX 3090) | **No on 32 GB**: experts (up to 16.6 GB) plus a 20.8 GB n-gram table want 64 GB; below that a disk tier reads experts with `O_DIRECT` | Zip or installer; 46 GB checkpoint download | Reject for now (no-SSD rule and disk space) |
| ExLlamaV3 | **v1.7.5** (2026-12-19) | not installed | wheels, e.g. `exllamav3-1.7.5+cu128.torch2.11.0-cp314-cp314-win_amd64.whl` (144.3 MB) | No (API digest only) | sm_80+ (Ampere; inferred from cu128 wheels) | n/a: no expert offload documented (1.7.5 adds K/V offload for sparse-MLA models only) | pip wheel, Python 3.10-3.14, PyTorch 2.8-2.11 cu128 | Reject on 16 GB (unchanged) |
| TensorFold FITQ (aktor-lab) | recipes last pinned 2026-12-12; no new engine pins | WSL wrapper | none (Linux) | SHA256SUMS on aktor-lab/TensorFold releases | sm_120 | PLE "mapped" through the page cache; offload pins 12.3-14.5 GiB | Linux + CUDA 13 + Zig, ≥24 GiB in WSL | Reject here (WSL capped at 8 GB) |
| aktor-lab Basalt fork | branches last moved 2026-12-13 (`qwen4-nvfp4` 7b1c97c15) | not installed | none (source) | – | sm_120 | as Basalt | Source build | Reject: upstream releases now move faster |
| sergqwer/strata-nvfp4 | v0.2.15-nvfp4.9 (2026-12-06) | not installed | `strata-nvfp4-v0.2.15-nvfp4.9-windows-x64.zip` (738.9 MB) | No (API digest only) | not stated (NVFP4 implies sm_120) | not checked | Prebuilt zip | Watch: no change since 2026-12-06 |
| satellitedown/qwengine | **v2.2** (2026-12-20); v2.1 (2026-12-16) | rejected 2026-12-13 | no release assets; native Windows is a source build | – | sm_86+ | **No**: still needs ≥24 GB VRAM | `setup-toolchain.ps1` + `build.bat` | Reject (24 GB minimum unchanged) |
| vLLM / SGLang / TensorRT-LLM / KTransformers / Ollama | v0.35.0 (12-08) / v1.0.0 (12-04) / 1.4.0rc8 (12-21) / v0.7.2 (10-15) / v0.40.25 (12-19) | rejected | – | – | – | – | – | Reject, reasons unchanged |

### New engines found (not in LANDSCAPE)

| Engine | Newest (date) | Windows x64 asset (size) | SHA-256 by project? | Min GPU | No-SSD possible + how | Install needs (Windows) | Recommendation |
|---|---|---|---|---|---|---|---|
| **FLYX** ([enwove/flyx](https://github.com/enwove/flyx)) | v0.4.1 (2026-12-20) | `flyx-0.4.1-windows-x86_64-cuda13.exe` (80.4 MB) or `.zip` (69.1 MB) | SHA256SUMS.txt | not stated (CUDA 13 build; posted figures on sm_120) | Yes: `--ple host` pins the whole table; experts via its "hybrid offload" | One exe, NVIDIA driver ≥580; no CUDA toolkit or Python | **Test**: Windows-native, GGUF, DFlash2 / MTP / prompt lookup; posted 255.3 tok/s, Qwen4 NVFP4 + DFlash2, RTX 5070 Ti 16 GB, Windows 11 (posted by enwove) |
| **SmallTide** ([raspy135/SmallTide](https://github.com/raspy135/SmallTide)) | v0.4.3 (2026-12-20) | `smalltide-v0.4.3-windows-x64-cuda.zip` (16.2 MB) | No (API digest only) | sm_80 | Experts yes (16 GB RAM tier by default, "0 NVMe reads" posted); PLE **no by default** (NVMe, 64 MiB hot-row cache; `SMALLTIDE_PLE_RAM_MB` raises the cache, whole-table fit not checked) | Zip + PowerShell setup; driver only. Its own 46.9 GB "Unbound" NVFP4 checkpoint (`--stock` for RadixArk's) + a 16.9 GB repacked expert store | Watch: posted 179-414 tok/s on an RTX 5070 Ti 16 GB / 32 GB RAM (posted by raspy135), but ~66 GB of disk and the PLE on NVMe |
| **seppia** ([sfumato-ai/seppia](https://github.com/sfumato-ai/seppia)) | v0.8.2 (2026-12-20) | `seppia-windows-x86_64-cu134.zip` (785.6 MB) | SHA256SUMS.txt | sm_86 | `--ple-io ram`; but it pins ~16 GiB of host RAM and asks 48-64 GB on Windows | Prebuilt zip (`install.ps1`); BUSL-1.1 licence | Watch: posted 470.9 tok/s at 16 GiB on an RTX 3090 (posted by sfumato-ai); 32 GB on Windows is below its stated floor |
| **Magnitude** ([magnitudedev/magnitude](https://github.com/magnitudedev/magnitude)) | cli 0.3.47 (2026-12-21) | `magnitude-cli-windows-x64-msvc.tar.gz` (41 MB), desktop `.exe` (389 MB) | No (API digest only) | sm_80 (Ampere) | Not guaranteed: tiers VRAM → RAM → SSD automatically; `magnitude memory set` caps RAM / VRAM but no "never read the SSD" switch is documented | Prebuilt CLI or desktop app; driver only | Watch: posted 125 tok/s on an RTX 5060 Ti 16 GB (posted by Tom Greenwald, via Wccftech) |
| **YASAKANI** ([yasakani-dev/yasakani](https://github.com/yasakani-dev/yasakani)) | v0.7.8 (2026-12-20) | `yasakani-0.7.8-win-x64.zip` (35.3 MB) | SHA256SUMS.txt | sm_86 | Yes for the PLE (`.ple4` 9.84 GiB in RAM); but the whole model sits in VRAM (Qwen4 "Quality v2" 14.59 GiB for 16 GB cards), no expert offload | Zip; Python 3.10+, driver 580+, VC++ runtime | Watch: low-bit own quants (3.20 bpw) that won't fit beside 2-5 GB of desktop VRAM |
| chonk.cpp ([V3sr/chonk.cpp](https://github.com/V3sr/chonk.cpp)) | v1.2.2 (2026-12-20) | `chonk-v1.2.2-windows-x64-cuda.zip` (875.0 MB) | SHA256SUMS.txt | CUDA 12.8 build | As llama.cpp; its 16 GB tier asks 64 GB+ RAM | Zip + Python 3 launcher | Watch: posted 137.4 tok/s Qwen4 Q4_K_M + MTP on an RTX A4000 16 GB (posted by V3sr) |
| Stralith ([Ryuchen/Stralith](https://github.com/Ryuchen/Stralith)) | v0.7.3-loop.8220aeb6 (2026-12-11) | `basalt-v0.7.3-loop.8220aeb6-windows-x64.zip` (82.0 MB) | No | sm_120 | as Basalt | Prebuilt zip or local MSVC + CUDA 13 build | Watch: Basalt v0.7.3 fork tuned for a Windows 5070 Ti 16 GB / 32 GB; upstream v0.10.0 is newer |
| qwen4-engine ([0xE2E/qwen4-engine](https://github.com/0xE2E/qwen4-engine)) | v1.5 (2026-12-05) | `qwen4-engine-win-x64-cuda13-sm120.zip` (468.8 MB) | No | sm_120 | Yes, but every routed expert (20.9 GB) is pinned in RAM: too much for 32 GB with this desktop | Zip + PowerShell launcher | Reject: posted 163.8 tok/s on an RTX 5080 Laptop (posted by 0xE2E), below Basalt here |
| Extensa ([dialectmaterial/extensa](https://github.com/dialectmaterial/extensa)) | v0.8.1 (2026-12-21) | none (Linux tarballs only); Windows is a source build | SHA256SUMS.txt + per-file `.sha256` | sm_61 | **No**: streams the 19.1 GiB PLE from NVMe by design | MSVC + Ninja + vcpkg pcre2 + CUDA 13 | Reject (SSD streaming by design) |
| FLACT ([fashffffffff/flact](https://github.com/fashffffffff/flact)) | v0.1.0 (2026-12-15) | none (Linux, sm_89 builds) | SHA256SUMS.txt | sm_80 | Yes ("zero NVMe streaming", 17 GB compiled) | Linux only | Watch (Linux only); posted 106-117.5 tok/s on an 8 GB RTX 4060 Laptop (posted by fashffffffff) |
| InferSSD ([wici-ai/inferssd](https://github.com/wici-ai/inferssd)) | 261218.696 (2026-12-18) | `inferssd-261218.696-windows-x64-cuda.zip` (737 MB) | No | – | **No**: streams experts from the SSD by design | Zip | Reject |
| TensorSharp ([zhongkaifu/TensorSharp](https://github.com/zhongkaifu/TensorSharp)) | v2026.12.09 | `tensorsharp-server-2026.12.09-win-x64-cuda.zip` (883 MB) | SHA256SUMS files | not stated | not documented | .NET 11 self-contained zip | Reject: failed to start on an RTX 5060 Ti in PC Watch's test |
| LiteRT-LM ([google-ai-edge/LiteRT-LM](https://github.com/google-ai-edge/LiteRT-LM)) | v0.21.0 (2026-12-17) | wheels / CLI (not checked) | – | WebGPU or TensorRT-RTX | **No**: the PLE is "demand-paged directly from storage"; 16 GB cards get the Q2 build (2.4 bits) | pip or CLI | Reject (Q2 and PLE from storage) |
| Quasar, perence, Flux Engine, nefon, amperegen, DUNNO | 2026-12 | – | – | 24-96 GB cards, GB10 | – | – | Reject: 24 GB+, datacenter or DGX Spark targets |

## Notes per engine

### Basalt (default)

- **v0.9.0 (2026-12-18), for Qwen4 here:** prompt-attention tiles past 32,768 cells take the union walk again
  (0.8.0's summation order changed long greedy output, #2818; this may bear on v0.8.0's looping game); agent
  conversations resume at any length (past 131,072 tokens they fell back to the root before), and after tool calls 8
  of 8 conversations resumed at the turn end against 4 of 8 (#2885); a long read yields to short requests in 65,536-token
  parts (#2331); `--conversation-idle-seconds`; the GPU plan matches the start (#2820, #2941); prompt reads copy only
  the rows CPU experts need (#2960); `--draft-vocab` on Qwen4; the automatic prompt chunk is at most 16,896 tokens.
  Windows: the 50% WDDM clamp is applied before usage and reserve are deducted (#3068, #2980); pageable layers no
  longer take synchronous PCIe fetches in decode; the CPU pool yields and balances across L3 groups (#3007); the first
  conversation switch no longer stalls ~8 s (#2906); a scheduled task's below-normal priority no longer pages the
  engine out (#2908). The 45% page-locked cap now applies on Windows and WSL2 only.
- **v0.10.0 (2026-12-19), for Qwen4:** mapped-file cache slots refill when lent for images (#3311); watchdog and
  n-gram upload error fixes (#3154, #3141); the Responses API streams thinking once; Windows builds link the MSVC runtime
  statically (#3321). Most of the rest is Muse Glimmer 1.5 and Mistral 5 Nano.
- **Main after v0.10.0 (352 commits by 2026-12-21):** `552f2c0` caps Windows available RAM by commit charge (this PC
  serves with 0.2-2.0 GiB of free commit, AGENTS.md); `17ac51e` keeps the OS page cache on large loads when RAM has
  headroom; `40ea83a` two-card tensor parallelism for qwen4exp.
- **STQ-Trellis v3 packs** (florian862-art, repo updated 2026-12-20): Basalt's Qwen4 page now lists a **4.000 bpw pack,
  KLD 0.0628 against NVFP4's 0.0721**, 15.15 GiB of routed experts against 16.88, file 32.54 GB on Hugging Face
  (`Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt`); the 3.000 bpw pack was re-quantized (KLD 0.1117, was 0.1330; its file
  hash changed, so the old pin is stale) and is listed as "16 GB (100% VRAM)". Fewer expert bytes leave room for
  `--ple-io ram`. Posted by florian862-art / Basalt docs, not measured here.
- Community RTX 5080 Windows rows (NVFP4, int8 KV, 64K): v0.10.0, 9800X3D, 64 GB RAM: 606.3 decode, 14,680 / 18,624
  prefill at 16K / 64K (posted by davidbellerive); v0.9.0, 9800X3D, 62 GB, 450 W: 677.8 decode (posted by Maxlide).
  Both have twice this PC's RAM, so neither predicts this PC.
- Install by version: `install.py --runtime-pin basalt-v0.10.0` once a `basalt-v0.10.0` entry is added to `pins.json`
  (SHA-256 `4b73a23ae413702caa71bf60c27fcbc089a5cdb1756b135b4dc9d1ab848a19b6`, from the API digest).

### Strata (Niko1221)

0.2.33-0.2.36 (2026-12-16 to 2026-12-20) are about AMD, Mac, Intel Arc and NemoChonk. For NVIDIA Qwen4: engines 0.1.84
(v0.2.34) fix "Leave room for my work" passing an unknown `--vram-reserve`, and fix saved `"parallel": N` configs; the
Control sets `STRATA_SM120_PERF` for Compact on one RTX 5080 / 5090 / PRO 6000: "prompts +1.7%, writing +0.2% to +3.5%
(+0.5% to +6.3% with the draft layer)" measured on an RTX 5080 (posted by Niko1221). 0.2.36 says the Qwen4 engines have
"zero code changes". Compact-v3 is still pinned and not downloaded.

### L0xRE-Runtime

v0.1.8.2 reuses v0.1.8 / v0.1.8.1's model files; R6 single-slot speedups (posted: RTX 3060 code decode 133.9 → 144.8,
RTX 4090 Mid 228.2 → 233.8 tok/s); the CUDA 13.3 prefill fix; `-np 1` is enforced. Cheap to try (same weights already
pinned).

### llama.cpp / ik_llama.cpp / Betelgeuse

llama.cpp has the changes listed in the table since b13304 (the last checked build). Betelgeuse's main bumped to 0.10.1
on 2026-12-14 (MoE cache and SM86 kernel work, a "71.19 tok/s" RTX 3060 report) without a tag. ik_llama.cpp has no
release binaries.

### QEngine

2.4.0 (2026-12-15): more conversations at once, the DFlash2 drafter fetched on first start (0.79 GB, pinned). 2.5.0
(2026-12-19): Qwen4 one card "439 instead of 367 tok/s at 128K" and "666 instead of 613" on short code (posted by bpx03,
RTX 3090, 24 GB, every expert in VRAM). Its 16 GB "small-VRAM mode" puts experts in pinned RAM; its docs say the n-gram
table (20.8 GB) plus experts (up to 16.6 GB) need 64 GB of RAM, else a disk tier. Blocked here by the no-SSD rule as well
as disk.

### FLYX (new, test)

Single Windows exe (driver ≥580), OpenAI / Anthropic APIs, GGUF and NVFP4, MTP / DFlash2 / DSpark / prompt lookup.
`--ple gpu|host|disk|auto`: `host` keeps the whole table pinned in RAM; `auto` falls back to disk reads when it doesn't
fit, so pass `--ple host` explicitly. Its own model picker names, for "16 GB card (a display on it), 32 GB RAM",
UD-IQ3_XXS at 262,144 tokens (or UD-IQ3_S at 54,272 with `--prefer quality`): below the accuracy of Basalt's NVFP4.
Posted figures: 255.3 tok/s NVFP4 + DFlash2 on an RTX 5070 Ti, Windows 11 (posted by enwove).

### SmallTide (new, watch)

Windows and AMD first-class, gives VRAM back mid-decode when other apps take it (the desktop problem this PC has).
Experts: VRAM, then a RAM tier (`SMALLTIDE_RAM_GB=16`, "10 when the monitor is on the motherboard"), then NVMe reads
(`FILE_FLAG_NO_BUFFERING`). The n-gram table is read from NVMe with a 64 MiB hot-row cache by default. Needs ~66 GB of
disk (checkpoint + repacked store); C: had ~51 GB free on 2026-12-14.

### seppia (new, watch)

BUSL-1.1. Hybrid expert LRU in VRAM with experts in pinned RAM; `--ple-io {auto,ram,mmap,direct}`. Its own note: "The GPU
expert LRU cache + PLE table pin ~16 GiB of host RAM (32+ GiB on Linux, 48–64 GiB on Windows due to stricter WDDM pin
limits)". Posted 470.9 tok/s at a 16 GiB budget on an RTX 3090 (posted by sfumato-ai).

### Magnitude (new, watch)

23.6K stars, Windows CLI and desktop app, tunes kernels per chip, picks a drafter. Tiers experts VRAM → RAM → SSD on its
own; config `memoryLimits` / `magnitude memory set` caps RAM and VRAM, but nothing documented forces "no SSD". Posted:
RTX 5060 Ti 16 GB 125 tok/s write, 3,976 tok/s read (posted by Tom Greenwald, Wccftech 2026-12-08).

### Others found

- YASAKANI: its own LNORD quants; Qwen4 for 16 GB cards is a 3.20 bpw file kept whole in VRAM. Developer-tested on an
  RTX 5090 only.
- Stralith: a personal Basalt v0.7.3 fork for Windows, RTX 5070 Ti 16 GB, Ryzen 7 9700X, 32 GiB, with its own
  `Qwen4-35B-A3B-NVIDIA-NVFP4-IQ4_NL.basalt` pack. Same machine class as this one; nothing posted that beats upstream.
- Also seen, Basalt patches or recipes: fawnster/buckwell-v1 (Windows and Linux launchers), Nesbesss/rhyolite (Linux,
  posted 584.9 tok/s peak on an RTX 5060 Ti 16 GB), ildargiv/basalt-3060-12gb (sm_86), Zerius486/basalt_gx10 (GB10).
- PC Watch (2026-12-14, Windows 11, RTX 5060 Ti 16 GB over USB4 x4, 128 GB RAM) compared InferSSD, RustingStrata v1.7.0,
  Strata 0.2.29, TensorSharp and Basalt v0.7.1; old versions and an x4 link, so only the engine list is used here.

## What I could not find

- Whether Strata's or L0xRE's Qwen4 profiles keep the n-gram table in RAM, and a flag for it.
- A Windows asset or GPU minimum for LiteRT-LM's Qwen4 path; asset sizes for its v0.21.0.
- A documented switch in Magnitude that forbids SSD reads.
- Whether `SMALLTIDE_PLE_RAM_MB` can hold the whole 10.7 GiB table.
- FLYX's minimum GPU architecture.
- Any post on X or r/LocalLLaMA itself: the searches returned blogs and news sites only.
- Any engine posting a higher write speed than Basalt for a 16 GB card with 32 GB RAM.

## Sources

Releases and repositories (GitHub API, 2026-12-21):

- https://github.com/jesdga95/basalt/releases/tag/v0.10.0
- https://github.com/jesdga95/basalt/releases/tag/v0.9.0
- https://github.com/jesdga95/basalt/blob/v0.10.0/docs/platforms.md
- https://github.com/jesdga95/basalt/blob/v0.10.0/docs/configuration/index.md
- https://github.com/jesdga95/basalt/commit/42b42fd (STQ v3 docs)
- https://github.com/jesdga95/basalt/commit/552f2c0
- https://github.com/jesdga95/basalt/tree/main/docs/community/runs/qwen4-35b-a3b (eabb34d9df3f, 6ef3763a269c, cf714e25317b)
- https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt
- https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt
- https://github.com/Niko1221/Strata/releases (v0.2.33-v0.2.36)
- https://github.com/Betelgeuse-AI/Betelgeuse/releases/tag/v0.10.0 and commits since 2026-12-10
- https://github.com/RustingStudio/RustingStrata/releases (v1.8.6, v1.8.7)
- https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.1.8.2
- https://github.com/ggml-org/llama.cpp/releases (b13304-b13569)
- https://github.com/ikawrakow/ik_llama.cpp/commits/main
- https://github.com/chenwainuo/qwen4_fast/releases/tag/v0.4.1
- https://github.com/bpx03/QEngine/releases (v2.4.0, v2.5.0) and https://github.com/bpx03/QEngine/blob/main/docs/models/qwen4-35b-a3b.md
- https://github.com/turboderp-org/exllamav3/releases/tag/v1.7.5
- https://github.com/aktor-lab/Qwen4-TensorFold-FITQ, https://github.com/aktor-lab/Qwen4-Basalt-NVFP4, https://github.com/aktor-lab/basalt
- https://github.com/sergqwer/strata-nvfp4/releases
- https://github.com/satellitedown/qwengine/releases (v2.1, v2.2)
- https://github.com/vllm-project/vllm/releases, https://github.com/sgl-project/sglang/releases, https://github.com/NVIDIA/TensorRT-LLM/releases, https://github.com/kvcache-ai/ktransformers/releases, https://github.com/ollama/ollama/releases

New engines:

- https://github.com/enwove/flyx (and docs/models.md)
- https://github.com/raspy135/SmallTide
- https://github.com/sfumato-ai/seppia
- https://github.com/magnitudedev/magnitude, https://docs.magnitude.dev/hardware.md, https://docs.magnitude.dev/reference/configuration-file.md
- https://github.com/yasakani-dev/yasakani
- https://github.com/V3sr/chonk.cpp
- https://github.com/Ryuchen/Stralith
- https://github.com/0xE2E/qwen4-engine
- https://github.com/dialectmaterial/extensa
- https://github.com/fashffffffff/flact
- https://github.com/wici-ai/inferssd
- https://github.com/zhongkaifu/TensorSharp
- https://github.com/google-ai-edge/LiteRT-LM, https://huggingface.co/litert-community/Qwen4-35B-A3B
- https://github.com/Lesilva/quasar, https://github.com/PcificLtd/perence, https://github.com/TheApathy/flux-engine, https://github.com/catonooka/nefon, https://github.com/sunjeewa/amperegen, https://github.com/lotar/dunno-engine
- https://github.com/fawnster/buckwell-v1, https://github.com/Nesbesss/rhyolite, https://github.com/ildargiv/basalt-3060-12gb, https://github.com/Zerius486/basalt_gx10

Articles:

- https://pc.watch.impress.co.jp/docs/column/nishikawa/2164305.html (five-engine Windows comparison, 2026-12-14)
- https://wccftech.com/alibabas-free-qwen4-ai-now-runs-at-a-blistering-710-tokens-per-second-on-an-rtx-5090-while-even-the-rtx-3060-manages-77/ (Magnitude 0.3.20, 2026-12-08)
- https://ai-tldr.dev/releases/magnitudedev-magnitude-0-3-16-qwen4/ (Magnitude 0.3.16 adds Qwen4)
