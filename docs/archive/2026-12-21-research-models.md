# Research: which models fit which NVIDIA gaming PC, with every weight in VRAM + RAM (2026-12-21)

Asked for: models worth running locally besides Qwen4-35B-A3B, every pack an engine here can run, and fit tables for an
RTX 3080 10 GB (16 or 32 GB RAM), this RTX 5080 16 GB + 32 GB desktop, and an RTX 5090 32 GB + 64 GB, under the user's
hard rule: **every weight sits in VRAM + RAM; a setup that reads weights from the SSD during generation fails, whatever
its speed.** Research only: nothing was downloaded, started or stopped; the server on port 8090 was left alone.

Units: file sizes in **GB** (10^9 bytes, as Hugging Face lists them); memory budgets and fits in **GiB** (2^30). Every
figure says where it came from: **[computed]** (this report's arithmetic), **[repo]** (this repository's measured
records), or a named source ([sources](#sources)). Speeds are **write tok/s** (output tokens per second while writing)
or **read tok/s** (prompt tokens per second), as each source reports them; none of the speeds below for models other
than Qwen4 were measured on this PC.

## What changes for the user

1. **Today's default breaks the rule on every machine, including this one.** `scripts/serve.py` starts Basalt with
   `--ple-io direct`, which reads Qwen4's 10.73 GiB n-gram (PLE) table from the SSD in 4 KiB random reads per token
   ([repo] `serve.py` line 84-86, TUNING.md line 202; Basalt's Qwen4 guide: "the `10.73 GiB` n-gram table stays on NVMe";
   [repo] Betelgeuse's preset passes `--lazy-mode on`, the same thing). Under the rule the table must sit in RAM
   (`--ple-io ram`), which adds 10.73 GiB of RAM to every Qwen4 setup.
2. **With the table in RAM, the 34.4 GB NVFP4 pack no longer fits this 5080 PC** ([computed] 25.6 GiB of RAM needed at
   32K against a 21.7 GiB budget; [repo] the same pack already uses 12-14 GiB of process RAM with the table on the SSD).
   Qwen4 still fits here with a smaller expert pack: Basalt STQ 3.0 / 2.5 (+ `--ple-io ram`) or a GGUF at IQ3 with the
   n-gram file loaded, but only when the desktop leaves ~18-20 GiB available.
3. **A model with no n-gram table now scores higher at a similar size: Meta's Muse Glimmer 1.5 30B** (dense; Artificial
   Analysis Intelligence Index v5.1: 31 against Qwen4-35B-A3B's 24). Its community STQ packs fit entirely in this card's
   VRAM. The catch is reading: it is a dense 30B, so long prompts read several times slower than Qwen4 (published:
   5,295 read tok/s at 128K on an RTX 5090, against Qwen4's 29.6K there and ~20K measured here at 135K).
4. **The strongest model that fits a 5090 + 64 GB is Mistral 5 Nano Preview** (95B total, 6.7B active; index 33), in
   VRAM + RAM through Basalt's MXFP4 pack. It does not fit this 5080 PC at its native precision.

## Fit tables

### How the tables are computed

Budgets, per the brief: VRAM = card minus the display's share; RAM = installed minus 10 GiB for Windows and apps. For the
5080 PC (and the other 32/64 GB machines) a second figure, installed minus 15 GiB, is the "busy desktop" the user
describes (10-15 GB of RAM held by the desktop and apps).

| Machine | Card VRAM | Display share | VRAM budget | RAM installed (usable) | RAM budget (−10) | Busy desktop (−15) | Engines that run |
|---|---:|---:|---:|---:|---:|---:|---|
| RTX 3080 10 GB + 16 GB | 10.0 GiB | 2.0 | **8.0** | ~15.7 GiB | **5.7** | – | llama.cpp, Betelgeuse, ExLlamaV3, Strata (not Basalt: Blackwell only) |
| RTX 3080 10 GB + 32 GB | 10.0 GiB | 2.0 | **8.0** | ~31.7 GiB | **21.7** | 16.7 | same |
| RTX 5080 16 GB + 32 GB (this PC) | ~15.9 GiB (16,303 MiB, assumed) | 2.5 | **13.4** | ~31.7 GiB | **21.7** | 16.7 | all, Basalt first |
| RTX 5090 32 GB + 64 GB | 31.8 GiB | 2.0 | **29.8** | ~63.7 GiB | **53.7** | 48.7 | all, Basalt first |

[computed] Display shares are the brief's 1.5-3 GB range (this PC: dwm ~1.2 GB, Discord ~0.9, Brave ~0.5 [repo] LANDSCAPE).
Usable RAM assumes ~0.3 GiB reserved by firmware/iGPU (a guess).

Per pack, the model splits into: **g**, what the engine must keep on the card (dense layers, head, drafter, CUDA
workspace, the engine's VRAM reserve); **e**, the routed experts, which MoE-capable engines can place on the card or in
RAM; **RAM-only** parts (Qwen4's n-gram table, pinned embeddings or vision towers); **host**, the engine's own RAM (plus
Basalt's 2 GiB RAM guard). Then, for a context of N tokens:

```
cache     = bytes_per_token × N + fixed state                      (table below)
card room = VRAM budget − g − cache            (must be ≥ 0, else the pack cannot start)
experts in RAM = max(0, e − card room)
RAM need  = experts in RAM + RAM-only + host
verdict   = "fits in VRAM" if nothing but host RAM is needed, "fits in VRAM+RAM" if RAM need ≤ RAM budget,
            otherwise the engine must leave weights on the SSD: REJECT
dense models: Basalt keeps every weight on the card (models.json "expertsInRam": false), so a dense pack that does not
fit the card is rejected there; llama.cpp can put whole layers in RAM instead (it fits, but runs at CPU speed).
```

Worked example, Qwen4 Basalt NVFP4 on this 5080 PC at 32K: cache = 12,200 B × 32,768 + 0.06 GiB = 0.43 GiB; card room =
13.4 − (4.5 + 0.7) − 0.43 = 7.8 GiB; experts in RAM = 16.88 − 7.8 = 9.1 GiB; RAM need = 9.1 + 10.73 (n-gram) + 0.8
(vision) + 3.0 (Basalt host) + 2.0 (guard) = 25.6 GiB > 21.7: **REJECT**. Cross-check with what this PC measured
[repo]: the pack placed 12.2-12.9 GiB on the card and 7.0-7.4 GiB of experts in RAM, and the process held 12-14 GiB of
RAM with the n-gram table on the SSD; adding the 10.73 GiB table gives 23-25 GiB plus the 2 GiB guard: the same verdict.

#### Cache bytes per token (from each model's config, checked against Basalt's docs)

| Model | Layers that keep every position | Arithmetic (16-bit) | 16-bit B/token | Format used in the tables | B/token used | 32K | 128K | Fixed state |
|---|---|---|---:|---|---:|---:|---:|---|
| Qwen4-35B-A3B | 10 of 40 (Qwen Sparse Attention; 30 Gated DeltaNet) | 10 × (2 KV heads × 256 × 2 + 128 indexer key) × 2 B | 23,040 [computed] | Basalt int8 | 12,200 [repo]¹ | 0.37 GiB | 1.49 GiB | DeltaNet state 30 × 32 × 128 × 128 × 4 B = 60 MiB [computed, fp32 assumed] |
| Inkling-2-Mini | 8 full-attention visits (layers 5, 23 once; 11, 17 three times in the loop) | 8 × 2 × 8 × 128 × 2 B | 32,768 [computed] = Basalt's 32 KiB | Basalt nvfp4 / llama.cpp q8_0 | 10,240 [Basalt] / ~17,400 [computed] | 0.31 / 0.53 GiB | 1.25 / 2.13 GiB | 40 sliding rings, 84.5 MiB [Basalt] |
| Muse Glimmer 1.5 30B | 13 global of 52 (39 sliding-window 2,048) | 13 × 2 × 2 × 128 × 2 B | 13,312 [computed] = Basalt's 13 KiB | int8 | 7,066 (6.9 KiB) [Basalt] | 0.22 GiB | 0.86 GiB | window rings 156 MiB fp16 [Basalt] |
| Mistral 5 Nano (NemoChonk-Nano-95B-A7B) | 8 sparse-attention layers + 1 MTP (32 DeltaProduct mixers keep a fixed state) | 9 × (528 B FP8 row + 132 B indexer) | 5,940 [computed] | Basalt fp8 pool | 6,400 [Basalt] | 0.20 GiB | 0.78 GiB | 201 MiB per slot [Basalt] |
| Qwen3.8-27B | 16 of 64 | 16 × 4 × 256 × 2 × 2 B | 65,536 [computed] = Basalt's 64 KiB | int8 | 33 KiB [Basalt] | 1.03 GiB | 4.1 GiB | DeltaNet state |
| Nemotron-Labs-Cascade-3-30B-A3B | 6 of 52 (23 Mamba, 23 MoE) | 6 × 2 × 128 × 2 × 2 B | 6,144 [computed] | f16 | 6,144 | 0.19 GiB | 0.75 GiB | Mamba state not computed; 0.1 GiB assumed (a guess) |
| MiniCPM5-15B-A2.5B | 28 of 28 (assumed: the config names no sliding or linear layers) | 28 × 2 × 128 × 2 × 2 B | 28,672 [computed] | llama.cpp q8_0 | ~15,360 [computed] | 0.47 GiB | 1.88 GiB | – |

¹ Basalt's measured cache ceiling at 576K tokens: int8 6.7 GiB, nvfp4 4.1 GiB ([repo] LANDSCAPE, `--kv` row), i.e.
~12,200 and ~7,500 B/token. Quantized formats keep their scales, so they cost a little more than half or a quarter of 16-bit.

#### Inputs per pack (GiB)

| Model | Pack | Engine | Card-only part g | Routed experts e | RAM-only part | Engine host RAM | Cache bytes/token | Fixed state |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Qwen4-35B-A3B | Basalt NVFP4 | Basalt, --ple-io ram | 5.20 | 16.88 | 11.53 | 5.0 | 12200 | 0.06 |
| Qwen4-35B-A3B | Basalt STQ 4.0 | Basalt, --ple-io ram | 5.20 | 15.15 | 11.53 | 5.0 | 12200 | 0.06 |
| Qwen4-35B-A3B | Basalt STQ 3.0 | Basalt, --ple-io ram | 5.20 | 11.40 | 11.53 | 5.0 | 12200 | 0.06 |
| Qwen4-35B-A3B | Basalt STQ 2.5 | Basalt, --ple-io ram | 5.20 | 9.52 | 11.53 | 5.0 | 12200 | 0.06 |
| Qwen4-35B-A3B | Basalt STQ 2.0 | Basalt, --ple-io ram | 5.20 | 7.65 | 11.53 | 5.0 | 12200 | 0.06 |
| Qwen4-35B-A3B | Basalt MXFP8 | Basalt, --ple-io ram | 6.20 | 30.90 | 21.07 | 5.0 | 12200 | 0.06 |
| Qwen4-35B-A3B | GSQ-RCO IQ3_XXS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | 3.50 | 11.97 | 10.73 | 0.5 | 12200 | 0.06 |
| Qwen4-35B-A3B | Unsloth UD-IQ2_M + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | 3.50 | 11.55 | 10.73 | 0.5 | 12200 | 0.06 |
| Qwen4-35B-A3B | Unsloth UD-IQ4_XS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | 3.50 | 16.61 | 10.73 | 0.5 | 12200 | 0.06 |
| Qwen4-35B-A3B | Strata Compact-v3 + n-gram IQ4_NL | Strata (n-gram residency not verified) | 3.50 | 11.71 | 10.73 | 0.5 | 12200 | 0.06 |
| Qwen4-35B-A3B | EXL3 2.17bpw_ng8 | ExLlamaV3 1.7.5 | 3.00 | 7.86 | 20.27 | 0.5 | 12200 | 0.06 |
| Inkling-2-Mini | Basalt NVFP4-MX8 | Basalt | 3.08 | 14.71 | 0.86 | 5.0 | 10240 | 0.08 |
| Inkling-2-Mini | GSQ-RCO IQ3_XXS | llama.cpp | 2.60 | 8.28 | 0.00 | 0.5 | 17408 | 0.08 |
| Inkling-2-Mini | Strata SQ-10 | Strata | 2.60 | 8.15 | 0.00 | 0.5 | 17408 | 0.08 |
| Inkling-2-Mini | Strata SQ-15 | Strata | 2.60 | 11.76 | 0.00 | 0.5 | 17408 | 0.08 |
| Inkling-2-Mini | Unsloth UD-Q4_K_XL | llama.cpp | 2.60 | 14.82 | 0.00 | 0.5 | 17408 | 0.08 |
| Muse-Glimmer-1.5-30B | Basalt NVFP4 | Basalt | 17.94 | all on card (dense) | 1.61 | 5.0 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.5 | Basalt main >=386cf02 | 15.27 | all on card (dense) | 1.61 | 5.0 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.0 | Basalt main >=386cf02 | 13.81 | all on card (dense) | 1.61 | 5.0 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.0 --spec 0 | Basalt main >=386cf02 | 12.07 | all on card (dense) | 1.61 | 5.0 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Basalt STQ 2.5 | Basalt main >=386cf02 | 12.34 | all on card (dense) | 1.61 | 5.0 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Unsloth UD-Q4_K_XL | llama.cpp | 15.61 | all on card (dense) | 0.00 | 0.5 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ3_XXS | llama.cpp | 13.22 | all on card (dense) | 0.00 | 0.5 | 7066 | 0.15 |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ2_XXS | llama.cpp | 11.00 | all on card (dense) | 0.00 | 0.5 | 7066 | 0.15 |
| Mistral-5-Nano-95B-A7B | Basalt MXFP4 | Basalt | 7.50 | 46.55 | 2.60 | 5.0 | 6400 | 0.20 |
| Mistral-5-Nano-95B-A7B | Unsloth UD-IQ2_XXS | llama.cpp | 6.00 | 19.92 | 0.00 | 0.5 | 6400 | 0.20 |
| Mistral-5-Nano-95B-A7B | Strata Compact | Strata | 6.00 | 30.53 | 0.00 | 0.5 | 6400 | 0.20 |
| Nemotron-Cascade-3-30B-A3B | mradermacher IQ4_XS | llama.cpp | 3.50 | 14.46 | 0.00 | 0.5 | 6144 | 0.10 |
| MiniCPM5-15B-A2.5B | openbmb Q4_K_M | llama.cpp | 2.00 | 7.49 | 0.00 | 0.5 | 15360 | 0.00 |

Where these come from: Qwen4 Basalt g = 4.5 GiB "fixed non-expert VRAM overhead with DFlash 2" (Basalt's Qwen4 guide) +
0.7 GiB Basalt's Windows VRAM reserve [repo]; expert sizes from Basalt's Qwen4 precision page (NVFP4 16.88 GiB, STQ
15.15 / 11.40 / 9.52 / 7.65 GiB); the n-gram table 10.73 GiB (Basalt's guide; the Unsloth/Strata IQ4_NL file is 11.52 GB);
MXFP8 experts 30.9 GiB and its Q8_0 table 20.27 GiB [computed from 32.2B expert parameters × 8.25 bits, and the 21.76 GB
Q8_0 file]; Basalt host 3.0 GiB [computed from repo: 12-14 GiB process RAM minus a ~8.4-9.3 GiB RAM copy] + 2.0 GiB RAM
guard [repo]. GGUF packs: the file size minus ~2.5 GiB (Qwen4, Nemotron), ~1.6 (Inkling), ~1.0 (MiniCPM5), ~5.0 (Mistral)
of non-expert weights kept on the card [computed from parameter counts; rough], plus 1.0 GiB of CUDA context and compute
buffers and 0.5 GiB host RAM (guesses). Inkling Basalt: dense 1.10 + drafter 0.48 + spare 1.0 GiB (Basalt's Inkling guide)
+ 0.5 workspace (guess); experts 14.71 GiB; embedding 0.86 GiB in pinned RAM. Muse Basalt: text weights from the STQ table
(NVFP4 14.6 GiB, STQ 3.5 / 3.0 / 2.5: 11.93 / 10.47 / 9.00 GiB), DFlash 2 drafter 1.74, CUDA workspace ~0.9, vision tower
1.61 GiB in pinned RAM (florian862-art's STQ card). Mistral 5 Nano Basalt: 55.15 GiB pack (Basalt's guide), ~6 GiB of
projections on the card and the BF16 embedding (~1.6 GiB) in RAM [computed, rough].

**Read the verdicts as computed, not measured.** Rows within ~2 GiB of a budget are only a reason to measure. Basalt
also pins its RAM experts only under the GPU's DXGI non-local budget ([repo] AGENTS.md, ~12 GiB here); a fit that needs
more pinned RAM than that still runs, unpinned and 4.5-8.5% slower.

### Results

#### 3080-16: VRAM budget 8.0 GiB, RAM budget 5.7 GiB

| Model | Pack | Engine | 32K: card / RAM split | 32K: RAM need | 32K verdict | 128K: RAM need | 128K verdict |
|---|---|---|---|---:|---|---:|---|
| Qwen4-35B-A3B | GSQ-RCO IQ3_XXS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 12.0: 4.1 card / 7.9 RAM | 19.1 | REJECT (SSD) | 20.2 | REJECT (SSD) |
| Qwen4-35B-A3B | Unsloth UD-IQ2_M + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 11.6: 4.1 card / 7.5 RAM | 18.7 | REJECT (SSD) | 19.8 | REJECT (SSD) |
| Qwen4-35B-A3B | Unsloth UD-IQ4_XS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 16.6: 4.1 card / 12.5 RAM | 23.8 | REJECT (SSD) | 24.9 | REJECT (SSD) |
| Qwen4-35B-A3B | Strata Compact-v3 + n-gram IQ4_NL | Strata (n-gram residency not verified) | experts 11.7: 4.1 card / 7.6 RAM | 18.9 | REJECT (SSD) | 20.0 | REJECT (SSD) |
| Qwen4-35B-A3B | EXL3 2.17bpw_ng8 | ExLlamaV3 1.7.5 | experts 7.9: 4.6 card / 3.3 RAM | 24.1 | REJECT (SSD) | 25.2 | REJECT (SSD) |
| Inkling-2-Mini | GSQ-RCO IQ3_XXS | llama.cpp | experts 8.3: 4.8 card / 3.5 RAM | 4.0 | fits in VRAM+RAM | 5.6 | fits in VRAM+RAM |
| Inkling-2-Mini | Strata SQ-10 | Strata | experts 8.2: 4.8 card / 3.4 RAM | 3.9 | fits in VRAM+RAM | 5.5 | fits in VRAM+RAM |
| Inkling-2-Mini | Strata SQ-15 | Strata | experts 11.8: 4.8 card / 7.0 RAM | 7.5 | REJECT (SSD) | 9.1 | REJECT (SSD) |
| Inkling-2-Mini | Unsloth UD-Q4_K_XL | llama.cpp | experts 14.8: 4.8 card / 10.0 RAM | 10.5 | REJECT (SSD) | 12.1 | REJECT (SSD) |
| Muse-Glimmer-1.5-30B | Unsloth UD-Q4_K_XL | llama.cpp | 8.0 GiB layers to RAM | 8.5 | REJECT (SSD) | 9.1 | REJECT (SSD) |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ3_XXS | llama.cpp | 5.6 GiB layers to RAM | 6.1 | REJECT (SSD) | 6.7 | REJECT (SSD) |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ2_XXS | llama.cpp | 3.4 GiB layers to RAM | 3.9 | VRAM+RAM, dense layers on CPU (slow) | 4.5 | VRAM+RAM, dense layers on CPU (slow) |
| Mistral-5-Nano-95B-A7B | Unsloth UD-IQ2_XXS | llama.cpp | experts 19.9: 1.6 card / 18.3 RAM | 18.8 | REJECT (SSD) | 19.4 | REJECT (SSD) |
| Mistral-5-Nano-95B-A7B | Strata Compact | Strata | experts 30.5: 1.6 card / 28.9 RAM | 29.4 | REJECT (SSD) | 30.0 | REJECT (SSD) |
| Nemotron-Cascade-3-30B-A3B | mradermacher IQ4_XS | llama.cpp | experts 14.5: 4.2 card / 10.2 RAM | 10.7 | REJECT (SSD) | 11.3 | REJECT (SSD) |
| MiniCPM5-15B-A2.5B | openbmb Q4_K_M | llama.cpp | experts 7.5: 5.5 card / 2.0 RAM | 2.5 | fits in VRAM+RAM | 3.9 | fits in VRAM+RAM |

#### 3080-32: VRAM budget 8.0 GiB, RAM budget 21.7 GiB (16.7 with a busy desktop)

| Model | Pack | Engine | 32K: card / RAM split | 32K: RAM need | 32K verdict | 128K: RAM need | 128K verdict | busy desktop (32K / 128K) |
|---|---|---|---|---:|---|---:|---|---|
| Qwen4-35B-A3B | GSQ-RCO IQ3_XXS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 12.0: 4.1 card / 7.9 RAM | 19.1 | fits in VRAM+RAM | 20.2 | fits in VRAM+RAM | SSD / SSD |
| Qwen4-35B-A3B | Unsloth UD-IQ2_M + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 11.6: 4.1 card / 7.5 RAM | 18.7 | fits in VRAM+RAM | 19.8 | fits in VRAM+RAM | SSD / SSD |
| Qwen4-35B-A3B | Unsloth UD-IQ4_XS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 16.6: 4.1 card / 12.5 RAM | 23.8 | REJECT (SSD) | 24.9 | REJECT (SSD) | - / - |
| Qwen4-35B-A3B | Strata Compact-v3 + n-gram IQ4_NL | Strata (n-gram residency not verified) | experts 11.7: 4.1 card / 7.6 RAM | 18.9 | fits in VRAM+RAM | 20.0 | fits in VRAM+RAM | SSD / SSD |
| Qwen4-35B-A3B | EXL3 2.17bpw_ng8 | ExLlamaV3 1.7.5 | experts 7.9: 4.6 card / 3.3 RAM | 24.1 | REJECT (SSD) | 25.2 | REJECT (SSD) | - / - |
| Inkling-2-Mini | GSQ-RCO IQ3_XXS | llama.cpp | experts 8.3: 4.8 card / 3.5 RAM | 4.0 | fits in VRAM+RAM | 5.6 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | Strata SQ-10 | Strata | experts 8.2: 4.8 card / 3.4 RAM | 3.9 | fits in VRAM+RAM | 5.5 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | Strata SQ-15 | Strata | experts 11.8: 4.8 card / 7.0 RAM | 7.5 | fits in VRAM+RAM | 9.1 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | Unsloth UD-Q4_K_XL | llama.cpp | experts 14.8: 4.8 card / 10.0 RAM | 10.5 | fits in VRAM+RAM | 12.1 | fits in VRAM+RAM | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-Q4_K_XL | llama.cpp | 8.0 GiB layers to RAM | 8.5 | VRAM+RAM, dense layers on CPU (slow) | 9.1 | VRAM+RAM, dense layers on CPU (slow) | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ3_XXS | llama.cpp | 5.6 GiB layers to RAM | 6.1 | VRAM+RAM, dense layers on CPU (slow) | 6.7 | VRAM+RAM, dense layers on CPU (slow) | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ2_XXS | llama.cpp | 3.4 GiB layers to RAM | 3.9 | VRAM+RAM, dense layers on CPU (slow) | 4.5 | VRAM+RAM, dense layers on CPU (slow) | ok / ok |
| Mistral-5-Nano-95B-A7B | Unsloth UD-IQ2_XXS | llama.cpp | experts 19.9: 1.6 card / 18.3 RAM | 18.8 | fits in VRAM+RAM | 19.4 | fits in VRAM+RAM | SSD / SSD |
| Mistral-5-Nano-95B-A7B | Strata Compact | Strata | experts 30.5: 1.6 card / 28.9 RAM | 29.4 | REJECT (SSD) | 30.0 | REJECT (SSD) | - / - |
| Nemotron-Cascade-3-30B-A3B | mradermacher IQ4_XS | llama.cpp | experts 14.5: 4.2 card / 10.2 RAM | 10.7 | fits in VRAM+RAM | 11.3 | fits in VRAM+RAM | ok / ok |
| MiniCPM5-15B-A2.5B | openbmb Q4_K_M | llama.cpp | experts 7.5: 5.5 card / 2.0 RAM | 2.5 | fits in VRAM+RAM | 3.9 | fits in VRAM+RAM | ok / ok |

#### 5080-32: VRAM budget 13.4 GiB, RAM budget 21.7 GiB (16.7 with a busy desktop)

| Model | Pack | Engine | 32K: card / RAM split | 32K: RAM need | 32K verdict | 128K: RAM need | 128K verdict | busy desktop (32K / 128K) |
|---|---|---|---|---:|---|---:|---|---|
| Qwen4-35B-A3B | Basalt NVFP4 | Basalt, --ple-io ram | experts 16.9: 7.8 card / 9.1 RAM | 25.6 | REJECT (SSD) | 26.8 | REJECT (SSD) | - / - |
| Qwen4-35B-A3B | Basalt STQ 4.0 | Basalt, --ple-io ram | experts 15.2: 7.8 card / 7.4 RAM | 23.9 | REJECT (SSD) | 25.0 | REJECT (SSD) | - / - |
| Qwen4-35B-A3B | Basalt STQ 3.0 | Basalt, --ple-io ram | experts 11.4: 7.8 card / 3.6 RAM | 20.2 | fits in VRAM+RAM | 21.3 | fits in VRAM+RAM | SSD / SSD |
| Qwen4-35B-A3B | Basalt STQ 2.5 | Basalt, --ple-io ram | experts 9.5: 7.8 card / 1.8 RAM | 18.3 | fits in VRAM+RAM | 19.4 | fits in VRAM+RAM | SSD / SSD |
| Qwen4-35B-A3B | Basalt STQ 2.0 | Basalt, --ple-io ram | experts 7.7: 7.7 card / 0.0 RAM | 16.5 | fits in VRAM+RAM | 17.5 | fits in VRAM+RAM | ok / SSD |
| Qwen4-35B-A3B | Basalt MXFP8 | Basalt, --ple-io ram | experts 30.9: 6.8 card / 24.1 RAM | 50.2 | REJECT (SSD) | 51.3 | REJECT (SSD) | - / - |
| Qwen4-35B-A3B | GSQ-RCO IQ3_XXS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 12.0: 9.5 card / 2.5 RAM | 13.7 | fits in VRAM+RAM | 14.8 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Unsloth UD-IQ2_M + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 11.6: 9.5 card / 2.1 RAM | 13.3 | fits in VRAM+RAM | 14.4 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Unsloth UD-IQ4_XS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 16.6: 9.5 card / 7.1 RAM | 18.4 | fits in VRAM+RAM | 19.5 | fits in VRAM+RAM | SSD / SSD |
| Qwen4-35B-A3B | Strata Compact-v3 + n-gram IQ4_NL | Strata (n-gram residency not verified) | experts 11.7: 9.5 card / 2.2 RAM | 13.5 | fits in VRAM+RAM | 14.6 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | EXL3 2.17bpw_ng8 | ExLlamaV3 1.7.5 | experts 7.9: 7.9 card / 0.0 RAM | 20.8 | fits in VRAM+RAM | 20.8 | fits in VRAM+RAM | SSD / SSD |
| Inkling-2-Mini | Basalt NVFP4-MX8 | Basalt | experts 14.7: 9.9 card / 4.8 RAM | 10.6 | fits in VRAM+RAM | 11.6 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | GSQ-RCO IQ3_XXS | llama.cpp | experts 8.3: 8.3 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Inkling-2-Mini | Strata SQ-10 | Strata | experts 8.2: 8.2 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Inkling-2-Mini | Strata SQ-15 | Strata | experts 11.8: 10.2 card / 1.6 RAM | 2.1 | fits in VRAM+RAM | 3.7 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | Unsloth UD-Q4_K_XL | llama.cpp | experts 14.8: 10.2 card / 4.6 RAM | 5.1 | fits in VRAM+RAM | 6.7 | fits in VRAM+RAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt NVFP4 | Basalt | 17.9+0.37=18.3 > 13.4 | - | REJECT (dense, does not fit card) | - | REJECT (dense, does not fit card) | - / - |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.5 | Basalt main >=386cf02 | 15.3+0.37=15.6 > 13.4 | - | REJECT (dense, does not fit card) | - | REJECT (dense, does not fit card) | - / - |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.0 | Basalt main >=386cf02 | 13.8+0.37=14.2 > 13.4 | - | REJECT (dense, does not fit card) | - | REJECT (dense, does not fit card) | - / - |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.0 --spec 0 | Basalt main >=386cf02 | 12.1+0.37=12.4 of 13.4 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt STQ 2.5 | Basalt main >=386cf02 | 12.3+0.37=12.7 of 13.4 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-Q4_K_XL | llama.cpp | 2.6 GiB layers to RAM | 3.1 | VRAM+RAM, dense layers on CPU (slow) | 3.7 | VRAM+RAM, dense layers on CPU (slow) | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ3_XXS | llama.cpp | 0.2 GiB layers to RAM | 0.7 | VRAM+RAM, dense layers on CPU (slow) | 1.3 | VRAM+RAM, dense layers on CPU (slow) | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ2_XXS | llama.cpp | 11.0+0.37=11.4 of 13.4 | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Mistral-5-Nano-95B-A7B | Basalt MXFP4 | Basalt | experts 46.5: 5.5 card / 41.0 RAM | 48.6 | REJECT (SSD) | 49.2 | REJECT (SSD) | - / - |
| Mistral-5-Nano-95B-A7B | Unsloth UD-IQ2_XXS | llama.cpp | experts 19.9: 7.0 card / 12.9 RAM | 13.4 | fits in VRAM+RAM | 14.0 | fits in VRAM+RAM | ok / ok |
| Mistral-5-Nano-95B-A7B | Strata Compact | Strata | experts 30.5: 7.0 card / 23.5 RAM | 24.0 | REJECT (SSD) | 24.6 | REJECT (SSD) | - / - |
| Nemotron-Cascade-3-30B-A3B | mradermacher IQ4_XS | llama.cpp | experts 14.5: 9.6 card / 4.8 RAM | 5.3 | fits in VRAM+RAM | 5.9 | fits in VRAM+RAM | ok / ok |
| MiniCPM5-15B-A2.5B | openbmb Q4_K_M | llama.cpp | experts 7.5: 7.5 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |

#### 5090-64: VRAM budget 29.8 GiB, RAM budget 53.7 GiB (48.7 with a busy desktop)

| Model | Pack | Engine | 32K: card / RAM split | 32K: RAM need | 32K verdict | 128K: RAM need | 128K verdict | busy desktop (32K / 128K) |
|---|---|---|---|---:|---|---:|---|---|
| Qwen4-35B-A3B | Basalt NVFP4 | Basalt, --ple-io ram | experts 16.9: 16.9 card / 0.0 RAM | 16.5 | fits in VRAM+RAM | 16.5 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Basalt STQ 4.0 | Basalt, --ple-io ram | experts 15.2: 15.2 card / 0.0 RAM | 16.5 | fits in VRAM+RAM | 16.5 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Basalt STQ 3.0 | Basalt, --ple-io ram | experts 11.4: 11.4 card / 0.0 RAM | 16.5 | fits in VRAM+RAM | 16.5 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Basalt STQ 2.5 | Basalt, --ple-io ram | experts 9.5: 9.5 card / 0.0 RAM | 16.5 | fits in VRAM+RAM | 16.5 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Basalt STQ 2.0 | Basalt, --ple-io ram | experts 7.7: 7.7 card / 0.0 RAM | 16.5 | fits in VRAM+RAM | 16.5 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Basalt MXFP8 | Basalt, --ple-io ram | experts 30.9: 23.2 card / 7.7 RAM | 33.8 | fits in VRAM+RAM | 34.9 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | GSQ-RCO IQ3_XXS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 12.0: 12.0 card / 0.0 RAM | 11.2 | fits in VRAM+RAM | 11.2 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Unsloth UD-IQ2_M + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 11.6: 11.6 card / 0.0 RAM | 11.2 | fits in VRAM+RAM | 11.2 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Unsloth UD-IQ4_XS + n-gram IQ4_NL | llama.cpp / Betelgeuse, n-gram loaded (no lazy mode) | experts 16.6: 16.6 card / 0.0 RAM | 11.2 | fits in VRAM+RAM | 11.2 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | Strata Compact-v3 + n-gram IQ4_NL | Strata (n-gram residency not verified) | experts 11.7: 11.7 card / 0.0 RAM | 11.2 | fits in VRAM+RAM | 11.2 | fits in VRAM+RAM | ok / ok |
| Qwen4-35B-A3B | EXL3 2.17bpw_ng8 | ExLlamaV3 1.7.5 | experts 7.9: 7.9 card / 0.0 RAM | 20.8 | fits in VRAM+RAM | 20.8 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | Basalt NVFP4-MX8 | Basalt | experts 14.7: 14.7 card / 0.0 RAM | 5.9 | fits in VRAM+RAM | 5.9 | fits in VRAM+RAM | ok / ok |
| Inkling-2-Mini | GSQ-RCO IQ3_XXS | llama.cpp | experts 8.3: 8.3 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Inkling-2-Mini | Strata SQ-10 | Strata | experts 8.2: 8.2 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Inkling-2-Mini | Strata SQ-15 | Strata | experts 11.8: 11.8 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Inkling-2-Mini | Unsloth UD-Q4_K_XL | llama.cpp | experts 14.8: 14.8 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt NVFP4 | Basalt | 17.9+0.37=18.3 of 29.8 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.5 | Basalt main >=386cf02 | 15.3+0.37=15.6 of 29.8 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.0 | Basalt main >=386cf02 | 13.8+0.37=14.2 of 29.8 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt STQ 3.0 --spec 0 | Basalt main >=386cf02 | 12.1+0.37=12.4 of 29.8 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Basalt STQ 2.5 | Basalt main >=386cf02 | 12.3+0.37=12.7 of 29.8 | 6.6 | fits in VRAM | 6.6 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-Q4_K_XL | llama.cpp | 15.6+0.37=16.0 of 29.8 | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ3_XXS | llama.cpp | 13.2+0.37=13.6 of 29.8 | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Muse-Glimmer-1.5-30B | Unsloth UD-IQ2_XXS | llama.cpp | 11.0+0.37=11.4 of 29.8 | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Mistral-5-Nano-95B-A7B | Basalt MXFP4 | Basalt | experts 46.5: 21.9 card / 24.6 RAM | 32.2 | fits in VRAM+RAM | 32.8 | fits in VRAM+RAM | ok / ok |
| Mistral-5-Nano-95B-A7B | Unsloth UD-IQ2_XXS | llama.cpp | experts 19.9: 19.9 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| Mistral-5-Nano-95B-A7B | Strata Compact | Strata | experts 30.5: 23.4 card / 7.1 RAM | 7.6 | fits in VRAM+RAM | 8.2 | fits in VRAM+RAM | ok / ok |
| Nemotron-Cascade-3-30B-A3B | mradermacher IQ4_XS | llama.cpp | experts 14.5: 14.5 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |
| MiniCPM5-15B-A2.5B | openbmb Q4_K_M | llama.cpp | experts 7.5: 7.5 card / 0.0 RAM | 0.5 | fits in VRAM | 0.5 | fits in VRAM | ok / ok |

## Best picks per machine (quality first, then speed)

Quality here is the Artificial Analysis Intelligence Index v5.1 ("AA", reasoning at the model's highest effort, read
from artificialanalysis.ai on 2026-12-21), the one suite with numbers for most of these models. It measures the full-precision
models; the packs lose some of that (Basalt's KLD / top-1 columns in the per-model notes). Speeds are the sources'
own (conditions named); "expected" marks this report's guesses. A setup expected under ~15 write tok/s is listed but
not ranked: that floor is this report's choice, not the user's.

### RTX 5090 32 GB + 64 GB

| Rank | Model, pack, engine | AA v5.1 | Fit (128K) | Published speed (RTX 5090, 400 W) |
|---|---|---:|---|---|
| 1 | Mistral 5 Nano Preview, Basalt MXFP4 pack (59.21 GB) | 33 | VRAM+RAM: ~21 GiB experts on the card, ~25 GiB in RAM; RAM need 32.8 of 53.7 | write 283 conversation / 447 structured / 268 prose (MTP); read 11,620 at 16K, 11,956 at 64K (Basalt's Mistral 5 guide) |
| 2 | Muse Glimmer 1.5 30B, Basalt NVFP4 (19.31 GB) or STQ 3.5 (16.45 GB, lower KLD) | 31 | fits in VRAM (vision tower in RAM) | write 292 / 999 / 199 with DFlash 2, 90 plain; read 10,268 at 16K, 5,295 at 128K (Basalt v0.10.0 notes) |
| 3 | Qwen4-35B-A3B, Basalt NVFP4 (34.38 GB) + `--ple-io ram` | 24 | every expert on the card, the n-gram table in RAM; RAM need 16.5 | write 494 / 1,157 / 407 (int8 KV); read 29.6K at 128K, 23.2K at 500K (Basalt's Qwen4 guide) |

For the user's ~135K-token prompts, rank 3 reads ~5.6× faster than rank 2 and has 1M context with measured recall
([repo] 135K exact). If reading time matters more than the 7-point index gap, Qwen4 stays the daily model on a 5090.
Qwen4's MXFP8 pack (61.87 GB; KLD 0.0390 against NVFP4's 0.0721) also fits there in VRAM+RAM (RAM need 34.9).

### RTX 5080 16 GB + 32 GB, driving the desktop (this PC)

| Rank | Model, pack, engine | AA v5.1 | Fit | Published or expected speed |
|---|---|---:|---|---|
| 1 | Muse Glimmer 1.5 30B, Basalt STQ 3.00 with `--spec 0` (14.88 GB), or STQ 2.50 with DFlash 2 (13.31 GB); needs Basalt main ≥ 386cf02 | 31 | fits in VRAM: 12.4 / 12.7 GiB of 13.4 at 32K, 13.1 / 13.4 at 128K (tight) | RTX 5070 Ti 16 GB, Linux, headless, 250 W, STQ 3.00: write 60 plain; 159 / 573 / 121 with DFlash 2; read 2,419 at 16K (florian862-art's card). This 5080 has ~7% more bandwidth (960 against 896 GB/s); expected similar. A 135K prompt: expected over a minute to read (guess). |
| 2 | Qwen4-35B-A3B, Basalt STQ 3.000 (28.51 GB) or 2.500 (26.50 GB) + `--ple-io ram` | 24 | VRAM+RAM: RAM need 20.2 / 18.3 GiB at 32K against 21.7; **fails with a busy desktop (16.7)** | Not measured with the table in RAM. [repo] STQ 3.0 (older v2 pack) wrote 200 / 249 / 405 / 559 prose / code / JSON / edit with the table on the SSD. Reading: expected near the NVFP4 pack's 13-20K tok/s (guess). |
| 2b | Qwen4-35B-A3B, GSQ-RCO IQ3_XXS (15.54 GB) + the IQ4_NL n-gram file already on disk, llama.cpp / Betelgeuse without lazy mode | 24 | VRAM+RAM: RAM need 13.7 / 14.8 GiB; fits even with a busy desktop | [repo] Betelgeuse with UD-IQ4_XS: write 137 code / 156 agent; read 5,312 at 23,400 tokens. Quality: "99.6% of base" is a post, not checked. |
| 3 | Inkling-2-Mini, Basalt NVFP4-MX8 (19.61 GB) | 19 | VRAM+RAM: RAM need 10.6 / 11.6 GiB; comfortable | RTX 5090, every expert on the card: write 338 / 613 / 287 (DSpark), read 14,100 / 12,200 / 8,900 at 2K / 32K / 128K (jesdga's pack card). On this card ~1/3 of experts in RAM: expected lower. |
| watch | Mistral 5 Nano, Unsloth UD-IQ2_XXS GGUF (26.76 GB), llama.cpp | 33 (full precision) | VRAM+RAM: RAM need 13.4 / 14.0 GiB | A 2-bit quant of a 95B MoE: quality not published. Worth one accuracy run after the three above. |

### RTX 3080 10 GB + 32 GB

| Rank | Model, pack, engine | AA v5.1 | Fit | Speed |
|---|---|---:|---|---|
| 1 | Qwen4-35B-A3B, GSQ-RCO IQ3_XXS (15.54 GB) + n-gram IQ4_NL (11.52 GB), llama.cpp / Betelgeuse, table loaded | 24 | VRAM+RAM: RAM need 19.1 / 20.2 GiB of 21.7; **fails with a busy desktop** | Betelgeuse's own RTX 3060 12 GB figure: 69 write tok/s plain, 195 peak with DFlash 2 ([repo] STACKS). A 3080 has 2.1× a 3060's bandwidth but 2 GB less VRAM: expected similar (guess). |
| 1b | Same model, Unsloth UD-IQ2_M (15.09 GB) + n-gram | 24 | RAM need 18.7 / 19.8 | same class |
| 2 | Nemotron-Labs-Cascade-3-30B-A3B, IQ4_XS (18.21 GB), llama.cpp | no AA index | VRAM+RAM: RAM need 10.7 / 11.3; fits a busy desktop | not found |
| 3 | Inkling-2-Mini, Unsloth UD-Q4_K_XL (17.63 GB) or Strata SQ-15 (14.35 GB) | 19 | VRAM+RAM: RAM need 10.5 / 12.1 (UD-Q4_K_XL); fits a busy desktop | not found for a 3080 |
| below floor | Muse Glimmer 1.5, Unsloth UD-IQ3_XXS (13.12 GB) | 31 | VRAM+RAM, 5.6 GiB of dense layers on the CPU | expected under 15 write tok/s (guess: ~5.6 GiB read from DDR per token) |

Nemotron Cascade 3 has no AA index; NVIDIA's own table puts it near Qwen4 on agentic coding (DeepSWE 55.4 against
61.8, Terminal Bench 4.1 18.5 against 21.2, NL2Repo 55.6 against 51.7) and ahead of Inkling 2 Mini, so it is ranked
second on those vendor numbers.

### RTX 3080 10 GB + 16 GB

| Rank | Model, pack, engine | AA v5.1 | Fit | Speed |
|---|---|---:|---|---|
| 1 | Inkling-2-Mini, GSQ-RCO IQ3_XXS (10.61 GB) or Strata SQ-10 (10.47 GB) | 19 | VRAM+RAM: RAM need 4.0 / 5.6 GiB of 5.7 (128K is at the edge) | not found |
| 2 | MiniCPM5-15B-A2.5B, openbmb Q4_K_M (9.12 GB), llama.cpp | no AA index | VRAM+RAM: RAM need 2.5 / 3.9 | not found |
| below floor | Muse Glimmer 1.5, Unsloth UD-IQ2_XXS (10.74 GB) | 31 (full precision) | VRAM+RAM, 3.4 GiB of layers on the CPU | expected ~10-15 write tok/s (guess) |
| impossible | Qwen4-35B-A3B, any pack | 24 | the n-gram table alone (10.73 GiB) exceeds the 5.7 GiB RAM budget, and the card cannot hold it either | – |

## What to download and benchmark on the 5080 first

C: had **125 GiB (134 GB) free** at 2026-12-21 (`df -h`, read-only), matching the brief's ~135 GB. AGENTS.md notes the page file can grow by
up to ~40 GB during a Basalt start, so this plan stays under ~90 GB. The 35B NVFP4 pack and the GGUF n-gram shard stay.

| Order | What | Download | Why |
|---|---|---:|---|
| 0 | The NVFP4 pack already on disk, started with `--ple-io ram` instead of `direct` | 0 GB | Measures the rule directly: where Basalt places experts with the table in RAM (`[server] ram floor ... experts on SSD`, `loaded ... ram=`). The computed answer is "experts on the SSD"; one start confirms or refutes it. |
| 1 | Basalt main ≥ `386cf02` (`scripts/build_basalt.py`), then `florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt` @ `d5770e49`: `…-STQ-3.00bpw-Attn3.50.basalt` and `…-STQ-2.50bpw-Attn3.00.basalt` | 14.88 + 13.31 = 28.2 GB | The best-scoring model that fits this card entirely. Measure reading at 32K and 135K first: that is its weak side. v0.10.0 (released 2026-12-19) does not read dense STQ packs; the pack card requires main from `386cf02` (2026-12-20). |
| 2 | `florian862-art/Qwen4-35B-A3B-STQ-Basalt` @ `91bb6f10`: `…-STQ-3.000bpw-16GB.basalt` (v3) | 28.51 GB | Qwen4 under the rule: experts mostly on the card, table in RAM. The v3 file differs from the pinned one (SHA-256 `14b16ffb…` against `68764eee…` in `config/pins.json`), which was deleted on 2026-12-13 anyway. |
| 3 | `jesdga/Inkling-2-Mini-Basalt` @ `98f097d0`: `Inkling-2-Mini-NVFP4-MX8.basalt` | 19.61 GB | The comfortable fit (RAM need ~11 GiB); a lower index but long context with small cache and high KLD fidelity (0.00297). |
| total | | **76.3 GB** | leaves ~58 GB free |
| later | Qwen4 GSQ-RCO IQ3_XXS (15.54 GB, reuses the n-gram file on disk); Mistral 5 Nano UD-IQ2_XXS (26.76 GB) | 42.3 GB | Together with steps 1-3 they would leave ~15 GB, under the page file's ~40 GB of growth: only after deleting something from steps 1-3 (the user's call). |

## Per-model notes

### Qwen4-35B-A3B (the current model)

- 35B total, 3B active, **plus a 20B n-gram embedding and a 2B MTP head** (Qwen's card); 40 layers (30 Gated DeltaNet,
  10 Qwen Sparse Attention with an indexer, 2 KV heads × 256); 256 experts, 8 routed + 1 shared; context 1,048,576;
  Apache-2.0. Repo `Qwen/Qwen4-35B-A3B` @ `c93e56b8` (BF16 113.68 GB), `Qwen/Qwen4-35B-A3B-FP8`.
- Accuracy: AA v5.1 **24** (xhigh), 14 with reasoning off (artificialanalysis.ai). Qwen's own chart (scores cited from
  AA, Mercor and Qwen's Work360): DeepSWE v1.1 61.8, Terminal Bench 4.1 21.2, FrontierCode-AA 2.0 16.1, NL2Repo 51.7,
  APEX-Agents 59.0, AA-Briefcase 1486, AutomationBench-AA 57.9, GPQA 86.9; Qwen3.8-27B, Qwen3.8-Flash-Next and
  Inkling 2 Mini on the same chart.
- **Other Qwen4 sizes: none found.** Qwen's Hugging Face organisation lists only Qwen4-35B-A3B and its FP8 copy on
  2026-12-21. The card says "the Qwen4 open model series is now on its way"; Qwen4-Max is API-only. The nearest relatives
  are Qwen3.8-27B (dense) and Qwen3.8-Flash-Next (125B + 51B n-gram, Qwen4 architecture), below.
- Packs (repo @ revision: file, size):
  - Basalt, `jesdga/Qwen4-35B-A3B-Basalt` @ `e986e975` (pinned `fde27ca9`; the NVFP4 file's SHA-256 is unchanged,
    `09bc931b…`): `Qwen4-35B-A3B-NVFP4.basalt` 34.38 GB (KLD 0.0721, top-1 93.71%), `Qwen4-35B-A3B-MXFP8.basalt` 61.87 GB
    (KLD 0.0390, Basalt's suite).
  - Basalt STQ v3, `florian862-art/Qwen4-35B-A3B-STQ-Basalt` @ `91bb6f10`: 4.000 bpw 32.54 GB (KLD 0.0628, 94.03%), 3.000
    28.51 GB (0.1117, 91.95%), 2.750 27.50 GB (0.1334, 91.14%), 2.500 26.50 GB (0.1656, 90.15%), 2.000 24.48 GB (0.2624,
    87.32%) (Basalt's Qwen4 precision page, 417-conversation suite). Every STQ file carries the same IQ4_NL table.
  - NVIDIA `nvidia/Qwen4-35B-A3B-NVFP4` @ `00b1f612`: 46.88 GB of safetensors for vLLM/SGLang-class servers; no
    Windows engine here runs it. Basalt converts RadixArk's NVFP4 checkpoint and Qwen's FP8 with `convert.py --checkpoint`.
  - Strata, `strata-engine/Qwen4-35B-A3B-Strata` @ `7075570a`: Compact 11.49 GB, Compact-v3 15.26, Balanced 22.64,
    Balanced-v3 24.87, Ultra 28.08; n-gram `PLE-Q4.gguf` 11.52 GB / `PLE-Q8_0.gguf` 21.76; MTP 0.38; vision 0.89.
  - GGUF, `unsloth/Qwen4-35B-A3B-GGUF` @ `3260a77d` (as pinned): every quant is shard 1 + an n-gram shard 2 (11.52 GB
    IQ4_NL up to Q4_K_XL; 15.36 GB Q5_1 for Q5; 21.76 GB Q8_0 for Q6/Q8). Shard 1 sizes: UD-IQ1_S 9.75, IQ1_M 10.83,
    IQ2_XXS 11.88, IQ2_XS 12.95, IQ2_S 14.02, IQ2_M 15.09, Q2_K_XL 16.16, IQ3_XXS 17.21, IQ3_S 18.29, Q3_K_XL 19.36,
    IQ4_XS 20.52, IQ4_NL 21.58, Q4_K_S 22.66, Q4_K_M 23.66, Q4_K_XL 24.72, Q5_K_S 25.90, Q5_K_M 27.02, Q5_K_XL 27.84, Q6_K
    29.19, Q6_K_XL 30.45, Q8_0 38.23, Q8_K_XL 40.53 GB. Also `engram/` copies of the table and `MTP/` heads.
  - GGUF, `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` @ `38e9fe26`: IQ2_S 13.39, Q2_K_XL 14.46, Q3_K_XXS 14.46, IQ3_XXS 15.54
    (SHA-256 `6c9edd5e…`), IQ3_S 16.61, Q3_K 16.61, Q3_K_XL 18.77, Q4_K_S 20.92 GB; n-gram BF16 40.96 / Q8_0 21.76 GB
    only (the Unsloth IQ4_NL table loads with `--ple`, [repo] STACKS).
  - EXL3, `turboderp/Qwen4-35B-A3B-exl3`, one branch per size (the n-gram table at 8 bits inside every branch):
    2.17 bpw 32.35 GB (`0fcc8bf5`), 2.65 34.43, 3.17 36.73, 3.65 38.80, 4.17 41.10, 5.13 45.29, 6.08 49.45 GB.
    ExLlamaV3 keeps the table in system RAM (default on Windows since 1.7.3), so every EXL3 branch needs ~20.3 GiB of RAM
    for it alone.
- The table is the cost under the rule: the smallest published copy is IQ4_NL, 11.52 GB (10.73 GiB). No smaller copy
  was found.

### Muse Glimmer 1.5 30B (Meta, 2026-12-10)

- Dense, 29.6B parameters including a ~1.8B vision encoder; 52 layers, 13 global + 39 sliding-window (2,048) with 2 KV
  heads × 128; context 1M+; knowledge cutoff 2026-02-28; Apache-2.0 plus Meta's usage policy (Meta's card).
  `meta-models/Muse-Glimmer-1.5-30B` @ `4bc2b405` (59.55 GB BF16).
- Accuracy: AA v5.1 **31** (xhigh) (artificialanalysis.ai). Meta's own table (AA Intelligence Index v5.0.2): Muse
  Glimmer 1.5 34, Qwen4-35B-A3B 25, Qwen3.8-27B 20, Inkling 2 Mini 20, Muse Glimmer 1.0 6; DeepSWE v1.1 74.1 against
  Qwen4's 63.0; Terminal-Bench 4.1 34.9 against 21.2. Output tokens per AA task 66.2K against Qwen4's 205.1K (it thinks
  less, which also shortens answers on a slow card).
- Packs:
  - Basalt, `jesdga/Muse-Glimmer-1.5-Basalt` @ `cc9927ff`: `Muse-Glimmer-1.5-30B-NVFP4.basalt` 19.31 GB (17.98 GiB;
    Meta's NVFP4 bits unchanged; KLD 0.0493, top-1 93.09% against BF16 on Basalt's suite v2; SHA-256 `81e22de2…`). Needs
    Basalt ≥ 0.10.0.
  - Basalt STQ, `florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt` @ `d5770e49`, needs Basalt main ≥ `386cf02`:
    3.50 bpw 16.45 GB (KLD 0.0353, 94.27%: better than NVFP4), 3.00 14.88 GB (0.0638, 92.43%; SHA-256 `5331df43…`),
    2.50 13.31 GB (0.1201, 89.61%; `fcd33cf4…`), 2.00 11.74 GB (0.2489, 84.90%) (Basalt's Muse precision page).
  - Meta: `-NVFP4` @ `10be8b0a` 17.40 GB, `-INT4` @ `a40eef96` 16.05 GB (INT4 weights / INT8 activations, for
    pre-Blackwell cards), `-GGUF` @ `916bf4e6` `INT4-Q4_K` 15.69 GB + DFlash drafter 1.88 GB.
  - GGUF, `unsloth/Muse-Glimmer-1.5-30B-GGUF` @ `3fd47b68`: UD-IQ2_XXS 10.74, IQ2_XS 11.51, IQ2_M 12.25, Q2_K_XL 12.44,
    IQ3_XXS 13.12, IQ3_M 13.35, Q3_K_XL 14.12, IQ4_XS 15.68, Q4_K_XL 15.69, NVFP4 16.36, Q5_K_M 19.19, Q5_K_L 19.77,
    Q5_K_XL 21.78, Q6_K_XL 26.25, Q8_0 29.61 GB; DFlash drafter 1.88 GB (Q4_K_M).
  - EXL3 (community; ExLlamaV3 has run `MuseGlimmerForConditionalGeneration` since 1.4.2): `Honkware/Muse-Glimmer-1.5-30B-exl3-3.0bpw`
    14.63 GB (also 2.5 / 3.5 / 4.0 / 5.0), `spiritbuun/…-EXL3-KFC-3.35bpw` 17.66 GB incl. mmproj, `aktor-lab/…-EXL3-4.0bpw`.
    ExLlamaV3 offloads MoE experts only, so on a 16 GB card a dense EXL3 must fit the card: 3.0 bpw (13.6 GiB) does not
    fit this 5080's 13.4.

### Mistral 5 Nano Preview (`mistralai/NemoChonk-Nano-95B-A7B-Preview`, 2026-12-16)

- 95.2B total, 6.7B active; 72 sublayers (32 DeltaProduct mixers, 8 sparse-attention layers with an indexer, 28 MoE
  layers of 512 experts, top 10, plus a shared expert); MXFP4 experts as released; context 1M; **Mistral 5 Ecosystem
  Open-Weight License** (a modified MIT with commercial terms) (Mistral's card, Basalt's guide). @ `001e8a39`, 63.29 GB.
- Accuracy: AA v5.1 **33** ("Mistral 5 Nano Max", AA leaderboard; its own model page did not load). Mistral's card (AA
  v5.0.2): 35.6 against Qwen4-35B-A3B 24.7 and Qwen3.8-Flash-Next 28.2. "Preview" release.
- Packs: Basalt `jesdga/Mistral-5-Nano-Basalt` @ `3a568342` `Mistral-5-Nano-Preview-MXFP4.basalt` 59.21 GB (quality not
  measured by Basalt); Strata `strata-engine/NemoChonk-Nano-95B-A7B-Preview-Strata` @ `d0bfcb0c` Compact 38.15 GB, Ultra
  50.70 GB, DMTP drafter 1.08, vision 1.74; GGUF `unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF` @ `230bd636` UD-IQ2_XXS
  26.76, Q2_K_XL 38.33, IQ3_XXS 41.40, Q3_K_XL 49.91, Q4_K_XL 53.38 (2 files), Q8_K_XL 58.02 GB; EXL3
  `turboderp/NemoChonk-Nano-95B-A7B-Preview-exl3` 2.12 bpw 28.39, 2.60 34.13, 3.12 40.59, 3.60 46.33, 4.12 52.79 GB
  (ExLlamaV3 1.7.5 added the architecture on 2026-12-19).
- Basalt's guide: 5090 alone, write 204 plain, 283 / 447 / 268 with MTP; "about 270 of 512 [experts] a layer" cached on
  a 32 GB card; an RTX 5060 Ti alone writes 80 / 143 / 79.

### Inkling 2 Mini (Thinking Machines, 2026-11-17)

- 26.4B total, 3.4B active, **5.4B effective active** (a 12-layer core runs three times: 24 layers, 48 visits); 128
  experts, top 8; 4 full-attention + 20 sliding-window (1,024) layers; context 1M; Apache-2.0; ships as NVFP4/MXFP8
  (`thinkingmachines/Inkling-2-Mini` @ `5703cc20`, 19.53 GB + 0.64 GB MTP).
- Accuracy: AA v5.1 **19**. Its own card (AA v5.0): 20.1, beside Qwen3.8-27B 20.1, Muse Glimmer (1.0) 6.3, Gemma 4 31B
  4.4; SWE-bench Verified (bash only) 79.2%, DeepSWE 48.2%. The card warns of long reasoning loops when debugging code.
- Packs: Basalt `jesdga/Inkling-2-Mini-Basalt` @ `98f097d0` `Inkling-2-Mini-NVFP4-MX8.basalt` 19.61 GB (the release's own
  bits; KLD 0.00297 against the dequantized release; Basalt ≥ 0.5.6). Strata @ `5623ceb4`: SQ-10 10.47, SQ-15 14.35, SQ-20
  19.35, SQv2-20 19.37 GB, vision 0.64. GGUF `unsloth/Inkling-2-Mini-GGUF` @ `8078d149`: UD-IQ1_S 7.76, IQ1_M 8.02,
  IQ2_XXS 8.49, Q2_K_XL 9.14, IQ3_XXS 11.66, Q3_K_XL 13.63, IQ4_XS 15.73, Q4_K_M 16.61, Q4_K_XL 17.63, Q8_K_XL 22.87 GB,
  DSpark drafter 0.50; `ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF` @ `f0da1097`: IQ2_S 8.98, IQ3_XXS 10.61, Q2_K_XL 9.79,
  IQ3_S 11.43 GB. EXL3 `turboderp/Inkling-2-Mini-exl3`: 2.10 bpw 7.87, 2.60 9.45, 3.10 11.12, 3.60 12.68, 4.10 14.35,
  5.10 17.40 GB.

### Nemotron-Labs-Cascade-3-30B-A3B (NVIDIA, 2026-12-18)

- ~30B (31.58B in the checkpoint index), ~3B active; 52 layers (23 Mamba, 23 MoE, 6 attention); 128 experts, top 6 + 1
  shared; config context 1,048,576; **OpenMDW-1.1** licence. `nvidia/Nemotron-Labs-Cascade-3-30B-A3B` @ `69f8b672`, 63.16 GB.
- Accuracy: no AA index found. NVIDIA's table (their runs): SWE Multilingual 73.1, SWE Pro V1 59.4, DeepSWE 55.4 (Qwen4
  61.8), Terminal Bench 4.1 18.5 (Qwen4 21.2), NL2Repo 55.6 (Qwen4 51.7), AIME26 93.8, LiveCodeBench v6 84.2,
  GPQA-Diamond 84.8, HLE 15.4.
- Packs: no Basalt, Strata or EXL3 pack found (ExLlamaV3 lists NemotronH). GGUF `mradermacher/Nemotron-Labs-Cascade-3-30B-A3B-GGUF`
  @ `95640b40`: Q2_K 17.91, Q3_K_S 17.93, IQ4_XS 18.21, Q3_K_M 19.85, Q3_K_L 20.75, Q4_K_S 21.92, Q5_K_S 23.81, Q4_K_M
  24.52, Q5_K_M 26.04, Q6_K 33.51, Q8_0 33.59 GB (even Q2_K is ~18 GB: much of the model stays at high precision).
  Other GGUF repos (Jpluethe, netprojects, Xylolabs, …) not sized.

### MiniCPM5-15B-A2.5B (OpenBMB, 2026-11-18)

- 15B total, 2.5B active; 28 layers, 160 experts top 16 + 1 shared, 2 KV heads × 128; context 524,288; Apache-2.0.
- Accuracy: AA lists it without an index; OpenBMB's benchmark table is an image, not read. **Not found in a comparable suite.**
- Packs: `openbmb/MiniCPM5-15B-A2.5B-GGUF` @ `b88a7997`: Q4_K_M 9.12, Q8_0 15.97, BF16 30.03 GB; DSpark drafter GGUF.
  No Basalt, Strata or EXL3 pack.

### Considered and set aside

| Model | Why | Evidence |
|---|---|---|
| Qwen3.8-27B (dense, 2026-08) | Same size class as Muse Glimmer 1.5 with a lower index (AA v5.0.2: 20 against 34, Meta's card; AA v5.1 shows no score) and a 5× larger cache (64 KiB/token). Basalt pack 21.15 GB (QUASAR NVFP4, KLD 0.0262) fits only a 5090's card. | Basalt guide; Meta's card |
| Qwen3.8-Flash-Next (125B + 51B n-gram, 2026-08) | Smallest Basalt pack UD-IQ1_S 70.41 GB; only a 5090 + 64 GB could hold it, at 1-2 bits. AA v5.0.2 28.2 at full precision (Mistral's card), below Mistral 5 Nano's native-precision pack. Licence `qwen-community-1.0`. | `jesdga/Qwen3.8-Flash-Next-Basalt` |
| DeepSeek-V4.1-Flash-1214 (AA v5.1: 38, the top open model listed) | Smallest pack 259.96 GB (Basalt UD-IQ1_M): more than any of the three machines' VRAM + RAM. | `jesdga/DeepSeek-V4.1-Flash-1214-Basalt` |
| GLM-5.3-Flash (320B, 18B active; AA 26), Hy4-flash (Basalt NVFP4 158.75 GB), Inkling 2 Small (594B), Kimi K3.1 Pro, Mistral Large 4 | Too large for 64 GB + 32 GB. | HF listings |
| Gemma 4 31B / 26B-A4B / 12B (2026-03) | A generation older; Gemma 4 31B scores 4.4 on AA v5.0 (Inkling's card). Basalt packs: 12B F8 14.39 GB, 26B-A4B NVFP4-F8 18.43 GB, 31B NVFP4-F8 26.13 GB (`jesdga/Gemma-4-Basalt` @ `7e2073bb`). | Inkling card, Basalt guide |
| Qwen3.6-35B-A3B | Basalt names Qwen4-35B-A3B its successor. | Basalt `models.json` |
| gpt-oss-20b / 120b (2025-08) | Previous generation; AA shows no v5.1 index for them. | AA leaderboard |

## Engine and GPU support

| Engine (newest) | GPUs | Models from this report | Notes |
|---|---|---|---|
| Basalt v0.10.0 (2026-12-19); main `ff8d6333` (2026-12-21) | Blackwell only (sm_120/121) ([repo] STACKS) | 12 architectures, not only Qwen4: Qwen4-35B-A3B, Qwen3.8-Flash-Next, Qwen3.8-27B, Qwen3.6-35B-A3B, DeepSeek-V4.1-Flash, Hy4-flash, Inkling 2 Mini, ERNIE-5.5-Flash, Gemma 4 (26B-A4B, 31B, 12B), GLM-5.3-Flash (no pack), Mistral 5 Nano, Muse Glimmer 1.5 | MoE experts can sit in RAM; dense models must fit the card (`models.json` `expertsInRam`). The repo runs v0.7.3 / v0.8.0. |
| llama.cpp v1.2.0 (2026-12-16) | every CUDA generation in use | Qwen4 (n-gram through `--ple`), Inkling 2, Muse Glimmer 1.5, Mistral 5 Nano, Nemotron-H, MiniCPM5 (all have ggml-org or maker GGUFs; mainline support inferred from those, not built here) | Dense layers can go to the CPU (slow). |
| Betelgeuse v0.10.0 | Windows builds validated on sm_86; sm_120 compile-only ([repo] STACKS) | Qwen4 (and llama.cpp's others) | A 3080 is its home ground. |
| ExLlamaV3 1.7.5 (2026-12-19) | Turing (sm_75) and newer; Windows wheels need `triton-windows` | Qwen4 (1.7.0), Inkling 2 (1.6.8), Muse Glimmer (1.4.2), Mistral 5 Nano (1.7.5), Nemotron-H; not MiniCPM5 | **Now offloads MoE experts to the CPU** ("CPU offloading - Allows large MoE models to run with limited GPU resources") and keeps Qwen4's n-gram table in system RAM (1.7.3). LANDSCAPE still says "no expert offload documented". |
| Strata 0.2.36 (2026-12-20) | NVIDIA RTX 20-50, GTX 10, V100/P40; AMD RDNA 2-4; Intel Arc B | Qwen4, Inkling 2 Mini, Mistral 5 NemoChonk Nano, Qwen3.8-Flash-Next, Hy4-Flash, Ling 3.2 Air, Qwen3.6 | The repo runs 0.2.32. Whether Strata holds the n-gram table in RAM or reads it on demand was not checked. |
| qwen4_fast v0.4.1 | – | Qwen4 only | maps the n-gram table into RAM ([repo]). |

**Does FP4 need Blackwell?** For speed, yes: NVFP4 and MXFP4 run on FP4 tensor cores, which Blackwell has (RTX 5080: 900
FP4 TFLOPS, [repo] LANDSCAPE) and Ampere does not. Meta ships an INT4 / INT8-activation build of Muse Glimmer 1.5 for
pre-Blackwell cards. On a 3080, use K-quant / IQ GGUFs, EXL3 or Strata packs. Whether llama.cpp's NVFP4 GGUF type runs on an
Ampere card, and how fast, was not checked.

## Records in the repo that this contradicts or updates (not edited: research only)

- `scripts/serve.py` and the Betelgeuse preset read Qwen4's n-gram table from the SSD per token (`--ple-io direct`,
  `--lazy-mode on`): against the hard rule.
- LANDSCAPE "ExLlamaV3 1.7.4 … no expert offload documented": ExLlamaV3 offloads MoE experts (README) and caches the n-gram
  table in RAM (1.7.3).
- Basalt is at v0.10.0 (Muse Glimmer 1.5, Mistral 5 Nano work); Strata at 0.2.36; ExLlamaV3 at 1.7.5.
- `config/pins.json` `basalt-stq-3.0` points at a v2 file (`68764eee…`, revision `57c75268`); the repo's current v3 file is
  `14b16ffb…` @ `91bb6f10`. `basalt-nvfp4`'s file is unchanged at the repo's newer revision `e986e975`.
- STACKS says "No small Qwen4 draft model exists"; still true, and no other Qwen4 size exists either.

## Not found

- Any Qwen4 model other than 35B-A3B; a smaller copy of Qwen4's n-gram table than IQ4_NL (11.52 GB).
- AA v5.1 scores for Qwen3.8-27B, Gemma 4, Nemotron-Labs-Cascade-3, MiniCPM5; Mistral 5 Nano's own AA page (404).
- MiniCPM5's benchmark numbers in text; speed figures for Inkling 2 Mini, Nemotron Cascade 3 or MiniCPM5 on a 3080 or 5080.
- Quality numbers for Mistral 5 Nano's 2-bit GGUF, Basalt's Mistral 5 pack, and GSQ-RCO's Qwen4 IQ3_XXS on a common suite.
- How Strata holds Qwen4's n-gram table; the Mamba state size of Nemotron Cascade 3; MiniCPM5's layer types.

## Sources

Hugging Face (model cards, `config.json`, file lists and LFS SHA-256 read through the public API on 2026-12-21):
- https://huggingface.co/Qwen/Qwen4-35B-A3B ; score chart https://qianwen-res.oss-cn-beijing.aliyuncs.com/qwen4-35ba3b/score.png
- https://huggingface.co/Qwen/Qwen3.8-27B , https://huggingface.co/Qwen/Qwen3.8-Flash-Next
- https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B , https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4 , https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4 , https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF
- https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview (card, `params.json`)
- https://huggingface.co/thinkingmachines/Inkling-2-Mini
- https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B , https://huggingface.co/nvidia/Qwen4-35B-A3B-NVFP4
- https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B , https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF
- Basalt packs: https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt , https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt , https://huggingface.co/jesdga/Inkling-2-Mini-Basalt , https://huggingface.co/jesdga/Mistral-5-Nano-Basalt , https://huggingface.co/jesdga/Qwen3.8-27B-Basalt , https://huggingface.co/jesdga/Gemma-4-Basalt , https://huggingface.co/jesdga/Qwen3.8-Flash-Next-Basalt , https://huggingface.co/jesdga/DeepSeek-V4.1-Flash-1214-Basalt , https://huggingface.co/jesdga/Hy4-flash-Basalt , https://huggingface.co/jesdga/Qwen3.6-35B-A3B-Basalt
- STQ packs: https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt , https://huggingface.co/florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt
- Strata packs: https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata , https://huggingface.co/strata-engine/Inkling-2-Mini-Strata , https://huggingface.co/strata-engine/NemoChonk-Nano-95B-A7B-Preview-Strata
- GGUF: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF , https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF , https://huggingface.co/unsloth/Inkling-2-Mini-GGUF , https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF , https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF , https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF , https://huggingface.co/mradermacher/Nemotron-Labs-Cascade-3-30B-A3B-GGUF
- EXL3: https://huggingface.co/turboderp/Qwen4-35B-A3B-exl3 , https://huggingface.co/turboderp/Inkling-2-Mini-exl3 , https://huggingface.co/turboderp/NemoChonk-Nano-95B-A7B-Preview-exl3 , https://huggingface.co/turboderp/Qwen3.8-27B-exl3 , https://huggingface.co/Honkware/Muse-Glimmer-1.5-30B-exl3-3.0bpw , https://huggingface.co/spiritbuun/Muse-Glimmer-1.5-30B-EXL3-KFC-3.35bpw
- Other listings consulted: https://huggingface.co/google/gemma-4-31B-it , https://huggingface.co/zai-org/GLM-5.3-Flash , https://huggingface.co/thinkingmachines/Inkling-2-Small , https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214

GitHub:
- Basalt releases and docs: https://github.com/jesdga95/basalt/releases/tag/v0.10.0 , https://github.com/jesdga95/basalt/blob/main/docs/models/index.md , https://github.com/jesdga95/basalt/blob/main/docs/models/models.json , https://github.com/jesdga95/basalt/blob/main/docs/models/qwen4-35b-a3b.md , https://github.com/jesdga95/basalt/blob/main/docs/precision/qwen4-35b-a3b.md , https://github.com/jesdga95/basalt/blob/main/docs/models/museglimmer.md , https://github.com/jesdga95/basalt/blob/main/docs/precision/museglimmer.md , https://github.com/jesdga95/basalt/blob/main/docs/models/inkling2.md , https://github.com/jesdga95/basalt/blob/main/docs/models/mistral5.md , https://github.com/jesdga95/basalt/blob/main/docs/models/gemma4.md , https://github.com/jesdga95/basalt/blob/main/docs/models/qwen38-27b.md , https://github.com/jesdga95/basalt/pull/3637
- ExLlamaV3: https://github.com/turboderp-org/exllamav3 (README), https://github.com/turboderp-org/exllamav3/releases (1.4.2, 1.6.8, 1.7.0-1.7.5)
- Strata: https://github.com/Niko1221/Strata (README), https://github.com/Niko1221/Strata/releases/tag/v0.2.36
- llama.cpp: https://github.com/ggml-org/llama.cpp/releases (v1.2.0)

Artificial Analysis (read 2026-12-21): https://artificialanalysis.ai/models/qwen4-35b-a3b , https://artificialanalysis.ai/models/muse-glimmer-1-5 , https://artificialanalysis.ai/models/inkling-2-mini , https://artificialanalysis.ai/models/qwen3-8-27b , https://artificialanalysis.ai/models/gemma-4-31b , https://artificialanalysis.ai/leaderboards/models

This repository: `scripts/serve.py` (lines 84-86, 155-170), `docs/TUNING.md` (line 202), `docs/LANDSCAPE.md`, `docs/STACKS.md`,
`docs/BIBLE.md` (B-063), `config/pins.json`, `AGENTS.md`.

## Appendix: the fit calculator

Run with `python -I fit.py` (tables) or `python -I fit.py --inputs` (inputs table). Stdlib only; GiB throughout. It was
run from the agent's scratch folder and is reproduced here in full so the tables can be regenerated.

```python
# Fit calculator for docs/archive/2026-12-21-research-models.md. GiB throughout. Stdlib only.
GiB = 1024**3
K32, K128 = 32768, 131072
# Machines: VRAM budget (card minus display share), RAM budget (installed minus 10 GiB for Windows and apps),
# and a "busy desktop" RAM figure (minus 15) for the 5080 PC as observed.
MACH = {
  "3080-16": dict(v=10.0-2.0, r=15.7-10.0, busy=None, blackwell=False),
  "3080-32": dict(v=10.0-2.0, r=31.7-10.0, busy=31.7-15.0, blackwell=False),
  "5080-32": dict(v=15.9-2.5, r=31.7-10.0, busy=31.7-15.0, blackwell=True),
  "5090-64": dict(v=31.8-2.0, r=63.7-10.0, busy=63.7-15.0, blackwell=True),
}
# Packs: g = VRAM it must hold besides experts (dense, head, drafter, workspace, reserve) in GiB;
# e = offloadable routed experts (GiB); ram = RAM-only parts (n-gram table, pinned embedding/vision);
# host = engine host RAM besides those (GiB); kv = bytes per token in the cache format used; fixed = fixed cache/state GiB;
# dense = True when the engine cannot put experts in RAM (all weights must be on the card), layers = True when
# llama.cpp may spill dense layers to RAM (slow).
P = []
def pack(model, name, engine, g, e, ram, host, kv, fixed=0.0, bw=False, dense=False, layers=False, note=""):
    P.append(dict(model=model, name=name, engine=engine, g=g, e=e, ram=ram, host=host, kv=kv, fixed=fixed, bw=bw,
                  dense=dense, layers=layers, note=note))
GUARD = 2.0   # Basalt's --ram-reserve-mib 2048 RAM guard
LCPP_V, LCPP_H = 1.0, 0.5   # llama.cpp-family CUDA context + compute buffers (guess); host RAM besides mapped weights (guess)
BAS_H = 3.0   # Basalt host RAM besides experts/n-gram/vision: derived from the repo's 12-14 GiB process with ~8.4-9.3 GiB RAM copy
# Qwen4-35B-A3B (n-gram IQ4_NL 10.73 GiB must sit in RAM under the hard rule; vision 0.8 GiB pinned with --vision dynamic)
for nm, e in [("NVFP4", 16.88), ("STQ 4.0", 15.15), ("STQ 3.0", 11.40), ("STQ 2.5", 9.52), ("STQ 2.0", 7.65)]:
    pack("Qwen4-35B-A3B", f"Basalt {nm}", "Basalt, --ple-io ram", 4.5+0.7, e, 10.73+0.8, BAS_H+GUARD, 12200, 0.06, bw=True)
pack("Qwen4-35B-A3B", "Basalt MXFP8", "Basalt, --ple-io ram", 5.5+0.7, 30.9, 20.27+0.8, BAS_H+GUARD, 12200, 0.06, bw=True)
for nm, f, eng in [("GSQ-RCO IQ3_XXS", 14.47, "llama.cpp / Betelgeuse, n-gram loaded (no lazy mode)"),
                   ("Unsloth UD-IQ2_M", 14.05, "llama.cpp / Betelgeuse, n-gram loaded (no lazy mode)"),
                   ("Unsloth UD-IQ4_XS", 19.11, "llama.cpp / Betelgeuse, n-gram loaded (no lazy mode)"),
                   ("Strata Compact-v3", 14.21, "Strata (n-gram residency not verified)")]:
    pack("Qwen4-35B-A3B", nm+" + n-gram IQ4_NL", eng, 2.5+LCPP_V, f-2.5, 10.73, LCPP_H, 12200, 0.06)
pack("Qwen4-35B-A3B", "EXL3 2.17bpw_ng8", "ExLlamaV3 1.7.5", 2.0+LCPP_V, 30.13-20.27-2.0, 20.27, LCPP_H, 12200, 0.06)
# Inkling-2-Mini
pack("Inkling-2-Mini", "Basalt NVFP4-MX8", "Basalt", 1.10+0.48+1.0+0.5, 14.71, 0.86, BAS_H+GUARD, 10*1024, 0.08, bw=True)
pack("Inkling-2-Mini", "GSQ-RCO IQ3_XXS", "llama.cpp", 1.6+LCPP_V, 9.88-1.6, 0.0, LCPP_H, 17*1024, 0.08)
pack("Inkling-2-Mini", "Strata SQ-10", "Strata", 1.6+LCPP_V, 9.75-1.6, 0.0, LCPP_H, 17*1024, 0.08)
pack("Inkling-2-Mini", "Strata SQ-15", "Strata", 1.6+LCPP_V, 13.36-1.6, 0.0, LCPP_H, 17*1024, 0.08)
pack("Inkling-2-Mini", "Unsloth UD-Q4_K_XL", "llama.cpp", 1.6+LCPP_V, 16.42-1.6, 0.0, LCPP_H, 17*1024, 0.08)
# Muse Glimmer 1.5 30B (dense); Basalt workspace 0.9 GiB (STQ card), reserve 0.7, int8 KV 6.9 KiB + 0.15 rings; vision 1.61 RAM
pack("Muse-Glimmer-1.5-30B", "Basalt NVFP4", "Basalt", 14.6+1.74+0.9+0.7, 0, 1.61, BAS_H+GUARD, 6.9*1024, 0.15, bw=True, dense=True)
pack("Muse-Glimmer-1.5-30B", "Basalt STQ 3.5", "Basalt main >=386cf02", 11.93+1.74+0.9+0.7, 0, 1.61, BAS_H+GUARD, 6.9*1024, 0.15, bw=True, dense=True)
pack("Muse-Glimmer-1.5-30B", "Basalt STQ 3.0", "Basalt main >=386cf02", 10.47+1.74+0.9+0.7, 0, 1.61, BAS_H+GUARD, 6.9*1024, 0.15, bw=True, dense=True)
pack("Muse-Glimmer-1.5-30B", "Basalt STQ 3.0 --spec 0", "Basalt main >=386cf02", 10.47+0.9+0.7, 0, 1.61, BAS_H+GUARD, 6.9*1024, 0.15, bw=True, dense=True)
pack("Muse-Glimmer-1.5-30B", "Basalt STQ 2.5", "Basalt main >=386cf02", 9.00+1.74+0.9+0.7, 0, 1.61, BAS_H+GUARD, 6.9*1024, 0.15, bw=True, dense=True)
for nm, f in [("Unsloth UD-Q4_K_XL", 14.61), ("Unsloth UD-IQ3_XXS", 12.22), ("Unsloth UD-IQ2_XXS", 10.00)]:
    pack("Muse-Glimmer-1.5-30B", nm, "llama.cpp", f+LCPP_V, 0, 0.0, LCPP_H, 6.9*1024, 0.15, dense=True, layers=True)
# Mistral 5 Nano Preview (NemoChonk-Nano-95B-A7B): 6.4 KB/position, 0.2 GiB state
pack("Mistral-5-Nano-95B-A7B", "Basalt MXFP4", "Basalt", 6.0+1.0+0.5, 55.15-6.0-1.6-1.0, 1.6+1.0, BAS_H+GUARD, 6400, 0.2, bw=True)
pack("Mistral-5-Nano-95B-A7B", "Unsloth UD-IQ2_XXS", "llama.cpp", 5.0+LCPP_V, 24.92-5.0, 0.0, LCPP_H, 6400, 0.2)
pack("Mistral-5-Nano-95B-A7B", "Strata Compact", "Strata", 5.0+LCPP_V, 35.53-5.0, 0.0, LCPP_H, 6400, 0.2)
# Nemotron-Labs-Cascade-3-30B-A3B: 6 attention layers, 6 KiB/token fp16
pack("Nemotron-Cascade-3-30B-A3B", "mradermacher IQ4_XS", "llama.cpp", 2.5+LCPP_V, 16.96-2.5, 0.0, LCPP_H, 6*1024, 0.1)
# MiniCPM5-15B-A2.5B: 28 full-attention layers assumed, 28 KiB/token fp16, q8_0 ~15 KiB
pack("MiniCPM5-15B-A2.5B", "openbmb Q4_K_M", "llama.cpp", 1.0+LCPP_V, 8.49-1.0, 0.0, LCPP_H, 15*1024, 0.0)

def fit(p, m, ctx):
    M = MACH[m]
    if p["bw"] and not M["blackwell"]:
        return None
    kv = p["kv"]*ctx/GiB + p["fixed"]
    room = M["v"] - p["g"] - kv
    if p["dense"]:
        if room >= 0:
            ramneed = p["ram"] + p["host"]
            return ("VRAM", f"{p['g']:.1f}+{kv:.2f}={p['g']+kv:.1f} of {M['v']:.1f}", ramneed, room)
        if not p["layers"]:
            return ("REJECT (dense, does not fit card)", f"{p['g']:.1f}+{kv:.2f}={p['g']+kv:.1f} > {M['v']:.1f}", None, room)
        spill = -room
        ramneed = spill + p["host"]
        ok = ramneed <= M["r"]
        return (("VRAM+RAM, dense layers on CPU" if ok else "REJECT (SSD)"), f"{spill:.1f} GiB layers to RAM", ramneed, room)
    inram = max(0.0, p["e"] - max(room, 0.0))
    if room < 0:
        return ("REJECT (non-expert part does not fit card)", f"{p['g']:.1f}+{kv:.2f} > {M['v']:.1f}", None, room)
    ramneed = inram + p["ram"] + p["host"]
    if inram == 0 and p["ram"] == 0:
        v = "VRAM"
    else:
        v = "VRAM+RAM" if ramneed <= M["r"] else "REJECT (SSD)"
    return (v, f"experts {p['e']:.1f}: {min(p['e'], room):.1f} card / {inram:.1f} RAM", ramneed, room)

def short(v):
    return {"VRAM": "fits in VRAM", "VRAM+RAM": "fits in VRAM+RAM", "VRAM+RAM, dense layers on CPU": "VRAM+RAM, dense layers on CPU (slow)"}.get(v, v)

if __name__ == "__main__":
    import sys
    if "--inputs" in sys.argv:
        print("| Model | Pack | Engine | Card-only part g | Routed experts e | RAM-only part | Engine host RAM | Cache bytes/token | Fixed state |")
        print("|---|---|---|---:|---:|---:|---:|---:|---:|")
        for p in P:
            print(f"| {p['model']} | {p['name']} | {p['engine']} | {p['g']:.2f} | {('all on card (dense)' if p['dense'] else f'{p[chr(101)]:.2f}')} | {p['ram']:.2f} | {p['host']:.1f} | {p['kv']:.0f} | {p['fixed']:.2f} |")
        sys.exit()
    for m in MACH:
        M = MACH[m]
        print(f"\n#### {m}: VRAM budget {M['v']:.1f} GiB, RAM budget {M['r']:.1f} GiB" + (f" ({M['busy']:.1f} with a busy desktop)" if M['busy'] else ""))
        print()
        print("| Model | Pack | Engine | 32K: card / RAM split | 32K: RAM need | 32K verdict | 128K: RAM need | 128K verdict |" + (" busy desktop (32K / 128K) |" if M['busy'] else ""))
        print("|---|---|---|---|---:|---|---:|---|" + ("---|" if M['busy'] else ""))
        for p in P:
            a = fit(p, m, K32); b = fit(p, m, K128)
            if a is None:
                continue
            def busy(r):
                v, split, need, room = r
                if "REJECT" in v or need is None: return "-"
                return "ok" if need <= M["busy"] else "SSD"
            rn = lambda r: "-" if r[2] is None else f"{r[2]:.1f}"
            row = f"| {p['model']} | {p['name']} | {p['engine']} | {a[1]} | {rn(a)} | {short(a[0])} | {rn(b)} | {short(b[0])} |"
            if M["busy"]:
                row += f" {busy(a)} / {busy(b)} |"
            print(row)
```
