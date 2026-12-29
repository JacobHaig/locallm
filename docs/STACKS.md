# The stacks, distilled

Verified against each project's own repository, release metadata and model card on **2026-12-12**, and measured on
this PC on **2026-12-13**. Where this differs from the report this repo started from, the difference is called out.
Every project considered, including the ones not scripted here, is listed in [LANDSCAPE.md](LANDSCAPE.md); the
day-by-day record of what was tried is in [journal/](journal/).

Model: **Qwen4-35B-A3B**: 40 layers, 256 experts (8 routed + 1 shared active), 35B total / ~3B active, plus a
20B n-gram embedding table ("PLE"/"engram") and a 2B MTP head. 1M native context. Apache-2.0.

Every fast stack exploits the same three facts:

1. **Only ~3B parameters are active per token**, so most of the 35B can sit in system RAM or on NVMe; only the
   hot experts need to be in VRAM ("cold-expert offload" / expert cache).
2. **The n-gram table is read sparsely**, a few rows per token, so it streams from NVMe or the OS page cache
   instead of taking VRAM.
3. **Speculative decoding** (DFlash2 block drafter, MTP head) verifies several drafted tokens per forward pass.
   This is where 300→700+ tok/s comes from, and why structured or repetitive output is much faster than prose.

---

## Basalt (default here)

- Engine: [jesdga95/basalt](https://github.com/jesdga95/basalt), MIT. C++/CUDA, Blackwell (sm_120/121) only.
  v0.7.3 ships `basalt-v0.7.3-windows-x64.zip` (built with CUDA 13.0.2; needs cuBLAS 13 on `PATH`, a driver of R580
  or newer, and Python 3.12+ in `<archive>\.venv` for the server).
- Recipes: [aktor-lab/Qwen4-Basalt-NVFP4](https://github.com/aktor-lab/Qwen4-Basalt-NVFP4) pins a **fork**
  (`aktor-lab/basalt@2d37ba02`, branch `qwen4-nvfp4-opt-candidates`) for 16 GB, source build only. Not used here:
  upstream v0.7.3 is prebuilt and has the Windows 5080 community runs.
- Packs:
  - **Stock NVFP4 (default since 2026-12-13)**: `Qwen4-35B-A3B-NVFP4.basalt` from `jesdga/Qwen4-35B-A3B-Basalt`, 34.4 GB
    pinned file. On this PC every mode placed 12.2–12.9 GiB on the GPU and 7.0–7.4 GiB of experts in RAM (~36%), and
    it is still the fastest pack measured: 212 / 447 / 531 / 819 tok/s prose / code / JSON / edit, 13–15K tok/s
    prompt reading (`--mode long`). With less than ~9 GiB of RAM free at load, Basalt leaves the rest of the experts on
    the SSD instead (measured 2026-12-13 evening: 7.3 GiB on SSD, agent task 124 tok/s write, 2.8K tok/s read).
  - Community STQ-Trellis packs, [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt),
    Apache-2.0, need Basalt ≥ v0.7.3:

    | Pack | Size | BF16 top-1 | KLD | 16 GB decode conv/struct/prose (5070 Ti, Linux) |
    |---|---|---|---|---|
    | 3.000 bpw (default) | 28.5 GB | 91.22% | 0.133 | 334 / 741 / 263 |
    | 2.750 bpw | 27.5 GB | 90.00% | 0.171 | 328 / 773 / 268 |
    | 2.500 bpw | 26.5 GB | 88.78% | 0.212 | 389 / 789 / 272 |
    | stock NVFP4 (ref) | 34.4 GB file | 93.71% | 0.072 | 335 / 726 / 263 |

    Measured here, the STQ 3.0 pack trailed NVFP4 on every workload (fast: 200 / 249 / 405 / 559 tok/s), with 2.4–3.1 GB
    of VRAM held by other apps against ~1 GB for the NVFP4 runs. It was deleted on 2026-12-13 to make disk room.

- **Windows RTX 5080 + 31 GB RAM community runs** (upstream `docs/community/runs/qwen4-35b-a3b/`, stock NVFP4):
  prefill 9.4–12.7K (16K ctx) / 11.5–17.8K (64K ctx) tok/s; decode 207–293 conv / 555–720 struct / 200–236 prose.
  Linux 5080 runs reach 395 / 885 / 309. *The report's "320–650+ tok/s" is consistent with these; its "prefill
  9k–24k" is the Linux upper end.*
- Server-side vs client-side: the aktor recipe's 5060 Ti numbers drop from ~150 tok/s server-side to ~40 tok/s
  measured over HTTP once the chat template, thinking wrap-up and an 8K prompt are included. `scripts/bench.py`
  measures client-side on purpose, with thinking off by default.
- Windows caveats (upstream `docs/platforms.md`): quality isn't measured on Windows; greedy output can differ from
  Linux (MSVC-built CPU expert kernels); a display-attached GPU can hit TDR; pinned RAM counts against commit charge.
  Open issue aktor-lab/Qwen4-Basalt-NVFP4#4 (5080 Laptop, Windows, v0.7.2): a request stalls ~195 s after
  `a read lends cache slots`; workaround `--short-read 1024`.
- `basalt doctor` exists from v0.8.0 on (not in v0.7.3); `install.py` smoke-tests both with `--version` and `--gpu-plan`.

## llama.cpp + Unsloth GGUF (fallback here)

- [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) v1.1.1 added Qwen4. Binaries hang off nightly tag
  `b12977`. Use the **CUDA 13.5** zip: the 12.4 zip has no native sm_120 code. Verified here: it runs on driver
  610.60 (CUDA 13.3 UMD) and sees the 5080.
- [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF): every quant is two shards; shard
  2 is the n-gram table (11.5 GB at IQ4_NL). Unsloth suggests `-ot per_layer_token_embd=CPU`, but **on b12977 any `-ot`
  disables `--fit`** and the weights overflow into WDDM shared memory (measured 7 tok/s). Leave placement to `--fit`. UD-Q4_K_XL
  (24.7 + 11.5 GB) exceeds 32 GB RAM; UD-IQ4_XS (20.5 + 11.5) is the largest sensible fit, and UD-Q3_K_XL is a step down.
- MTP is grafted into every quant: `--spec-type draft-mtp --spec-draft-n-max 2..3` (Unsloth: 1.5× on B200). Optional
  separate `MTP/mtp-...-Q8_0.gguf` (2.0 GB) gives 1.63×. A DFlash2 GGUF also exists (`MTP/dflash-...gguf`, `draft-dflash2`).
- `--fit on` (default) sizes GPU layers and CPU experts to free VRAM. New: `--moe-cache-mib` (GPU cache for
  CPU-held experts). `--draft-max/--draft-min` were removed; use `--spec-draft-n-max`.
- **No small Qwen4 draft model exists.** The speedup comes from MTP/DFlash heads.

## qwen4_fast (tested, not the default)

- [chenwainuo/qwen4_fast](https://github.com/chenwainuo/qwen4_fast) v0.4.1 (Apache-2.0): its own CUDA engine with
  DFlash2 plus suffix-automaton ("SamLookup") drafting. Windows zip ships CUDA 12 DLLs; `tools/serve.py` (from the
  same tag) is the OpenAI server. `install.py --stack qwen4fast` installs both, pinned.
- 16 GB track: `iq3_xxs/` from [chenwainuo/Qwen4-35B-A3B-qwen4_fast](https://huggingface.co/chenwainuo/Qwen4-35B-A3B-qwen4_fast),
  a repack of ISTA-DASLab's GSQ-RCO IQ3_XXS (15.0 GB experts + dense). Its n-gram table is byte-identical to the
  Unsloth GGUF's shard 2 (SHA-256 `419b9385…`), so the installer hard-links it instead of downloading 11.5 GB again.
- **The README's "RTX 5080: 653 tok/s"** is the average over HumanEval-164 (512 tokens max, greedy, avg 7.16 tokens
  accepted per step) on a headless Linux box with 15.47 GiB free and 100% of experts in VRAM. In the same receipts
  (`benchmarks/multi_gpu/rtx5080/`) the three general-prompt runs crashed (`illegal memory access`), and its
  "vs llama.cpp" factor compares speculative decoding against llama.cpp's plain `tg256`.
- **On this PC** (display on the 5080): 88.5–92.9% of experts fit, and the engine warns
  `Only 0.00 GiB VRAM free ... WDDM may silently page VRAM`. Measured 61–66 prose / 129–134 code / 135–143 JSON /
  189–200 edit tok/s, GPU 94–99% busy at only ~100 W: it waits on the experts fetched from RAM over PCIe.
  `--vram-reserve-mb 1280` (set by `serve.py`) gains 2–8%.
- The Windows build reports `Sampling: greedy (legacy/Metal)`: temperature/top-p are ignored.
- It maps the 10.7 GiB n-gram table into RAM, where Basalt streams it from the SSD. After load, free RAM fell from
  19.9 to 5.2 GB and free commit to 474 MB, which is what made Windows grow the page file to 40 GB during testing.
- Full matrix (`docs/benchmarks/2026-12-13-matrix/`): 72 prose / 147 code / 160 JSON / 230 edit / 149 game tok/s,
  prefill a flat ~2,100 tok/s from 4K to 61K. Every game parsed.

## GSQ-RCO GGUF + llama.cpp at 1M context

- [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF): IQ3_XXS is
  14.47 GiB for the experts and dense layers; n-gram tables are separate (BF16 38 GiB, Q8_0 20 GiB; the Unsloth IQ4_NL
  shard 2 also loads with `--ple`).
- The circulating RTX 3060 recipe (`--n-cpu-moe 40 -c 1048576 --cache-type-k/v q4_0 --lazy-mode on`) keeps every
  expert in RAM so the whole card holds the 1M KV cache. All its flags exist in b12977. Its own numbers are
  33–47 tok/s decode and 130–1,075 tok/s prefill: a context-length recipe, not a speed one. Basalt's `--mode long`
  on this PC read 259K tokens at 10,308 tok/s; `--mode max` is the 1M test.

## TensorFold FITQ (rejected: Linux only)

- Recipes [aktor-lab/Qwen4-TensorFold-FITQ](https://github.com/aktor-lab/Qwen4-TensorFold-FITQ) (Apache-2.0) over
  engine `aktor-lab/TensorFold@3accfe34` (Zig + CUDA).
- **Linux only**: `install.sh` refuses other OSes and needs CUDA **13** `nvcc` plus Zig 0.17. Native Windows is a
  source build that upstream has never run on a GPU. WSL2 is untested upstream.
- Presets: `rtx-16gb` (3.00 bpw, 128K, 160 expert lines), `rtx-16gb-quality` (4.00 bpw), `-64k`, `-256k`,
  `-no-offload` (16K, no drafter). Port 8000.
- Offload pins ~12.3 GiB (3.00) / ~14.5 GiB (4.00) of host RAM and refuses below 24 GiB total, so it **can't run in
  this machine's 8 GB WSL**. The PLE table (20.8 GB) is read through the page cache.
- Disk: engine ~10 GiB + 35.8 GB (3.00) or 40.0 GB (4.00) pack + 0.46 GB drafter.
- Published 16 GB numbers (5060 Ti, code/prose): `rtx-16gb` 170/135 cold, 199/143 warm; quality 116/84 cold. The 5080
  has 84 SMs and gets the "legacy" speed policy (the fast one needs >112 SMs).
- The report's "~2,316 tok/s on a 5090" was not checked here. Per the report itself it was a highly repetitive
  code edit where the drafter accepts nearly everything: a ceiling, not a sustained rate.
- Not used here: it would need WSL, which this repo does without (the user, 2026-12-29). The wrapper script went that day; it is in the git history (`581ab02`).

## LookAtMyQuant

- [ShinMegamiBoson/lookatmyquant](https://github.com/ShinMegamiBoson/lookatmyquant): `pip install "lookatmyquant[cuda] @ git+..."`
  (torch 2.14, Triton). `lamq serve MODEL --device cuda ...`.
- "14.7 GB sweet spot" = `shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-14.7GB` (21.7 GB on disk), 88.59% on its own
  263-item suite. *Report correction:* that is its own suite, not the BF16-reference suite the Basalt numbers use,
  so the "matches or beats BF16" claim isn't comparable.
- No native Windows; needs WSL. 14.7 GB of memory doesn't fit beside the desktop on a 16 GB card; the
  `-11.4GB` or streaming `-5.3-13.5GB` splits would. Not scripted here.

## Betelgeuse

- [Betelgeuse-AI/Betelgeuse](https://github.com/Betelgeuse-AI/Betelgeuse): llama.cpp fork for frontier MoE on an RTX 3060
  12 GB / 16 GB RAM. Qwen4 support since v0.10.0. 69 tok/s plain, 195 tok/s peak with DFlash2, on a 3060.
- Windows builds are CI-smoke-validated on SM86 only; **SM120 is compile-only, not runtime-validated**. Its
  advantages (NVFP4 host-backed KV to 512K) matter on 12 GB, much less on 16 GB. Built here for sm_120 with
  `scripts/build_betelgeuse.py`, started with `make betelgeuse` ([GUIDE](GUIDE.md#betelgeuse)); the fastest GGUF engine here.

## gpu-unlock

- [Zagitta/gpu-unlock](https://github.com/Zagitta/gpu-unlock): lifts the GeForce FP16/BF16 tensor-throughput cap on
  20/30/40-series. **RTX 50 / Blackwell is not supported.** Irrelevant here.

## Licences

Engines MIT (Basalt, llama.cpp) / Apache-2.0 (TensorFold). Qwen4 weights Apache-2.0. STQ packs Apache-2.0. The
`RadixArk/Qwen4-35B-A3B-Dflash2` drafter (bundled in Basalt packs) has **no licence tag** on its own model card;
the STQ and TensorFold repos label it Apache-2.0. Fine for personal use; check it before redistributing.
