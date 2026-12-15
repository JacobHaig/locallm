# locallm

Run **Qwen4-35B-A3B** (35B-parameter MoE, ~3B active per token) as fast as an **RTX 5080 16 GB** allows, behind an
OpenAI-compatible API at `http://127.0.0.1:8090/v1`, on native Windows 11.

This repo writes no inference engine of its own. It distills the community stacks that already produce the headline
numbers into pinned, hash-checked install and serve scripts, plus a benchmark suite, so the whole setup is three
commands.

**On this PC:** 819 tok/s on code edits, ~450 tok/s writing code, a complete 3D Snake game in 5 seconds, prompts read
at 13–17K tok/s, 256K context. Full matrix: [docs/BENCHMARKS.md](docs/BENCHMARKS.md), and the
[HTML report](docs/benchmarks/2026-12-13-matrix/report.html) (download and open it in a browser).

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
scripts/save_reports.py   copy the reports posted on PR #1 into docs/reports/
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
docs/reports/             the reports posted on PR #1
docs/upstream/            bug-report drafts for upstream projects (not posted)
docs/archive/             working logs, data and helper scripts from the sessions
```
