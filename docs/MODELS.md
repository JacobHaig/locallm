# Models: what was tested, and where each one stands

One verdict for every model file this repo ever pinned. It exists so that a model can be deleted without losing what it taught (the user, 2026-12-29).
Every single run is in [MODEL-RUNS.md](MODEL-RUNS.md), with the source and the command that downloads the file again; the work items (B-…) are in the [Bible](BIBLE.md).

**The rule.** A model gets its row here on the day it is pinned, and its verdict on the day it is tested. A file is deleted only when its verdict says *dropped*, says why, and is committed;
`python scripts/records.py delete MODEL` refuses otherwise, and `gmake records` checks this page against the pins.

**How to read the numbers.** All were measured on this PC (RTX 5080 16 GB, 32 GB of RAM) with nothing read from the SSD unless the row says so. Write / total tok/s: mean of the six usual tasks; write counts from
the first to the last output token, total the whole request. Higher is better. Off: no reasoning, or the model's lowest level. On: with the thinking limit in brackets. Whole: programs that came
out complete, of 12; nobody ran them, so it doesn't say that they work. Card / RAM: the most the server took, in GiB. Score: Artificial Analysis Intelligence Index of the full-size model, reasoning on, read
2026-12-25; the files here are smaller copies, so take it as an upper bound.

**Verdicts.** *In use*: a command runs it. *To test*: on the disk, waiting. *Dropped*: not needed any more; the files may go.

## Where they stand (2026-12-31)

| Place | Model | For | Off: write tok/s | On: write tok/s | Card / RAM | Score |
|---|---|---|---:|---:|---:|---:|
| 1 | **Muse Glimmer 1.5** (`gmake muse`, `muse-l0xre`, `muse-gguf`) | the pick while the PC is in use: best score, whole programs, a third of `daily`'s RAM or less | 381 / 260 / 201 | 310 / 213 / 144 (8,192) | 12.9 + 3.7 / 11.3 + 3.1 / 12.2 + 4.0 | 31 |
| 2 | **Qwen4 35B-A3B** (`gmake daily`, `long`) | the fastest, twice Muse, and the longest context; takes the whole PC | 752 | 619 (free) | 13.6 + 17.6 | 24 |
| 3 | **MiniCPM5 15B** (`gmake minicpm`) | fastest small one; weak on hard tasks, and more than a third of its finished web pages can't start (B-461) | 420 | 378 (8,192) | 12.7 + 1.3 | 11, now unlisted |
| 4 | **Inkling 2 Mini** (`gmake inkling`) | little memory, both kinds; needs thinking off or a limit to finish | 178 | 170 (8,192) | 10.9 + 1.9 | 19 |
| 5 | **Ternary Bonsai 2.5 27B** (`gmake bonsai`) | finishes programs, but fills the card like Muse at a lower speed | 229 | 169 (8,192) | 14.2 + 2.1 | none |
| 6 | **Ornith 1.5 9B** (`gmake ornith`) | takes the least of the card | 113 | 114 (8,192) | 9.2 + 1.7 | none |

Dropped on paper: Swift-Qwen4 and Nemotron Cascade 3. Below all of these: Neutrino-2 (fast, but its code doesn't start), Mistral 5 Nano at 2 bits, and Nanbeige 4.3 3B.

## Qwen4 35B-A3B (Qwen)

A mixture of experts with a large n-gram table (10.7 to 11.5 GB) that has to sit in RAM, which is why it takes the whole PC. Score 24 with reasoning, 14 without: use it with reasoning on for hard work.
Full accuracy sets on STQ 2.5, off / on: MATH-500 462 / 497 of 500, HumanEval 148 / 160 of 164, AIME 2025 16 / 26 of 30 on v0.11.0 (B-373, B-374, B-381); 464 / 148 / 14 with reasoning off on v0.12.0 (B-469). Copies 97% of 60 records back from ~135K tokens, 85% from ~272K, 76% from ~346K (B-384).

| File | Verdict | Size GB | Off: write / total | On: write / total | Card / RAM | Reads ~135K tokens at | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `basalt-stq-2.5-v3` | **in use**: `daily`, `long` | 26.5 | 752 / 538 | 619 / 487 | 13.6 / 17.6 | 4,587 read tok/s (2K chunks) | The only Qwen4 file found that keeps everything off the SSD on this PC at full speed: every expert on the card, the table in RAM (B-289, B-372). Costs ~2 points on MATH-500 and HumanEval against NVFP4. With reasoning on it thought to its limit in 15 of 58 games (B-362). `daily` runs on Basalt v0.12.0 since 2026-12-31: 12% faster than v0.11.0 the same day (667 / 487, B-465) with as many of the 694 problems right, 626 (B-469). Exact recall at ~135K tokens 94% over 6 runs against 97% over 10: below the mark set before, too few runs to call it worse (B-470). `long` stays on v0.11.0. On v0.11.0, three starts with 4K chunks: 679 / 601, 499 / 463, 6,618 read tok/s (B-372) |
| `swift-qwen4-iq2s` | **dropped**, never tested, deleted 2026-12-31 | 29.1 | | | | | Qwen4 trained to think less. Its maker claims half the thinking tokens on Terminal-Bench. Off the SSD it needs ~20.6 GiB of RAM free (inferred), which this PC doesn't have beside the user's programs (B-459). Not measured: anything. Worth a look with 64 GB of RAM |
| `basalt-nvfp4` | **dropped**, deleted 2026-12-29 | 34.4 | 568 / 540 | 416 / 405 | 13.7 / 16.7 | 21,635 read tok/s | The most accurate file tested (MATH-500 472 / 498, HumanEval 152 / 158, AIME 12 / 29) and three times as fast at reading, but its table is read from the SSD, ~30 KiB a generated token. The default until 2026-12-22, when the user ruled that out (B-357). These speeds are Basalt v0.10.0's with a capped RAM copy (B-353); main 431e079 reached 626 / 586. The only one that ran with a 1M window here; recall falls to a third there (B-355). It ran the commands `low-ram-ssd` and `million-ssd`, deleted with it (B-457). Worth another look with 64 GB of RAM, where its table fits |
| `basalt-stq-4.0` | **dropped**, deleted 2026-12-28 | 32.5 | 487 / 442 | 378 / 368 | 13.0 / 15.0 | 8,157 read tok/s | 2 to 9% slower than NVFP4 at writing, 2.3 to 2.6 times slower at reading, and it reads the SSD too (B-302) |
| `basalt-stq-3.0` | **dropped**, deleted 2026-12-13 | 28.5 | 335 / 328 (5 tasks) | 272 / 264 (5 tasks) | – | – | Slower than NVFP4 on every task on Basalt v0.7.3 (B-030). A second version came out later (next row) |
| `basalt-stq-3.0-v3` | **dropped**, never downloaded | 28.5 | | | | | Needs a computed 20.2 GiB of RAM against 18.3 for 2.5, more than this PC has free in use (B-279) |
| `basalt-stq-2.75` | **dropped**, never downloaded | 27.5 | | | | | The step between 3.0 and 2.5; replaced by its maker's third version |
| `gguf-iq4xs` | **dropped**, deleted 2026-12-29 | 32.0 | 118 / 111 | 99 / 94 | 13.1 / 20.1 | 2,230 at 62K | The same model for GGUF engines, measured on five of them. **A fifth of Basalt's speed at best without the SSD.** Off / on write tok/s: llama.cpp b13569 with the table in RAM 118 / 99 from 21.5 GiB of RAM (B-342); Betelgeuse 163 / 123; RustingStrata v1.8.8 147 / 130, reads the SSD (B-344); FLYX v0.4.2 119 / 90, empty answers on long prompts; L0xRE v0.1.8.2 103 / 87, 94 when it reads the SSD (B-339). MATH-500 first 50: 45 to 49 off, 49 to 50 on. Never thought to its limit in 66 games (B-362). Worth another look only if an engine claims 500 tok/s on a 16 GB card |
| `gguf-dflash2-l0xre` | **dropped**, deleted 2026-12-29 with the file above | 0.3 | | | | | L0xRE's drafter for it |
| `gguf-dflash2-sagittarius` | **dropped**, deleted 2026-12-29 with the file above | 0.2 | | | | | Betelgeuse's drafter for it |
| `gguf-q3kxl` | **dropped**, never downloaded | 30.9 | | | | | The step below UD-IQ4_XS if RAM were short; the engines were too slow to bother |
| `qwen4fast-iq3xxs` | **dropped**, deleted 2026-12-13 | 27.0 | 152 / 142 (5 tasks) | 137 / 129 (5 tasks) | – | 2,108 at 61K | On its own engine, qwen4_fast v0.4.1: 36 to 59% of STQ 3.0's speed, greedy only on Windows, 0.5 GB of memory left (B-036) |
| `strata-balanced-v3` | **dropped**, deleted 2026-12-28 | 36.8 | 107 / 106 | 100 / 99 | 13.3 / 22.9 | 7,571 read tok/s | On Strata v0.2.37: a fifth of Basalt's writing, and it reads the SSD. MATH-500 first 50: 44 off, 50 on |
| `strata-compact-v3` | **dropped**, never downloaded | 15.3 | | | | | The smaller Strata file; the engine was already too slow with the other one (B-259) |

## Muse Glimmer 1.5 30B (Meta)

Dense, with a drafter; the best score of everything that fits (31; Terminal-Bench 4.1 34.8%, Qwen4 21.7%). It has no "off": its lowest level still thinks a little. STQ 2.5 on the first 50 problems, off / on: MATH-500 48 / 50, HumanEval 49 / 49 (B-380).
**It never got stuck** in 24 to 28 long answers with any of its three files (B-404, B-428, B-434, B-448). With a limit of 8,192 thinking tokens it finished 12 of 12 programs with all three (STQ 2.5 on Basalt v0.11.0: 11). Its weak side is reading: 2,100 to 3,100 read tok/s.

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `muse15-stq-2.5` | **in use**: `muse` | 13.3 | 381 / 320 | 310 / 301 (8,192) | 12 / 12 | 12.9 / 3.7 | The fastest of the three, on Basalt (RTX 50 only), v0.12.0 since 2026-12-31 (B-464, B-466). Needs 13.9 GiB of the card free, which the user's open programs often don't leave. Before, on v0.11.0: 310 / 257, with 8,192 thinking tokens 268 / 259, 13.2 / 4.4 GiB; without a limit 215 / 199 and 10 of 12 whole (B-398, B-412). Basalt main wrote 333 / 285 (B-419). The fork Nest-LLM is as fast as v0.12.0 in 0.8 GiB less (B-463), not adopted |
| `muse15-l0xre-low-v2` | **in use**: `muse-l0xre` | 12.6 | 260 / 232 | 213 / 208 (8,192) | 12 / 12 | 11.3 / 3.1 | On L0xRE v0.3.1, RTX 30 and newer. Nearest to the full model of the small ones by its maker's figure (KLD 0.0557). Reads at 3,115 read tok/s. The best choice with programs open (B-446 to B-448) |
| `muse15-gguf-iq2s` | **in use**: `muse-gguf` | 13.7 | 201 / 177 | 144 / 141 (8,192) | 11 / 12 | 12.2 / 4.0 | On stock llama.cpp, so it runs on RTX 20 to 40 and AMD builds. Without its drafter 75 write tok/s in 9.8 GiB: the way to have Muse beside a lot of open programs (B-417, B-424) |
| `muse15-l0xre-low` | **dropped**, deleted 2026-12-29 | 12.4 | 235 / 202 | 186 / 182 (free) | 12 / 9 | 11.2 / 3.1 | The first version, replaced by V2: 10% slower and further from the full model (KLD 0.0911). On L0xRE v0.2.3 it ignored a thinking limit (B-431, B-436, B-445). V3 is nearer still and, since L0xRE v0.3.3, as fast as V2 by its maker's figures: not tried (B-462) |
| `muse15-gguf-iq3xxs` | **dropped**, deleted 2026-12-28 | 12.6 | 194 / 174 | 142 (1 task) | 12 / – | 13.4 / 4.1 | A little nearer to the full model than IQ2_S, for 1.2 GiB more of the card at the same speed; the memory guard stopped its test with thinking (B-417, B-424). Not measured: whole programs with thinking on |
| `muse15-stq-3.0` | **dropped**, deleted 2026-12-28 | 14.9 | 69 / 66 | 70 / 68 | – | 11.4 / 3.7 | Fits only without its drafter, so a quarter of 2.5's speed. MATH-500 48 / 49, HumanEval 50 / 50 of the first 50: no better than 2.5 (B-308, B-380) |

## MiniCPM5 15B-A2.5B (OpenBMB)

A small mixture of experts: the fastest of the small ones, and the fastest reader (6,985 read tok/s at 26K tokens). Weak where it counts: 0.0% on Terminal-Bench 4.1, and its index of 11 is no longer listed. It over-thinks: ~22,000 thinking tokens a program without a
limit. Give it a limit of 8,192 **and** a closing sentence, or it goes on thinking in its answer (B-412). Never stuck in 24 long answers (B-404). No accuracy set was run on it here.

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `minicpm5-15b-q4km` | **in use**: `minicpm` | 9.1 | 420 / 388 | 378 / 371 (8,192) | 9 / 12 | 12.7 / 1.3 | 11.5 GiB of the card with a 64K window instead of 128K. Whole programs with 2,048 thinking tokens 11, without a limit 7. **"Whole" flatters it: 8 of its 21 whole web pages have a syntax error and can't start; of all other models here together 1 of 184** (without Neutrino-2, B-461) |
| `minicpm5-15b-dspark` | **in use**: `minicpm`'s drafter | 0.9 | | | | | |

## Inkling 2 Mini (Thinking Machines)

A mixture of experts, 3.4B active. Score 19; 5.6% on Terminal-Bench 4.1. It thinks even at effort 0, and its card warns of long loops: without a limit it left 2 to 6 of 12 programs unfinished, whichever the file. Two things fix it: a budget of 0 tokens
(12 of 12, though easy questions of fact suffer: B-426, B-432), or a limit of 8,192 (12 of 12, B-418).

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `inkling2-mini-ora-2.6` | **in use**: `inkling` | 8.9 | 178 / 157 | 170 / 164 (8,192) | 12 / 12 | 10.9 / 1.9 | Three GiB less of the card than IQ3_XXS at a higher speed. Stuck in 1 of 24 long answers (B-418) |
| `neutrino-2` | **dropped**, deleted 2026-12-29 | 4.8 | 277 / 214 | 196 / 192 (4 programs, 8,192) | 1 of 2 / 4 of 4 | 8.7 / 5.9 | The same model squeezed into 4.8 GB by Fermion, on their own engine only. Their nine tests: 86.97% against 88.01% for the original. Very fast and small, and the code is broken: without thinking the 3D game ended in a loop, with it both web pages have a syntax error and can't start, where all 16 of Ora's do (B-460). Not measured: long answers over and over, questions with known answers. A new version of the file would be worth the ten minutes again |
| `neutrino-2-draft` | **dropped**, deleted 2026-12-29 with it | 0.1 | | | | | Its drafter |
| `inkling2-mini-gguf-iq3xxs` | **dropped**, deleted 2026-12-29 | 12.2 | 166 / 155 | 162 / 155 (free) | 8 / 6 | 13.9 / 1.9 | The preset until 2026-12-26, replaced by Ora. Half in RAM it takes 9.1 / 8.5 GiB and falls to 45 write tok/s with every core busy (B-398). Stuck in 1 of 24, no code in 3 (B-404). Not measured: a limit of 8,192 |
| `inkling2-mini-gguf-q2kxl` | **dropped**, deleted 2026-12-29 | 10.2 | 177 / 165 | – | 8 / – | 11.6 / 2.6 | No better than Ora in anything: same speed, 0.7 GiB more of the card, fewer whole programs (B-424). Not measured: with thinking |
| `inkling2-mini-nvfp4` | **dropped**, deleted 2026-12-28 | 19.6 | 264 / 238 | 247 / 224 (free) | 9 / 7 | 14.4 / 14.6 | The full-quality file on Basalt: the fastest Inkling, and it reads 97K tokens at 6,697 read tok/s, but it takes `daily`'s memory for a third of its programs unfinished. MATH-500 49 / 50, HumanEval 47 / 50 of the first 50 (B-307, B-406) |
| `inkling2-mini-gguf-iq4xs` | **dropped**, deleted 2026-12-28 | 16.2 | 63 / 60 | 60 / 58 (free) | – | 8.0 / 16.0 | What to use on a **10 GB card with 32 GB of RAM** (an RTX 3080). With the whole 16 GB card 97 / 91. MATH-500 49, HumanEval 48 of the first 50; never stuck in 24 (B-388, B-389) |
| `inkling2-mini-gguf-iq3s` | **dropped**, deleted 2026-12-28 | 12.2 | – | 63 / 61 (free) | – | 8.0 / 12.4 | Got stuck in 3 of 24 long answers, the worst of the Inklings (B-388) |

## Ternary Bonsai 2.5 27B (PrismML)

Qwen3.8-27B with every weight −1, 0 or +1. No independent score. Finishes 12 of 12 programs with thinking off or limited to 8,192 tokens, and 3 of 12 without a limit (it checks and re-checks: B-404, B-405). The file is small, but a 128K window and its drafter fill the card. No accuracy set was run on it here.

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `bonsai25-ptq1` | **in use**: `bonsai` | 6.2 | 229 / 206 | 169 / 161 (8,192) | 12 / 12 | 14.2 / 2.1 | Needs PrismML's own llama.cpp. With a 64K window 11.9 GiB of the card (B-444) |
| `bonsai25-q2` | **dropped**, deleted 2026-12-29 | 7.9 | 161 / 148 | 116 / 113 (free) | 12 / 3 | 13.5 / 2.0 | For stock llama.cpp: 30% slower for 0.7 GiB less of the card (B-407). The one to fetch if PrismML's build stops being updated |

## Ornith 1.5 9B

Qwen3.5-9B trained further on coding tasks. No independent score. No drafter, so the same 113 write tok/s everywhere; reads long prompts well (4,520 read tok/s at 124K tokens). Without a limit it left 7 of 12 programs unfinished (B-405). No accuracy set was run on it here.

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `ornith15-9b-q6k` | **in use**: `ornith` | 7.6 | 113 / 109 | 114 / 113 (8,192) | 12 / 11 | 9.2 / 1.7 | The smallest of the presets, 8.1 GiB with a 64K window (estimate). Neutrino-2, which could have replaced it, writes broken code (B-460) |

## Nemotron Cascade 3 30B-A3B (NVIDIA)

Behind Qwen4 on two of three agent tests in its maker's own table; no independent score.

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `cascade3-q2` | **dropped**, never tested, deleted 2026-12-31 | 9.7 | | | | | All of it on the card at 2 bits. Its makers' own check of this file: 43 of 50 GSM8K against 48 for the full one. It would take as much of the card as Muse (~11 GiB, inferred), its posted speeds (163 to 214 tok/s) are below Muse's, and NVIDIA's own table has the full model behind Qwen4 on two of three coding tests (B-459). Not measured: anything |
| `cascade3-dflash2-m` | **dropped** with it, deleted 2026-12-31 | 0.3 | | | | | Its drafter; its own card says it helps only greedy code |

## Others

| File | Verdict | Size GB | Off: write / total | On: write / total | Whole, off / on | Card / RAM | What we learned |
|---|---|---:|---:|---:|---:|---:|---|
| `mistral5-nano-gguf-iq2xxs` | **dropped**, deleted 2026-12-29 | 26.8 | 56 / 55 (4 tasks) | – | – | 13.8 / 14.7 | Mistral 5 Nano, 95B, score 33 at full size. At 2 bits, split between card and RAM: 51 to 59 write tok/s for `daily`'s memory, a twelfth of `daily`'s speed. The memory guard stopped it in its fifth task with 1.6 GiB of RAM left (B-425). Not measured: programs, reasoning, accuracy. Worth another look with 64 GB of RAM |
| `nanbeige43-3b-q6k` | **dropped**, deleted 2026-12-28 | 3.7 | 110 / 107 | 105 / 104 (free) | 7 / 7 | 9.5 / 1.1 | Nanbeige 4.3 3B: no faster and no smaller on the card than Ornith, slower the longer it writes (54 on the agent task), 5 of 12 programs unfinished (B-398) |

Looked at and never downloaded: [LANDSCAPE, "Other models"](LANDSCAPE.md#other-models).
