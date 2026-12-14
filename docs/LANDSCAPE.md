# Landscape: everything considered

Every engine, weight pack, drafter, tuning trick and public claim that has come up, with its status on this PC.
Add to it whenever something new appears (see [AGENTS.md](../AGENTS.md)). Status: **default** (what `serve.ps1`
runs), **tested** (installed and measured here), **installed** (scripted, not fully measured), **rejected** (checked,
doesn't fit this machine, with the reason), **watch** (not testable yet, or worth re-checking).

Measured numbers are output tok/s, reasoning off, prose / code / JSON / edit, unless noted. Numbers for anything
not marked tested or default are the project's own or a community report, linked, and not reproduced here. Details per stack:
[STACKS.md](STACKS.md). Results by date: [BENCHMARKS.md](BENCHMARKS.md).

## Engines

| Name | Link | Status | Checked | Evidence / verdict |
|---|---|---|---|---|
| Basalt v0.7.3 | [jesdga95/basalt](https://github.com/jesdga95/basalt) | **default** | 2026-12-13 | Prebuilt Windows x64, Blackwell-only, OpenAI + Anthropic API. NVFP4 pack: 212 / 447 / 531 / 819, prefill 13–18K. Still the newest tag on 2026-12-13 and at 01:40 on 2026-12-14. Main since the tag (unreleased, not built here): CPU kernel work for other formats (AVX-VNNI backends for EXL3 and KQ rows, MXFP8 and MXFP4 AVX-2 rows; NVFP4 rows already use AVX-VNNI-INT8 here), `--gpu-plan` with a memory section from a dry run of the start (#2604, #2611), `POST /v1/cache/clear`, an OpenAPI document at `/docs`, streaming-parser speedups, and community runs (an RTX 5080 Linux run updated to v0.7.3, two RTX 5090 Windows runs: BENCHMARKS community table). Open Windows issue [#2477](https://github.com/jesdga95/basalt/issues/2477): first prompt hangs with int8 KV on a 5070 Ti / 32 GB (not seen here). A community 5070 Ti run reports 568.6 tok/s decode, 14.0K / 17.9K prefill at 16K / 64K ([#2314](https://github.com/jesdga95/basalt/pull/2314), flags unstated). |
| llama.cpp b12977 (CUDA 13.5) | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | tested (fallback) | 2026-12-12 | 65 / 111 / 125 / 133, prefill ~870. Newer: b13171 (2026-12-11) and a DFlash fix (#34486, 2026-12-12); Qwen4 DFlash2 conversion PR #33695 still open. Any `-ot` disables `--fit`; leave placement to `--fit`. Has `--ple`, `--lazy-mode`, `--n-cpu-moe`, `draft-dflash2`, `--moe-cache-mib`. |
| qwen4_fast v0.4.1 | [chenwainuo/qwen4_fast](https://github.com/chenwainuo/qwen4_fast) | tested | 2026-12-13 | 72 / 147 / 160 / 230, prefill ~2,100. Windows build greedy-only; maps n-gram table into RAM. `install.ps1 -Stack qwen4fast`. |
| aktor-lab Basalt fork | [aktor-lab/Qwen4-Basalt-NVFP4](https://github.com/aktor-lab/Qwen4-Basalt-NVFP4) | watch | 2026-12-12 | Pins `aktor-lab/basalt@2d37ba02` (16 GB tuning branch), source build only. Upstream v0.7.3 used instead. |
| TensorFold FITQ | [aktor-lab/Qwen4-TensorFold-FITQ](https://github.com/aktor-lab/Qwen4-TensorFold-FITQ) | installed (WSL wrapper) | 2026-12-12 | The source report's first pick. Linux + CUDA 13 + Zig; needs ≥24 GiB in WSL (capped at 8 GB here). Published 16 GB numbers 135–220 tok/s trail Basalt. [wsl/tensorfold.sh](../wsl/tensorfold.sh). |
| LookAtMyQuant | [ShinMegamiBoson/lookatmyquant](https://github.com/ShinMegamiBoson/lookatmyquant), [site](https://lookatmyquant.com) | rejected | 2026-12-12 | Triton/PyTorch, no Windows; the 14.7 GB split doesn't fit beside the desktop. |
| Betelgeuse | [Betelgeuse-AI/Betelgeuse](https://github.com/Betelgeuse-AI/Betelgeuse) | rejected | 2026-12-12 | llama.cpp fork tuned for 12 GB / RTX 3060; Windows sm_120 build compile-only. Its main features are now in mainline llama.cpp. |
| vLLM v0.35.0 / SGLang v1.0.0 | [vLLM](https://github.com/vllm-project/vllm/releases), [SGLang](https://github.com/sgl-project/sglang/releases/tag/v1.0.0) | rejected | 2026-12-13 | A 35B MoE at usable precision doesn't fit 16 GB. vLLM 0.35 adds Blackwell FP8 for Qwen4-Exp; SGLang 1.0 can page experts from disk. Neither mentions Windows. |
| QEngine 2.3.0 | [bpx03/QEngine](https://github.com/bpx03/QEngine) | **watch: test next** | 2026-12-13 | Windows-native installer, sm_120, dynamic DFlash2 (0–7 draft tokens), 4-bit KV. Its one 16 GB figure: 240 / 257 tok/s narrative / code (MTP default on 16 GB). **2026-12-14: blocked on disk.** The recommended Qwen4 checkpoint (A-KF, [bpx03/Qwen4-35B-A3B-KF4-DenseINT8-QEngine](https://huggingface.co/bpx03/Qwen4-35B-A3B-KF4-DenseINT8-QEngine)) is 43.7 GiB, 19.4 of it `ngram_int8.safetensors`; C: has 51 GB free and the page file can still grow ~5 GB. On one card under 18 GiB it runs a small-VRAM mode (experts in pinned host RAM, cached on the card, MTP drafts): its author measured 207 tok/s short-reply decode and 10,210 tok/s prefill on a 3090 limited to 16 GB, below Basalt here (code ~400, prompt reading 13–19K). Host RAM wanted: up to 16.6 GB of experts plus the 20.8 GB n-gram table ("64 GB of RAM holds everything"); with ~16 GiB available here it would read experts from the SSD (2.2+). Needs space freed (the user's call) before a test. |
| Strata v0.2.30 | [Niko1221/Strata](https://github.com/Niko1221/Strata) | watch | 2026-12-13 | App + Qwen4 engine, Windows installer, CUDA 12.9/13. Published RTX 5080 figure: 312 → 393 tok/s (GSQ-RCO IQ2_S, DFlash2), below our 447. |
| ExLlamaV3 1.7.4 | [turboderp-org/exllamav3](https://github.com/turboderp-org/exllamav3/releases), [EXL3 quants](https://huggingface.co/turboderp/Qwen4-35B-A3B-exl3) | watch | 2026-12-13 | Qwen4 since 1.7.0, Windows wheels; no expert offload documented, so a 35B MoE won't fit 16 GB at useful bpw. |
| ik_llama.cpp | [#3083](https://github.com/ikawrakow/ik_llama.cpp/pull/3083), [#3103](https://github.com/ikawrakow/ik_llama.cpp/pull/3103) | watch | 2026-12-13 | Qwen4, DFlash2, MTP; source build. 4070 with CPU experts: 43 → 78 tok/s code. |
| sergqwer/strata-nvfp4 | [repo](https://github.com/sergqwer/strata-nvfp4) | watch | 2026-12-13 | Strata fork, GPTQ q4i pack, 512K; its 16 GB figures are emulated on a 5090. |
| Gizlang NV4 | [gizai/Qwen4-35B-A3B-Gizlang-NV4](https://huggingface.co/gizai/Qwen4-35B-A3B-Gizlang-NV4) | rejected | 2026-12-13 | Closed-source plugin, preview. |
| satellitedown/qwengine | [repo](https://github.com/satellitedown/qwengine) | rejected | 2026-12-13 | Needs ≥24 GB with every expert in VRAM. |
| TensorRT-LLM 1.4.0rc6 / TensorRT-Edge-LLM | [releases](https://github.com/NVIDIA/TensorRT-LLM/releases) | rejected | 2026-12-13 | Qwen4-Exp on RTX PRO 6000 only; Edge's MoE support is Qwen3-30B-A3B. |
| KTransformers, PowerInfer, MLC-LLM | – | rejected | 2026-12-13 | No Qwen4 support found. |
| Ollama v0.40.21, LM Studio 1.2.6 | – | rejected | 2026-12-13 | llama.cpp underneath; no gain over running llama.cpp directly. |

## Weights and quant packs

| Pack | Link | Size | Accuracy vs BF16 | Status | Evidence |
|---|---|---|---|---|---|
| Basalt stock NVFP4 | [jesdga/Qwen4-35B-A3B-Basalt](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) | 34.4 GB | 93.71% top-1, KLD 0.072 | **default** | Fastest measured here despite ~36% of experts in RAM. |
| STQ-Trellis 3.0 / 2.75 / 2.5 bpw (Basalt) | [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt) | 28.5 / 27.5 / 26.5 GB | 91.22% / 90.00% / 88.78% | tested (3.0), deleted | 3.0 bpw: 200 / 249 / 405 / 559 (2026-12-13), 194 / 295 / 471 / 656 (2026-12-12). |
| Unsloth UD-IQ4_XS GGUF | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | 20.5 + 11.5 GB | KLD 0.0532 / 91.83% top-1 (Unsloth's suite) | tested; shard 1 deleted | Shard 2 (n-gram table, IQ4_NL) kept; it is byte-identical to qwen4_fast's. Unsloth now points to Qwen's official MTP weights of 2026-12-07 ("15–20% faster"); re-fetch the MTP head before the next llama.cpp test. |
| Unsloth UD-Q3_K_XL GGUF | same | 19.4 + 11.5 GB | – | pinned, untested | The step down if RAM is short. |
| GSQ-RCO IQ3_XXS GGUF | [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) | 14.47 GiB + n-gram | "99.6% of base" (post; not checked) | watch | The 1M-context RTX 3060 recipe uses it. |
| qwen4_fast IQ3_XXS track | [chenwainuo/Qwen4-35B-A3B-qwen4_fast](https://huggingface.co/chenwainuo/Qwen4-35B-A3B-qwen4_fast) | 27.0 GB | GSQ-RCO repack | tested, deleted | See qwen4_fast above. |
| DjsantiX GSQ-RCO Basalt pack | Hugging Face (DjsantiX) | – | – | rejected | Its own numbers are 100–153 tok/s. |
| TensorFold FITQ 3.00 / 3.50 / 4.00 bpw presets | aktor-lab (above) | – | KL 0.0921 / 0.0519 / 0.0219 (aktor's own corpus) | watch | Needs the WSL stack. |
| Basalt MXFP8 8-bit pack | Basalt v0.7.2 | not checked (8-bit experts: larger than NVFP4) | KLD 0.0390 / 95.37% top-1 | watch | More accurate, much larger; doesn't fit beside the desktop at speed. |
| Basalt EXL3 6.08 bpw pack | [precision doc](https://github.com/jesdga95/basalt/blob/main/docs/precision/qwen4-35b-a3b.md) | 39.0 GiB | KLD 0.0360 | watch | RTX 5080: 180 tok/s plain, 242 with DFlash 2 (reported). The accuracy option, if disk and RAM allow. |

Accuracy numbers from different suites aren't comparable: the same Unsloth UD-Q8_K_XL file scores KLD 0.0330 on
Basalt's suite and 0.0171 on Unsloth's. Within Basalt's suite (417 conversations vs BF16): MXFP8 0.0390 < NVFP4
0.0721 < STQ 3.0 0.1330 < STQ 2.75 0.1707 < STQ 2.5 0.2118; NVFP4 KV adds ~0.006–0.007 over int8 KV.

## Drafters (speculative decoding)

| Drafter | Where | Status | Notes |
|---|---|---|---|
| DFlash2 block drafter | `RadixArk/Qwen4-35B-A3B-Dflash2`, built into Basalt packs; `draft-dflash2` in llama.cpp | **default** (Basalt `fast` / `long` / `max`) | No licence tag on its own model card; the STQ and TensorFold repos label it Apache-2.0. |
| MTP head | built into the model | tested (Basalt `-Mode mtp`, llama.cpp) | ~0.5 GiB less VRAM than DFlash2; best free-prose speed here (273 tok/s). |
| SamLookup (suffix automaton) | qwen4_fast "hybrid" mode | tested | Combined with DFlash2 in qwen4_fast. |
| DMTP (`--drafter dmtp`) | Basalt v0.7.2+, needs a pack with a `dmtp` section | not available | MTP for the first token, a DFlash2-style block behind it; draft round 6.5 → 5.0 ms. **Our NVFP4 pack has no `dmtp` section** (sections: `mtp`, `dflash2`; read with Basalt's `tools/model_file.py`, 2026-12-13), so it can't be tried without converting a published DMTP drafter into the pack. |
| incoai DFlash2 (long-context fine-tune) | [incoai/Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2) | watch | No acceptance numbers; SGLang quick start. |
| diffbot tuned MTP head | [diffbot/Qwen4-35B-A3B](https://huggingface.co/diffbot/Qwen4-35B-A3B) | watch | vLLM only: 464 vs 223 tok/s on an RTX PRO 6000. |
| EAGLE-3 | – | – | None published for Qwen4. |

RadixArk's DFlash2 accepts 4.35 tokens per round pooled at T=1 but 2.79 on MT-Bench, which is why prose gains least.

## GPU, driver and OS tuning ("unlocking" the card)

| Item | Link | Applies to RTX 5080? | Status |
|---|---|---|---|
| gpu-unlock (lifts the GeForce FP16/BF16 tensor-throughput cap) | [Zagitta/gpu-unlock](https://github.com/Zagitta/gpu-unlock) | No: Blackwell not supported | rejected |
| Display on the CPU's iGPU (frees the whole card) | [TUNING.md](TUNING.md) | Yes (iGPU disabled in BIOS now) | proposed, needs the user |
| Close or de-accelerate apps holding VRAM | `doctor.ps1` lists them | Yes: dwm ~1.2 GB, Discord ~0.9 GB, Brave ~0.5 GB measured | proposed |
| Power limit | `nvidia-smi -q` | No headroom: limit 360 W = max; ~210 W used | checked 2026-12-13 |
| PCIe link / Resizable BAR | `nvidia-smi -q` | Already Gen 5 ×16, ReBAR on | checked 2026-12-13 |
| TdrDelay, Lock pages in memory, page file | [TUNING.md](TUNING.md) | Yes | documented |
| Sysmem fallback policy, "prefer max performance", memory OC, locked clocks, TCC, P2P/vGPU/NVENC unlocks, RAM speed | [TUNING.md §1c](TUNING.md#1c-unlocking-the-card-what-exists-and-what-applies-to-an-rtx-5080) | Mostly no; sysmem fallback and iGPU worth trying; RAM speed needs new DIMMs | researched 2026-12-13 |
| Is NVFP4 tensor throughput capped on GeForce? | NVIDIA Blackwell whitepapers | No: FP4 900 TFLOPS on the 5080, 2× its FP8 rate (FP8/BF16 with FP32 accumulate are halved) | researched 2026-12-13 |

## Engine knobs (Basalt, NVFP4 pack)

Lossless flags unless noted; each is tried one at a time against a baseline with `scripts/sweep.py`.

| Knob | Default | Status | Evidence |
|---|---|---|---|
| `--vision off` | vision on GPU | tested 2026-12-13 | Adds 1.0 GiB to the free RAM Basalt plans with (A/B, 3 starts each), ~0.2 GiB once loaded. Helps only when free RAM is at the edge of the drop. [BENCHMARKS](BENCHMARKS.md#2026-12-13-evening-the-desktop-as-used). Reading with the auto chunk: 32K 14.2K / 128K 11.6K tok/s vs 12.0K / 9.8K (3 interleaved starts each), because the bigger RAM copy covers more lent slots; raises the pin limit to 12.6–13.1 GiB (from ~12.0). |
| `--ram-reserve-mib 1024` | 2048 | rejected with vision on | Engine failed to start: `RAM ran out loading (1017 MiB free)`. Works with vision off (2.5 GiB left free). |
| `--prefill-cpu-share` | 0.6 | tested 2026-12-13: no effect | "Share of streamed prompt experts the CPU computes" (Basalt docs). 0 / 0.3 / 0.9 against 0.6: the apparent 3× read gain was free RAM rising between starts (journal 2026-12-13, [`prefill-share.json`](../config/sweeps/prefill-share.json)). |
| `--prefill N` (prompt chunk) | auto (41–48K tokens here) | **default (`serve.ps1`): 16384 from 2026-12-13; since 2026-12-14 8192 below 19.6 GiB available, 16384 from there** | 16K: 32K/128K prompts read at 18.3–19.1K tok/s in all 14 starts with the 2 GiB reserve, vs 4.8–12.4K / 9.0–9.9K auto at the same free RAM, because a smaller chunk borrows fewer GPU cache slots than Basalt's RAM copy covers (no SSD re-reads). 24K/32K read 32K prompts as fast, the agent prompt ~15% slower. Its write cost came from the pin budget (next row), fixed by the reserve rule. [TUNING §1d](TUNING.md#1d-prompt-chunk-size-and-basalts-pinned-ram-copy) At 16.5 GiB available (ballast, 3 starts each): 8K read 13.0K agent / 16.0K at 128K, 16K 11.5K / 11.6K, auto 3.0K / 7.4K. At 18.0 GiB (3 starts each): 8K 18.2K agent / 18.3K at 32K, 16K 15.3K / 17.6K, writing level: the RAM copy covers 8K's 1,143 borrowed slots but not 16K's 2,004. At 19.5 GiB (3 starts each, 2026-12-14): 16K 18.7K agent / 19.3K at 128K, 8K 18.2K / 18.3K, writing level; both covered (16K copy 2,356–2,413 slots), and on a straight line the 16K copy covers 2,004 from ~19.0 GiB, so the 19.6 line may come down. |
| `--prefill auto:N` (auto-fit, capped at N) | – | tested 2026-12-13 | Picked 16,384 with `auto:16384` at 16.5 GiB available and matched `--prefill 16384` (11.6K agent read, 494 write, 3 starts). No reason to prefer it over a fixed chunk here. |
| Pinned RAM copy vs DXGI pin budget | sized from free RAM | found 2026-12-13; worked around in `serve.ps1` | Basalt pins its RAM copy only under the GPU's DXGI non-local budget − usage − 1 GiB (~12.0 GiB vision on, 12.6–13.1 off, here; the refusal prints 11.73 / 12.57). Over it the copy stays pageable: median write 462 vs 505 tok/s (vision on, 10 vs 29 starts). Not clamped when sized: [draft upstream report](upstream/basalt-pin-budget.md), not posted. |
| `--ram-reserve-mib` above 2048 | 2048 | tested 2026-12-13; **2048 + RAM available above 19.6 GiB is the default** | Shrinks the RAM copy 1:1 (keeps it pinned: 3072 wrote 506 vs 469 for 16K chunks alone and read within ±4%), but raises Basalt's RAM floor 1:1, so only when RAM is plentiful. 4096 shrank the copy below the borrowed slots: reads 5–16% slower than 3072. [`pin-fit.json`](../config/sweeps/pin-fit.json) |
| `--pool-workers N` (CPU expert pool) | auto: 15 here (7 P-cores + half the 16 E-cores) | tested 2026-12-14: keep auto | 8 workers: code / game / agent write −5 / −5 / −6%; 11 and 19: within ±3%; 23: −8 / −10 / −12%. [`basalt-knobs.json`](../config/sweeps/basalt-knobs.json), 2 starts each at 18.0 GiB available, [BENCHMARKS](BENCHMARKS.md#2026-12-1314-midnight-basalts-engine-knobs-one-at-a-time). Why, from `--wait-stats` ([`pool-wait.json`](../config/sweeps/pool-wait.json), 2 starts each, 16.0 GiB): the GPU's wait for the CPU per decode window rose from 0.83 / 1.23 ms (game / agent, 15 workers) to 1.29 / 1.82 with 8 (CPU experts queue) and 2.07 / 2.79 with 23 (every layer's CPU work lands ~40 µs later, even one expert), and the verify call grew by as much. [BENCHMARKS](BENCHMARKS.md#2026-12-14-0135-why-basalts-15-cpu-workers-win) |
| `--pool-affinity p-cores` | auto | tested 2026-12-14: rejected | 7 workers on the P-cores only: code −7%, game −6%, agent write −8%. Same sweep. |
| `--spec N` (verify window) | 8 | tested 2026-12-14: keep 8 | 6: within the noise. 12: +3–4% on code / game / agent from one start in the knob sweep; two more starts in [`vram-reserve.json`](../config/sweeps/vram-reserve.json): within ±3% on everything, and nothing added to a 400 MiB reserve. |
| `--suffix-draft N` (prompt-lookup drafts) | 3 | tested 2026-12-14: no effect | 0 and 2 within the noise (agent write +1 / −2%). Same sweep. |
| `--adapt-swaps N` (expert swaps per adaptive round) | 96 | tested 2026-12-14: rejected | 192: agent prompt read −12% in both starts (14.1K / 13.9K vs 16.2K / 15.7K), writing no faster. Same sweep. |
| `--vram-reserve-mib N` (VRAM kept free) | 700 on Windows (544 elsewhere; floor 256) | tested 2026-12-14: **keep 700** (a lower value is an opt-in for a quiet desktop) | Knob sweep: 400 wrote +3% and read +8% on the agent task. [`vram-reserve.json`](../config/sweeps/vram-reserve.json) (2 starts each, 32K / 128K prompts too): 550 / 400 / 256 against 700: agent write +3 / +3 / +4%, agent read +3 / +10 / +16%, game +4 / +4 / +5%, 128K read +3 / +3 / +5%; ~75–90 more expert-cache slots per step; every 128K prompt read cleanly. But with another program taking 300 MiB after load ([`vram-pressure.json`](../config/sweeps/vram-pressure.json), `scripts/vram_ballast.py`), 400 and 256 cut code / game writing 50–70% and the RAM guard then refused requests (the driver moved VRAM contents to system RAM); 700 absorbed 300 MiB and lost 21–30% on short requests at 600. [BENCHMARKS](BENCHMARKS.md#2026-12-14-0054-what-the-vram-reserve-protects) |
| `--decode-timing`, `--wait-stats` (diagnostics) | off | tested 2026-12-14: used for diagnosis | Per request: windows, rows checked and tokens kept per window, ms per window and the verify call's share; every 200 windows how long the GPU waited for the CPU-held experts, by layer. One start on the defaults: the verify call is 82–84% of a 9.9–11.8 ms window, the CPU wait ~1 ms of it (~10%), layer 0 a quarter of the wait; speeds level with the defaults. [BENCHMARKS](BENCHMARKS.md#2026-12-14-0121-where-a-decode-windows-time-goes) |
| Idle slot keeps its conversation in RAM (`conversation-cache-*`) | `conversation-cache-mib 0` (off), but each idle slot's own conversation stays in RAM outside that budget, floor `conversation-cache-min-free-mib` 2560 | found 2026-12-14 | After a 135K prompt the idle slot held 1,046 MiB; the next 556K read hit the RAM guard and was stopped at 360K tokens, and the guard freed the parked conversation only afterwards. Not yet tested: a higher `--conversation-cache-min-free-mib` to keep large conversations out of RAM. [BENCHMARKS](BENCHMARKS.md#2026-12-14-0225-long-context-writing-speed-and-recall-to-a-million-tokens) |
| Long-context recall (`longctx` workload) | – | tested 2026-12-14 | `max`, NVFP4 KV: copying 60 hashed records word for word, 100% at 33K, 97–100% at 135K, 33–35% at 1.02M (one of three spans right per run; the middle span never). Speed with the context full: 644–702 tok/s to 135K, 274 at 556K, 115–158 at 1.02M. Next: int8 KV. |
| `--profile` (per-stage GPU times) | off | not run | Prints only from Basalt's multi-slot batch round (`serve/batch.cpp`), which a single request never reaches. |
| RTX 5060 Ti 16 GB "wave-8 champion" recipe | [aktor-lab/Qwen4-Basalt-NVFP4 `configs/rtx5060ti-16gb-wave8-champion-6fea4593.toml`](https://github.com/aktor-lab/Qwen4-Basalt-NVFP4) | watch | A fork (Maxrio9/basalt) at 180 W, 8K context: `--prefill-cpu-share 0 --pool-workers 8 --adapt-swaps 0 --suffix-draft 0 --expert-cache 6300 --mmap-experts --expert-profile qwen4exp-40x256.prof --exp a3b_down_stream_min=65,df2_max_t=8`; 127.65 tok/s mean decode. Its knobs feed the sweeps above; the fork itself isn't installed. |
| `--expert-profile` (precomputed expert hotness) | none passed | watch | Used by the recipes to pick which experts stay on the GPU; check whether the official pack embeds one. |

## Public claims checked

| Claim | Source | What it really is | Our best comparable |
|---|---|---|---|
| 732 tok/s sustained, 825 peak, RTX 5070 Ti Laptop 12 GB, "stock NVFP4 + DFlash 2", 512K ctx | [X post](https://x.com/fawnunwrap/status/2131388148773204276/video/1) | Unreleased, unverifiable; still nothing public on GitHub, Hugging Face or [llamaperf](https://llamaperf.com/gpu/rtx-5070-ti-laptop-12gb) on 2026-12-13. Best public 5070 Ti Laptop figure: 283.6 tok/s (Basalt v0.7.0, NVFP4). | 801–819 tok/s on code edits (structured output); 447 writing code. |
| qwen4_fast: RTX 5080 653 tok/s (5090 1,480 … 3060 178) | [chenwainuo/qwen4_fast](https://github.com/chenwainuo/qwen4_fast), [picker](https://qwen4-fast.vercel.app) | HumanEval-164 average, headless Linux, 100% experts in VRAM; its general-prompt runs crashed. | qwen4_fast here: 147 code. Basalt NVFP4: 447 code. |
| Full 1M context on an RTX 3060 12 GB, ~33 tok/s decode | [X post](https://x.com/DogukanUrker/status/2129542368403845427) | A context-length recipe (all experts in RAM, q4_0 KV), not a speed one. | NVFP4 `max` loads 1M context; 555K-token prompt stopped by the RAM guard (2026-12-13). 2026-12-14: `max` read 1,015,621 tokens in 180 s (5,643 tok/s) and 555,537 in 56 s, twice each, at 16.8 GiB available ([BENCHMARKS](BENCHMARKS.md#2026-12-14-0208-every-mode-on-todays-defaults-and-a-million-token-prompt)). Writing at 1M not measured yet. |
| RTX 5090 ~2,316 tok/s (FITQ 4.00 bpw + DFlash2) | the source report | A highly repetitive code edit, the drafter's best case. | 819 on our edit workload. |
| Basalt community run, Linux RTX 5080, 47 GB RAM | Basalt `docs/community/runs/` | 387 prose / 907 JSON / 684 decode, 20.7K prefill at 16K. | 212–273 prose / 531–544 JSON. |
| Basalt community runs on **Windows** 16 GB cards, 2026-12-13 (`basalt-bench --community`, preset `community-1`: three decode fixtures plus 16K and 64K prefills, each in a cold engine, int8 KV, engine defaults) | [`docs/community/runs/qwen4-35b-a3b/`](https://github.com/jesdga95/basalt/tree/main/docs/community/runs/qwen4-35b-a3b): [5070 Ti, 7800X3D, 31 GB](https://github.com/jesdga95/basalt/blob/main/docs/community/runs/qwen4-35b-a3b/807152664661.json), [5070 Ti, i5-13600K, 96 GB](https://github.com/jesdga95/basalt/blob/main/docs/community/runs/qwen4-35b-a3b/1fef8e0623f4.json), [5060 Ti PCIe 4 ×8, 64 GB](https://github.com/jesdga95/basalt/blob/main/docs/community/runs/qwen4-35b-a3b/7c02f9a437da.json) | Prose / struct / conv / overall decode, prefill 16K / 64K: 5070 Ti 31 GB 228 / 714 / 285 / 529, 13.2K / 16.5K; 5070 Ti 96 GB 176 / 637 / 216 / 429, 7.4K / 13.1K; 5060 Ti 144 / 402 / 193 / 308, 7.8K / 8.1K. (5090 Windows, 62 GB: 387 / 1,130 / 472 / 800, 23.3K / 29.6K.) | Same preset here, 2026-12-13 23:09, apps open: 219 / 678 / 275 / 488, 12.4K / 15.7K: 3.5–8% under the 7800X3D / 5070 Ti / 31 GB box ([BENCHMARKS](BENCHMARKS.md#2026-12-13-late-night-basalts-community-preset-against-other-pcs)). Not submitted upstream. |

## Tools used by this repo

`uv` (Python envs), `hf` CLI (pinned downloads), `gh` (repo and PR), `nvidia-smi` (GPU telemetry), Windows
performance counters (per-app VRAM), headless Edge (report screenshots).
