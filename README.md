# locallm

Run **Qwen4-35B-A3B** (35B-parameter MoE, ~3B active per token) as fast as an **RTX 5080 16 GB** allows, behind an
OpenAI-compatible API at `http://127.0.0.1:8090/v1`, on native Windows 11.

This repo writes no inference engine of its own. It distills the community stacks that already produce the headline
numbers into pinned, hash-checked install and serve scripts, plus a benchmark suite, so the whole setup is three
commands.

## Speed on this PC (best measured, as of 2026-12-14)

**Write** = tokens the model generates per second, as the client sees them. **Read** = prompt tokens processed per
second before the first output token. **Total** = output tokens over the whole request, reading included. Reasoning
off is greedy; reasoning on samples (the model card's settings) and its speed includes the thinking tokens.
Conditions: the desktop as used (Discord, Brave, Orca open), 15.8–17.2 GiB of RAM available at start, ~1.2–1.3 GB
of VRAM held by other apps. Every figure links to its dated section in [docs/BENCHMARKS.md](docs/BENCHMARKS.md); the
whole history is in [docs/BIBLE.md](docs/BIBLE.md).

### The default, and the faster build waiting for a release

Framework **Basalt** (CUDA, Windows-native) · weights **stock NVFP4 pack** (Qwen4-35B-A3B, 34.4 GB) · drafter
**DFlash2** · mode **`long`** (256K context, NVFP4 KV cache). Median of 3 starts (release) / 4 starts (main), each
task run 3 times ([BENCHMARKS 2026-12-14 10:25](docs/BENCHMARKS.md#2026-12-14-1025-basalt-main-against-v073-110-faster-writing-same-answers-945cafc-alone-shows-nothing)).

| Task | Write, reasoning off: v0.7.3 (default) | main 8a71034 | Write, reasoning on: v0.7.3 | main 8a71034 |
|---|---:|---:|---:|---:|
| Prose | 210 | 214 | 205 | 220 |
| Code | 419 | 423 | 313 | 308 |
| JSON | 491 | **538** | 389 | 401 |
| Code edit | 732 | **758** | – | – |
| 3D Snake game (one shot) | 428 | **452** | – | – |
| Agent (23K-token prompt) | 512 | 535 | 350 | 372 |
| MATH-500 (first 50 problems) | 477 | 500 | 515 | 526 |
| **Read**, 23K-token agent prompt | 15,726 | 16,044 | 16,312 | 16,689 |
| **Read**, 135K-token prompt | 16,725 | 16,816 | | |

- Main is Basalt's unreleased branch, built here (`scripts/build_basalt.ps1`): 1–10% faster on most tasks (code
  with reasoning on: −1%), same answers. v0.7.3
  stays the default until Basalt tags a release; `.\scripts\serve.ps1 -Runtime basalt-8a71034` runs main.
- With reasoning on, edit and game thought for very different lengths per start, so they aren't compared.
- Best reads: **19,259 tok/s** at 135K tokens with 19.5 GiB of RAM free (16K prompt chunks); a **1.02M-token**
  prompt read at 5,643 tok/s in `max` mode.

### Every mode (Basalt v0.7.3 · NVFP4, one start each, 2026-12-14 01:39–02:08)

| Mode (context) | Reasoning | Prose | Code | JSON | Edit | 3D game | Agent write | Agent read | Agent total |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `long` (256K), default | off | 211 | 409 | **549** | 730 | 434 | **528** | 15,579 | **429** |
| `long` | on | 206 | 293 | 428 | 391 | 336 | 369 | 16,260 | 351 |
| `fast` (64K) | off | 205 | 413 | 530 | **762** | 442 | 525 | 15,643 | 425 |
| `fast` | on | 209 | 274 | 430 | 382 | 326 | 368 | 16,337 | 345 |
| `mtp` (64K) | off | **249** | 395 | 518 | 695 | **452** | 493 | 16,353 | 411 |
| `mtp` | on | 232 | 313 | 426 | 454 | 348 | 351 | **17,267** | 340 |
| `max` (1M) | off | 210 | **418** | 524 | 733 | 423 | 490 | 14,739 | 407 |
| `max` | on | 211 | 290 | 429 | 457 | 303 | 358 | 13,846 | 341 |

`long` and `fast` write alike; `mtp` writes prose fastest but maths with reasoning on 12–13% slower (its drafts are
accepted less on thinking text); `max` is for prompts past 256K ([02:08](docs/BENCHMARKS.md#2026-12-14-0208-every-mode-on-todays-defaults-and-a-million-token-prompt)).

### Quality (right answers, Basalt v0.7.3 · NVFP4 · `long`)

| Test | Reasoning off | Reasoning on |
|---|---:|---:|
| GSM8K (grade-school maths) | 1,268 / 1,319 (96.1%) | 248 and 242 of the first 250 (two runs) |
| HumanEval (Python functions, unit tests) | 152 / 164 (92.7%) | 159 and 157 / 164 |
| MATH-500 (competition maths) | 467 / 500 (93.4%) | **495 / 500 (99.0%)** |
| AIME 2025 (30 hard problems) | 12 / 30 | **29 / 30** |

Every mode scores the same within noise, and Basalt main matched v0.7.3 on the 50-problem MATH-500 check. The NVFP4 pack keeps 93.7% of
the full-precision model's top-1 choices (KLD 0.072 on Basalt's suite). These sets are public and likely in the
training data: they compare setups, not models.

### Every framework and model tried (best measured, reasoning off)

| Framework · weights | Measured | Prose | Code | JSON | Edit | Read | Status |
|---|---|---:|---:|---:|---:|---:|---|
| **Basalt main 8a71034 · NVFP4** · `long` | 2026-12-14 | 214 | 423 | 538 | 758 | 16,816 (135K) | built here; waits for a release |
| **Basalt v0.7.3 · NVFP4** · `long` | 2026-12-13, less VRAM in use (0.9 GB) | 212 | **447** | 531 | **819** | 14,878 (135K) | **default** |
| Basalt v0.7.3 · NVFP4 · `long` | 2026-12-14, apps open | 210 | 419 | 491 | 732 | 16,725 (135K) | default, today's desktop |
| Basalt v0.7.3 · STQ-Trellis 3.0 bpw · `fast` | 2026-12-12 | 194 | 295 | 471 | 656 | ~7,000 (27K) | tested; slower; deleted |
| qwen4_fast v0.4.1 · IQ3_XXS (GSQ-RCO) | 2026-12-13 | 72 | 147 | 160 | 230 | ~2,100 | tested; slower; deleted |
| llama.cpp b12977 · Unsloth UD-IQ4_XS | 2026-12-12 | 65 | 111 | 125 | 133 | ~870 | tested; model file deleted (re-download to use) |
| *Reference: a community Basalt run, Linux RTX 5080, 47 GB RAM* | – | 387 | – | 907 | – | 20,664 (16K) | not this PC |

Everything else considered (engines, packs, drafters, GPU "unlocks", public claims) is in
[docs/LANDSCAPE.md](docs/LANDSCAPE.md); what comes next is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Quick start

```powershell
.\scripts\doctor.ps1                 # read-only check of GPU, RAM, disk, Windows settings, apps holding VRAM
.\scripts\install.ps1                # Basalt v0.7.3 + stock NVFP4 pack (34.4 GB download)
.\scripts\serve.ps1                  # http://127.0.0.1:8090/v1, model "qwen4", 256K context
python .\scripts\bench.py            # in a second terminal
```

If PowerShell refuses to run scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or prefix each
command with `powershell -ExecutionPolicy Bypass -File`.

Use it from anything that speaks OpenAI or Anthropic:

```powershell
curl.exe http://127.0.0.1:8090/v1/chat/completions -H "Content-Type: application/json" `
  -d '{\"model\":\"qwen4\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}]}'
```

Basalt also serves `/v1/messages` (Anthropic), `/v1/responses`, `/health` and `/metrics`. To skip reasoning, send
`"reasoning_effort": "off"` and `"chat_template_kwargs": {"enable_thinking": false}` (what `bench.py` does).

## What runs, and why this stack

| | Default: **Basalt + NVFP4** | Alt: **Basalt + STQ 3.0 bpw** | Fallback: **llama.cpp + UD-IQ4_XS** |
|---|---|---|---|
| Engine | [jesdga95/basalt](https://github.com/jesdga95/basalt) v0.7.3, prebuilt Windows x64, Blackwell-only | same | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) b12977, CUDA 13.5, native sm_120 |
| Weights | [jesdga/Qwen4-35B-A3B-Basalt](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) NVFP4, 34.4 GB | [florian862-art/…-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt), 28.5 GB | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), 32.0 GB |
| Accuracy vs BF16 | **93.7% top-1** | 91.2% top-1, KLD 0.133 | not published on the same suite |
| Speculative decoding | DFlash2 block drafter (or `-Mode mtp`) | same | MTP head |
| Placement here | 12.5 GiB on the GPU, ~7 GiB of experts in RAM | ~98% of experts in VRAM | CPU experts + n-gram table, via `--fit` |
| **Measured** prose / code / JSON / edit | **212 / 447 / 531 / 819 tok/s** | 200 / 249 / 405 / 559 (Dec 12: 194 / 295 / 471 / 656) | 65 / 111 / 125 / 133 |
| **Measured** 3D Snake game, one shot | **462 tok/s, 5 s** | 260 tok/s, 8 s | — |
| **Measured** prompt reading | **13–15K tok/s** at 4K and 135K tokens | 5–12K | ~870 |

Reasoning off, greedy, median of 3 runs. With reasoning on, NVFP4 `long` gives 217 / 347 / 478 / 594, and the game
takes 13 s at 333 tok/s including ~2,900 reasoning tokens. Every configuration's Snake game parsed as valid Python.

The NVFP4 pack keeps nearly half of its experts in RAM on this card (7.4–7.9 of 16.9 GiB, computed on the CPU) and
*still* beats the STQ pack, which keeps
nearly all of them in VRAM, at 2.5 points higher accuracy. Against STQ's best result on either test day it is 1.5×
faster writing code, 1.7× on the game, 1.25× on prose and edits and 1.15× on JSON. (The STQ runs had 2.4–3.1 GB of
VRAM held by other apps against ~1 GB for NVFP4; an equal rerun wasn't possible because STQ was deleted to make disk
room.) NVFP4 is the 5080's native tensor-core format, while STQ's 3-bit codes have to be decoded in the kernel, which
is the likely reason. The earlier pick of STQ was made on published numbers and on disk space.

`long` (256K context, NVFP4 KV) is the default because it measured the same speed as `fast` (64K, int8 KV) and loads
the same split; its KV cache costs +0.006 KLD. Basalt borrows expert slots for KV only above ~64K of actual context.

Why not the others (detail in [docs/STACKS.md](docs/STACKS.md)):

- **qwen4_fast** (chenwainuo, "653 tok/s on an RTX 5080"): installed and measured here at 72–230 tok/s. Its number
  is a HumanEval average with every expert resident on a headless Linux card. Here 7–12% of its experts sit in RAM,
  the GPU shows 99% busy at 108 W while it waits on PCIe, and the Windows build is greedy-only. `.\scripts\install.ps1 -Stack qwen4fast` if you want
  to try it.
- **TensorFold FITQ**: Linux + CUDA 13 + Zig only, slower published 16 GB numbers, needs ≥24 GiB inside WSL. Kept as
  an optional WSL wrapper: [wsl/tensorfold.sh](wsl/tensorfold.sh).
- **LookAtMyQuant 14.7 GB**: Triton/PyTorch, no Windows support, and 14.7 GB doesn't fit beside the desktop.
- **Betelgeuse**: tuned for 12 GB / RTX 3060; its Windows sm_120 build is compile-only.
- **gpu-unlock**: doesn't support RTX 50-series.
- **vLLM / SGLang**: a 35B MoE at usable precision doesn't fit in 16 GB, and neither offloads experts as well.

## Options

```powershell
.\scripts\install.ps1 -Model basalt-stq-3.0     # 28.5 GB pack: less disk, slower, 91.2% top-1
.\scripts\install.ps1 -Stack llamacpp           # fallback stack
.\scripts\install.ps1 -Stack qwen4fast          # chenwainuo/qwen4_fast v0.4.1 + IQ3_XXS track
.\scripts\install.ps1 -SkipModel                # runtime only (~1 GB)

.\scripts\serve.ps1                             # long: 256K ctx, NVFP4 KV (Basalt default)
.\scripts\serve.ps1 -Mode fast                  # 64K ctx, int8 KV
.\scripts\serve.ps1 -Mode mtp                   # MTP drafter: ~0.5 GiB less VRAM, best free-prose speed (273 tok/s)
.\scripts\serve.ps1 -Mode max                   # the full 1M context; needs free RAM, see docs/TUNING.md
.\scripts\serve.ps1 -EngineArgs '--expert-cache 3500 --vram-reserve-mib 1024'
.\scripts\serve.ps1 -DryRun                     # print the command only

python .\scripts\bench.py --runs 5 --json bench-mine.json
python .\scripts\bench.py --thinking            # reasoning on (agent-realistic)
python .\scripts\bench.py --workloads game      # one-shot 3D Snake game; saves the code to bench-out/
python .\scripts\bench.py --prefill 4096,32768,131072
python .\scripts\matrix.py --configs nvfp4:fast,nvfp4:long   # start each config, bench it, stop it
python .\scripts\report.py docs\benchmarks\2026-12-13-matrix\matrix.json --out report.html
```

## Where things go

| What | Where |
|---|---|
| Engines, CUDA 13 DLLs, models, download cache | `%LOCALAPPDATA%\locallm` (override: `$env:LOCALLM_HOME = 'D:\locallm'`) |
| Pinned versions, URLs, SHA-256 | [config/pins.json](config/pins.json) |

Models stay **out of this repo** because it lives in OneDrive: syncing a 34 GB file, or OneDrive evicting it to
the cloud, breaks the memory-mapped reads both engines rely on. Models should sit on a local NVMe drive.

Your system CUDA 12.9 toolkit isn't touched; the engines use the CUDA 13.5 runtime and cuBLAS DLLs installed next
to them (driver 610.60 runs them).

## Getting more out of the card

The published 16 GB numbers assume ~15.5 GiB of free VRAM. On this desktop the 5080 also drives the display, and
2–5 GB is taken before the model loads; `doctor.ps1` lists which apps hold it (desktop compositor ~1.2 GB, Discord
~0.9 GB, Brave ~0.5 GB when measured). In order of impact (details in [docs/TUNING.md](docs/TUNING.md)):

1. **Start the server with ≥16 GiB of RAM available** (Task Manager → Performance → Memory → Available). Basalt
   places the experts once, at start; below that line it reads part of them from the SSD while generating. Measured
   with the usual apps open: 16.1 GiB available → 381 tok/s code, 433 tok/s agent writing; 13.3 GiB → 161 and 184.
   `-EngineArgs '--vision off'` lowers the line by ~1 GiB if you don't need image input. Free RAM *after* the start
   matters less, until it drops under 2 GB: then Basalt stops long requests (that ended the 512K-token test).
2. **Prompt chunks of 16K tokens (8K below 19.0 GiB available), with Basalt's RAM copy kept pinned** (`serve.ps1`
   does this by default). Long prompts read ~2× faster (32K and 128K prompts at 18–19K tok/s, against 5–12K and 9–10K
   with the auto chunk), because each chunk borrows fewer GPU cache slots than the RAM copy covers. When more than 19.6 GiB is
   available, `serve.ps1` also raises `--ram-reserve-mib` so the copy stays under the GPU's pin budget; a pageable
   copy writes ~8% slower. Details: [TUNING §1d](docs/TUNING.md#1d-prompt-chunk-size-and-basalts-pinned-ram-copy).
3. **Drive the monitor from the CPU's iGPU** (Core Ultra 9 285K has one; it's disabled right now). This frees the
   whole card: a community RTX 5080 run on Linux with 47 GB RAM got 387 prose / 907 JSON tok/s from this pack.
4. Close GPU-heavy apps, or turn off their hardware acceleration, before starting the server.
5. Raise `TdrDelay`, and keep a page file of at least 32 GB.

Expect real coding/agent traffic at roughly 60–80% of the bench's structured-output peak: drafters accept fewer
tokens on novel prose than on JSON or repetitive edits.

## Layout

```
scripts/doctor.ps1        read-only machine check
scripts/install.ps1       pinned, hash-verified install of a stack + model
scripts/build_basalt.ps1  build Basalt's main branch from source (no system CUDA install)
scripts/serve.ps1         start the OpenAI-compatible server
scripts/bench.py          stdlib benchmark: output tok/s, TTFT, prompt reading, GPU load, one-shot game
scripts/evals.py          accuracy: GSM8K, HumanEval, MATH-500, AIME 2025
scripts/matrix.py         run bench.py / evals across stacks x modes x reasoning, one server at a time
scripts/sweep.py          one engine flag at a time, from config/sweeps/*.json
scripts/report.py         render a matrix as a self-contained HTML report
scripts/ballast.py        hold RAM to simulate a busier desktop (vram_ballast.py: VRAM)
scripts/save_reports.py   refresh the copies of reports 1-11 (posted on PR #1) in docs/reports/
scripts/common.ps1        shared helpers
config/pins.json          every download, pinned
config/sweeps/            engine-flag sweeps
wsl/tensorfold.sh         optional TensorFold FITQ stack under WSL2
docs/ROADMAP.md           the whole plan: done, now, next, waiting on decisions, watching
docs/STACKS.md            the research, the posted claims, and what they measured here
docs/LANDSCAPE.md         every engine, quant, drafter, knob and claim considered, with status
docs/TUNING.md            Windows / VRAM / RAM tuning
docs/BENCHMARKS.md        measured results on this machine, dated
docs/journal/             one file per day: what was asked, tried, learned, decided
docs/benchmarks/          raw JSON, server logs, generated games, HTML reports
docs/reports/             the reports (1-11 were posted on PR #1, merged; later ones are written here)
docs/upstream/            bug-report drafts for upstream projects (not posted)
docs/archive/             working logs, data and helper scripts from the sessions
```
