# Landscape: everything considered

Every engine, weight pack, drafter, tuning trick and public claim that has come up, with its status on this PC.
Add to it whenever something new appears (see [AGENTS.md](../AGENTS.md)). Status: **default** (what `serve.ps1`
runs), **tested** (installed and measured here), **installed** (scripted, not fully measured), **rejected** (checked,
doesn't fit this machine, with the reason), **watch** (not testable yet, or worth re-checking).

Measured numbers are output tok/s, reasoning off, prose / code / JSON / edit, unless noted. Details per stack:
[STACKS.md](STACKS.md). Results by date: [BENCHMARKS.md](BENCHMARKS.md).

## Engines

| Name | Link | Status | Checked | Evidence / verdict |
|---|---|---|---|---|
| Basalt v0.7.3 | [jesdga95/basalt](https://github.com/jesdga95/basalt) | **default** | 2026-12-13 | Prebuilt Windows x64, Blackwell-only, OpenAI + Anthropic API. NVFP4 pack: 212 / 447 / 531 / 819, prefill 13–18K. |
| llama.cpp b12977 (CUDA 13.5) | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | tested (fallback) | 2026-12-12 | 65 / 111 / 125 / 133, prefill ~870. Any `-ot` disables `--fit`; leave placement to `--fit`. Has `--ple`, `--lazy-mode`, `--n-cpu-moe`, `draft-dflash2`, `--moe-cache-mib`. |
| qwen4_fast v0.4.1 | [chenwainuo/qwen4_fast](https://github.com/chenwainuo/qwen4_fast) | tested | 2026-12-13 | 72 / 147 / 160 / 230, prefill ~2,100. Windows build greedy-only; maps n-gram table into RAM. `install.ps1 -Stack qwen4fast`. |
| aktor-lab Basalt fork | [aktor-lab/Qwen4-Basalt-NVFP4](https://github.com/aktor-lab/Qwen4-Basalt-NVFP4) | watch | 2026-12-12 | Pins `aktor-lab/basalt@2d37ba02` (16 GB tuning branch), source build only. Upstream v0.7.3 used instead. |
| TensorFold FITQ | [aktor-lab/Qwen4-TensorFold-FITQ](https://github.com/aktor-lab/Qwen4-TensorFold-FITQ) | installed (WSL wrapper) | 2026-12-12 | The source report's first pick. Linux + CUDA 13 + Zig; needs ≥24 GiB in WSL (capped at 8 GB here). Published 16 GB numbers 135–220 tok/s trail Basalt. [wsl/tensorfold.sh](../wsl/tensorfold.sh). |
| LookAtMyQuant | [ShinMegamiBoson/lookatmyquant](https://github.com/ShinMegamiBoson/lookatmyquant), [site](https://lookatmyquant.com) | rejected | 2026-12-12 | Triton/PyTorch, no Windows; the 14.7 GB split doesn't fit beside the desktop. |
| Betelgeuse | [Betelgeuse-AI/Betelgeuse](https://github.com/Betelgeuse-AI/Betelgeuse) | rejected | 2026-12-12 | llama.cpp fork tuned for 12 GB / RTX 3060; Windows sm_120 build compile-only. Its main features are now in mainline llama.cpp. |
| vLLM / SGLang | – | rejected | 2026-12-12 | A 35B MoE at usable precision doesn't fit 16 GB; neither offloads experts as well. |

## Weights and quant packs

| Pack | Link | Size | Accuracy vs BF16 | Status | Evidence |
|---|---|---|---|---|---|
| Basalt stock NVFP4 | [jesdga/Qwen4-35B-A3B-Basalt](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) | 34.4 GB | 93.71% top-1, KLD 0.072 | **default** | Fastest measured here despite ~36% of experts in RAM. |
| STQ-Trellis 3.0 / 2.75 / 2.5 bpw (Basalt) | [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt) | 28.5 / 27.5 / 26.5 GB | 91.22% / 90.00% / 88.78% | tested (3.0), deleted | 3.0 bpw: 200 / 249 / 405 / 559 (2026-12-13), 194 / 295 / 471 / 656 (2026-12-12). |
| Unsloth UD-IQ4_XS GGUF | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | 20.5 + 11.5 GB | not published on the same suite | tested; shard 1 deleted | Shard 2 (n-gram table, IQ4_NL) kept; it is byte-identical to qwen4_fast's. |
| Unsloth UD-Q3_K_XL GGUF | same | 19.4 + 11.5 GB | – | pinned, untested | The step down if RAM is short. |
| GSQ-RCO IQ3_XXS GGUF | [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) | 14.47 GiB + n-gram | "99.6% of base" (post; not checked) | watch | The 1M-context RTX 3060 recipe uses it. |
| qwen4_fast IQ3_XXS track | [chenwainuo/Qwen4-35B-A3B-qwen4_fast](https://huggingface.co/chenwainuo/Qwen4-35B-A3B-qwen4_fast) | 27.0 GB | GSQ-RCO repack | tested, deleted | See qwen4_fast above. |
| DjsantiX GSQ-RCO Basalt pack | Hugging Face (DjsantiX) | – | – | rejected | Its own numbers are 100–153 tok/s. |
| TensorFold FITQ 3.00 / 4.00 bpw presets | aktor-lab (above) | – | "4.00 bpw improved in v1.0.3" | watch | Needs the WSL stack. |

## Drafters (speculative decoding)

| Drafter | Where | Status | Notes |
|---|---|---|---|
| DFlash2 block drafter | `RadixArk/Qwen4-35B-A3B-Dflash2`, built into Basalt packs; `draft-dflash2` in llama.cpp | **default** (Basalt `fast` / `long` / `max`) | No licence tag on its own model card; the STQ and TensorFold repos label it Apache-2.0. |
| MTP head | built into the model | tested (Basalt `-Mode mtp`, llama.cpp) | ~0.5 GiB less VRAM than DFlash2; best free-prose speed here (273 tok/s). |
| SamLookup (suffix automaton) | qwen4_fast "hybrid" mode | tested | Combined with DFlash2 in qwen4_fast. |

## GPU, driver and OS tuning ("unlocking" the card)

| Item | Link | Applies to RTX 5080? | Status |
|---|---|---|---|
| gpu-unlock (lifts the GeForce FP16/BF16 tensor-throughput cap) | [Zagitta/gpu-unlock](https://github.com/Zagitta/gpu-unlock) | No: Blackwell not supported | rejected |
| Display on the CPU's iGPU (frees the whole card) | [TUNING.md](TUNING.md) | Yes (iGPU disabled in BIOS now) | proposed, needs the user |
| Close or de-accelerate apps holding VRAM | `doctor.ps1` lists them | Yes: dwm ~1.2 GB, Discord ~0.9 GB, Brave ~0.5 GB measured | proposed |
| Power limit | `nvidia-smi -q` | No headroom: limit 360 W = max; ~210 W used | checked 2026-12-13 |
| PCIe link / Resizable BAR | `nvidia-smi -q` | Already Gen 5 ×16, ReBAR on | checked 2026-12-13 |
| TdrDelay, Lock pages in memory, page file | [TUNING.md](TUNING.md) | Yes | documented |

More options (clocks, memory overclock, driver sysmem fallback, RAM speed) are being researched and will be listed
here with sources.

## Public claims checked

| Claim | Source | What it really is | Our best comparable |
|---|---|---|---|
| 732 tok/s sustained, 825 peak, RTX 5070 Ti Laptop 12 GB, "stock NVFP4 + DFlash 2", 512K ctx | [X post](https://x.com/fawnunwrap/status/2131388148773204276/video/1) | Unreleased, unverifiable. Best public 5070 Ti Laptop figure found: 283.6 tok/s (Basalt v0.7.0, NVFP4). | 801–819 tok/s on code edits (structured output); 447 writing code. |
| qwen4_fast: RTX 5080 653 tok/s (5090 1,480 … 3060 178) | [chenwainuo/qwen4_fast](https://github.com/chenwainuo/qwen4_fast), [picker](https://qwen4-fast.vercel.app) | HumanEval-164 average, headless Linux, 100% experts in VRAM; its general-prompt runs crashed. | qwen4_fast here: 147 code. Basalt NVFP4: 447 code. |
| Full 1M context on an RTX 3060 12 GB, ~33 tok/s decode | [X post](https://x.com/DogukanUrker/status/2129542368403845427) | A context-length recipe (all experts in RAM, q4_0 KV), not a speed one. | NVFP4 `max` loads 1M context; 555K-token prompt stopped by the RAM guard. |
| RTX 5090 ~2,316 tok/s (FITQ 4.00 bpw + DFlash2) | the source report | A highly repetitive code edit, the drafter's best case. | 819 on our edit workload. |
| Basalt community run, Linux RTX 5080, 47 GB RAM | Basalt `docs/community/runs/` | 387 prose / 907 JSON / 684 decode, 20.7K prefill at 16K. | 212–273 prose / 531–544 JSON. |

## Tools used by this repo

`uv` (Python envs), `hf` CLI (pinned downloads), `gh` (repo and PR), `nvidia-smi` (GPU telemetry), Windows
performance counters (per-app VRAM), headless Edge (report screenshots).
