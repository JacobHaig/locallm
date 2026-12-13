# locallm

Run **Qwen4-35B-A3B** (35B-parameter MoE, ~3B active per token) as fast as an **RTX 5080 16 GB** allows, behind an
OpenAI-compatible API at `http://127.0.0.1:8090/v1`, on native Windows 11.

This repo writes no inference engine of its own. It distills the community stacks that already produce the headline
numbers into pinned, hash-checked install and serve scripts, plus a benchmark, so the whole setup is three commands.

## Quick start

```powershell
.\scripts\doctor.ps1                 # read-only check of GPU, RAM, disk, Windows settings
.\scripts\install.ps1                # Basalt v0.7.3 + STQ 3.0 bpw pack (28.5 GB download)
.\scripts\serve.ps1                  # http://127.0.0.1:8090/v1, model "qwen4"
python .\scripts\bench.py            # in a second terminal
```

If PowerShell refuses to run scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or prefix each
command with `powershell -ExecutionPolicy Bypass -File`.

Use it from anything that speaks OpenAI or Anthropic:

```powershell
curl.exe http://127.0.0.1:8090/v1/chat/completions -H "Content-Type: application/json" `
  -d '{\"model\":\"qwen4\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}]}'
```

Basalt also serves `/v1/messages` (Anthropic), `/v1/responses`, `/health` and `/metrics`.

## What runs, and why this stack

| | Default: **Basalt + STQ 3.0 bpw** | Fallback: **llama.cpp + Unsloth UD-IQ4_XS** |
|---|---|---|
| Engine | [jesdga95/basalt](https://github.com/jesdga95/basalt) v0.7.3, prebuilt Windows x64, Blackwell-only | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) b12977, CUDA 13.5 build with native sm_120 |
| Weights | [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt), 28.5 GB | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), 32.0 GB |
| Accuracy vs BF16 | 91.2% top-1, KLD 0.133 (stock NVFP4: 93.7%) | not published on the same suite |
| Speculative decoding | DFlash2 block drafter (built into the pack) | MTP head (built into every Unsloth quant) |
| Published 16 GB decode | 334 conv / 741 struct / 263 prose tok/s (5070 Ti, Linux) | none for 16 GB; MTP gives ~1.5× over plain decode (Unsloth) |
| Your exact setup | upstream has Windows RTX 5080 + 31 GB RAM community runs: 270 / 720 / 236 tok/s, prefill 12.7K tok/s | — |
| **Measured on this PC** (prose / code / JSON / edit) | **194 / 295 / 471 / 656 tok/s**, prefill ~7,000 tok/s | 65 / 111 / 125 / 133 tok/s, prefill ~870 tok/s |
| RAM used | ~12–14 GB (`--ple-io direct`) | CPU experts + n-gram table, placed by `--fit` |

Basalt leads on every published number for this card, and it is the only stack in the original report with a prebuilt Windows
binary *and* measured runs on a Windows RTX 5080. The **STQ pack** beats the stock 46 GB NVFP4 pack on 16 GB: it
keeps ~98% of experts in VRAM instead of spilling 35% to RAM, so decode is as fast or faster for 2.5 points of top-1.
It also fits on disk, which the NVFP4 pack does not on this machine today.

Why not the others (detail in [docs/STACKS.md](docs/STACKS.md)):

- **TensorFold FITQ** (the report's first pick): Linux + CUDA 13 + Zig only. Published 16 GB numbers (135–220 tok/s
  on a 5060 Ti) trail Basalt. Needs ≥24 GiB inside WSL, which is capped at 8 GB here. Kept as an optional WSL
  wrapper: [wsl/tensorfold.sh](wsl/tensorfold.sh).
- **LookAtMyQuant 14.7 GB**: Triton/PyTorch, no Windows support, and 14.7 GB doesn't fit beside the desktop.
- **Betelgeuse**: tuned for 12 GB / RTX 3060; its Windows sm_120 build is compile-only, not runtime-validated.
  Mainline llama.cpp now has its main features (`--moe-cache-mib`, `--ple`, `draft-dflash2`).
- **gpu-unlock**: doesn't support RTX 50-series.
- **vLLM / SGLang**: a 35B MoE at usable precision doesn't fit in 16 GB, and neither offloads experts as well as
  these engines.

## Options

```powershell
.\scripts\install.ps1 -Model basalt-stq-2.75    # 100% experts in VRAM with ~1.5 GB less free VRAM; 90.0% top-1
.\scripts\install.ps1 -Stack llamacpp           # fallback stack
.\scripts\install.ps1 -SkipModel                # runtime only (~1 GB)

.\scripts\serve.ps1 -Mode fast                  # 64K ctx, int8 KV (default)
.\scripts\serve.ps1 -Mode long                  # 256K ctx, NVFP4 KV
.\scripts\serve.ps1 -Mode mtp                   # MTP drafter: ~0.5 GiB less VRAM than DFlash2
.\scripts\serve.ps1 -Model basalt-stq-2.75
.\scripts\serve.ps1 -EngineArgs '--expert-cache 3500 --vram-reserve-mib 1024'
.\scripts\serve.ps1 -DryRun                     # print the command only

python .\scripts\bench.py --runs 5 --json bench-stq30.json
python .\scripts\bench.py --thinking            # reasoning on (agent-realistic)
```

## Where things go

| What | Where |
|---|---|
| Engines, CUDA 13 DLLs, models, download cache | `%LOCALAPPDATA%\locallm` (override: `$env:LOCALLM_HOME = 'D:\locallm'`) |
| Pinned versions, URLs, SHA-256 | [config/pins.json](config/pins.json) |

Models stay **out of this repo** because it lives in OneDrive: syncing a 28 GB file, or OneDrive evicting it to
the cloud, breaks the memory-mapped reads both engines rely on. Models should sit on a local NVMe drive.

Your system CUDA 12.9 toolkit isn't touched; both engines use the CUDA 13.5 runtime and cuBLAS DLLs installed next
to them (driver 610.60 runs them).

Full measured results and conditions: [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Getting the published numbers

The published 16 GB numbers assume ~15.5 GiB of free VRAM. On this desktop the 5080 also drives the display, so
anywhere from 2 to 5 GB is taken before the model loads. In order of impact (details in [docs/TUNING.md](docs/TUNING.md)):

1. **Drive the monitor from the CPU's iGPU** (Core Ultra 9 285K has one; it's disabled right now). This frees the whole
   card.
2. Close GPU-heavy apps (browsers, Electron apps, games) before starting the server.
3. Raise `TdrDelay`, grant "Lock pages in memory", and keep a page file of at least 32 GB.
4. If VRAM stays tight, use `-Model basalt-stq-2.75` or `-Mode mtp`.

Expect real coding/agent traffic at roughly 60–80% of the bench's structured-output peak: drafters accept fewer
tokens on novel prose than on JSON or repetitive edits.

## Layout

```
scripts/doctor.ps1    read-only machine check
scripts/install.ps1   pinned, hash-verified install of a stack + model
scripts/serve.ps1     start the OpenAI-compatible server
scripts/bench.py      stdlib benchmark: decode tok/s, TTFT, per workload
scripts/common.ps1    shared helpers
config/pins.json      every download, pinned
wsl/tensorfold.sh     optional TensorFold FITQ stack under WSL2
docs/STACKS.md        the research, distilled and corrected
docs/TUNING.md        Windows / VRAM / RAM tuning
docs/BENCHMARKS.md    measured results on this machine
```
