# Roadmap

The whole plan, large picture first: where the project stands, what runs next, what waits on a decision from the
user, and what is only being watched. The day-to-day queue lives at the end of the latest
[journal](journal/) entry ("Next"); this file is the map that queue comes from. Update both when work lands or
plans change. Last updated: **2026-12-31 12:59** (Eastern; the versions in use; what waits in phase 2 is from 2026-12-29). What each model came to: [MODELS](MODELS.md).

**Status: ready to use, off the SSD since 2026-12-22.** `gmake daily` runs Basalt v0.12.0 (since 2026-12-31) on the STQ 2.5 v3 pack with everything in RAM and
on the card ([GUIDE](GUIDE.md)). The newest version of each engine a model here needs is installed, the others are deleted (B-456), and the
2026-12-23 queue measures them (Phase 2). [Report 15](reports/15-2026-12-23-1028.md) is the last report.

**The user's rule (2026-12-22): "I never want it" — nothing reads the model from the SSD while it runs.** Loading it once is fine. The two
presets that did, `low-ram-ssd` and `million-ssd`, are deleted since 2026-12-29 (B-457). The scripts enforce it: `serve.py` refuses, `ssd_guard.py`
stops, `matrix.py` has no switch for it (BIBLE B-357).

## The goal

Qwen4-35B-A3B on this one PC (RTX 5080 16 GB driving the desktop, Core Ultra 9 285K, 32 GB RAM, Windows 11), behind
an OpenAI-compatible API at `http://127.0.0.1:8090/v1`, **writing and reading as fast as the machine allows without
giving up accuracy, and without reading the model from the SSD**, with every claim measured here and every step written down. The repo writes no engine: it
pins, installs, serves, benchmarks and documents the community stacks, and switches the default whenever something
measures better at equal accuracy.

## Where it stands (2026-12-23)

| | Now | How we know |
|---|---|---|
| Default everywhere (`gmake daily`, `serve.py`, `matrix.py`) | Basalt v0.12.0 · Qwen4 STQ 2.5 v3 · 256K context, text only (`long`, 360K: v0.11.0) | [GUIDE](GUIDE.md) |
| Writing, average of six tasks, write / total tok/s | reasoning off **679 / 601**, on **499 / 463** (v0.11.0, 3 starts); v0.12.0 752 / 538 and 619 / 487 against 667 / 487 and 489 / 402 the same day (1 run) | 2026-12-23 05:14, 2026-12-31 10:53 |
| Reading a ~135K-token prompt | 11.5 s with 23 GiB of RAM available, 14.5 s from 21.5, 20.4 s from 19.5, 32.4 s from 18.2 (NVFP4 took ~6 s, with its table on the SSD) | 2026-12-22 01:08; B-372, B-383 |
| Accuracy | full sets, off / on: MATH-500 462 / 497 of 500, HumanEval 148 / 160 of 164, AIME 16 / 26 (mean of 3) of 30. NVFP4: 472 / 498, 152 / 158, 12 / 29 | B-373, B-374, B-381; 2026-12-21 17:14 |
| Long-prompt recall | 97% at ~135K tokens (1 run of 10 invented a block of 20 records), 85% at ~272K, 76% at ~346K. NVFP4 on v0.7.3: 94% there, 77% at 556K, a third at 1.02M | 2026-12-22 20:20, 16:38; B-384 |
| Next engine that passes the rule | llama.cpp with its table in RAM: 118 / 111 write / total tok/s from 21.5 GiB available | 2026-12-22 06:37 |
| Smaller models, for a PC in use | `gmake muse` is the pick; presets `minicpm`, `bonsai`, `inkling`, `ornith`; unloaded after 15 idle minutes. `gmake dashboard` compares them all. It needs 13.9 GiB of the card free; `gmake muse-gguf` is the same model from 10.5, `inkling` starts from 11.5 | [Report 16](reports/16-2026-12-25-0757.md), [17](reports/17-2026-12-26-0432.md) |
| What limits it most | VRAM held by other apps (every expert must fit the card) and RAM at start (the table plus a copy of the experts: ~18.2 GiB) | TUNING §1, §1b |

On the NVFP4 pack, from the first day to 2026-12-14: prose 65 → 214, code 111 → 423, JSON 125 → 538, edit 133 → 758 tok/s, prompt reading
~870 → ~16–19K tok/s (llama.cpp IQ4_XS on 2026-12-12 against Basalt NVFP4 on 2026-12-14).

## How the work is done (every track uses this loop)

1. **Find**: engines, packs, drafters, knobs and claims from releases, repos and posts → [LANDSCAPE](LANDSCAPE.md).
2. **Pin and install**: every download by SHA-256 in `config/pins.json`; runtimes and models in `%LOCALAPPDATA%\locallm`.
3. **Measure**: `matrix.py` / `sweep.py` A/B against the current default, interleaved starts, free VRAM and RAM
   recorded per start; speed (writing and reading, reasoning off and on) and accuracy (`evals.py`) together.
4. **Decide**: a change becomes the default only if it is faster across starts and no less accurate.
5. **Record**: raw data in `docs/benchmarks/`, a dated BENCHMARKS section, the journal, the BIBLE, LANDSCAPE,
   AGENTS.md; a report in `docs/reports/`; commit and push to `main` as it lands (no branches or PRs since 2026-12-14).

## Phase 1: done (2026-12-12 to 2026-12-15)

- Benchmark suite: `bench.py` (six workloads, prompt reading to 1M, long-context recall), `matrix.py`, `sweep.py`,
  `report.py` (HTML reports), `evals.py` (GSM8K, HumanEval, MATH-500, AIME 2025, with an audited grader),
  `ballast.py` / `vram_ballast.py` (simulate a busier desktop), `doctor.py`.
- Stacks measured: llama.cpp, qwen4_fast, Basalt with the STQ 3.0 and NVFP4 packs; NVFP4 on Basalt chosen (2026-12-13).
- Modes measured: `long`, `fast`, `mtp`, `max`, reasoning off and on, speed and accuracy.
- Serving defaults found by measurement: prompt chunk by free RAM (8K below 19.0 GiB, 16K from there), the pinned RAM
  copy rule, the RAM reserve above 19.6 GiB.
- Engine knobs swept and settled: CPU pool (keep 15), pool affinity, `--spec` (keep 8, reasoning off and on),
  `--suffix-draft`, `--adapt-swaps`, `--vram-reserve-mib` (keep 700), `--prefill-cpu-share`, `--resident-budget-gib`,
  KV format at 556K, the 1M ceiling.
- Machine understood: why free RAM decides everything (placement, pinning, prompt chunks, long-context writing), the
  RAM guard, the kernel-pool drift, the commit charge, the VRAM the desktop holds; no RTX "unlock" applies to a 5080.
- Basalt main built from source with a pinned CUDA 13.0.2 toolchain (no system install) and measured; one-commit
  A/B (`945cafc`: no effect).
- Basalt's community table read: this PC writes like the other ≤32 GB Windows RTX 5080s.
- The GGUF engine head-to-head (the user's posts, 2026-12-14): llama.cpp, RustingStrata, L0xRE-Runtime and Betelgeuse on one
  shared file at 64K context. Betelgeuse is the fastest of them; none comes near Basalt.
- Strata against Basalt on their newest versions (2026-12-15): 256K context, 135K-token reads, a coding task with a
  137,600-token codebase, MATH-500; Strata also at 64K. Basalt wins every speed test at the same accuracy.
- Basalt v0.8.0 and Strata v0.2.32 pinned and installed beside the older versions; `install.py --runtime-pin`,
  `serve.py --runtime`, `strata_setup.py --build --runtime` choose between them.
- Benchmarks keep the PC awake (`awake.py`), results files can't be cut off by a crash or sleep, `scrub.py` takes user paths
  out of logs.
- Ready-made presets and a guide for everyday use of Basalt, Betelgeuse and Strata (`make daily`, [GUIDE](GUIDE.md)), each started and
  tried; Claude Code on the local server (`make claude`).
- Every PowerShell script replaced by a Python one behind a Makefile, so the repo also runs on Linux (the installs were tried on
  Ubuntu 24.04 in December 2026; serving there wasn't). `make` lists the targets by category: servers, everyday, measure (`bench-read` for the
  ~135K-token read), install and build, upkeep (2026-12-17).
- Record: journal per day, the Bible, LANDSCAPE, BENCHMARKS, reports 1–12 in `docs/reports/`, working files archived.

## Phase 2: now

```
gmake queue                  # all of it; gmake queue ONLY=cpu runs one part (docs/benchmarks/2026-12-26-all-models/queue.py)
```

**Done: Basalt v0.12.0** (the user's decision, 2026-12-31; B-463 to B-471). `muse` and `daily` run on it: Qwen4 gets 626 of the 694 problems right, as on v0.11.0. `long` stays on v0.11.0, which stays installed for it: exact recall at ~135K tokens was 94.2% over 6 runs, under the mark of 96 to 97%,
and at 346K tokens v0.12.0 is not faster. No more recall runs for that: 10 more on each version could only show a very large difference. Look again at the next release. Nest-LLM is as fast with Muse in 0.8 GiB less, but has to be built: not adopted. Swift-Qwen4 and Cascade 3 are deleted, untested.

**The 2026-12-26 queue: every model on the dashboard** (the user: "make sure the rest of those benchmarks are completed as well"). Same ten prompts, reasoning off and at most 8,192 thinking tokens (B-416).

| Step | Why | State |
|---|---|---|
| `make dashboard` | pick a model by the memory, speed, score and reasoning one accepts | **done** (B-414); since 2026-12-31 every number by category, checked by `gmake records` (B-472) |
| `cpu`: the presets' CPU use | the dashboard's CPU slider; no run recorded it | **done** (B-421, B-423, B-433, B-444): 4 to 5% while writing, 2 to 8% while reading a long prompt |
| `card`, `fit`, `repeat`: Muse as GGUF (IQ2_S, IQ3_XXS), Inkling Ora 2.6bpw and Q2_K_XL | Muse beside the user's programs, and on cards without Basalt | **done** (B-417, B-418, B-424): presets `muse-gguf` and a smaller `inkling`. IQ3_XXS and Q2_K_XL are dropped (B-456) |
| `mistral`: Mistral 5 Nano at 2 bits | the highest leaderboard score of all (33) that might load here | **dropped** (B-456): 51 to 59 write tok/s for `daily`'s memory, stopped by the memory guard (B-425) |
| `qwen4`: Basalt cd8df28 against v0.11.0 on `daily` | the default, if it wins | **done**: +7.5% writing, the same programs (B-422) |
| `default`: Basalt v0.12.0 (2026-12-28; its notes: Qwen4 writes ~7% faster) on `daily`: speed, the 694 answers, recall at ~135K, the 360K window, and Muse | what a new default has to pass. It holds all of cd8df28, whose own tests (B-422, B-429, B-430) end here | speed **done**: Muse +17 to +22%, Qwen4 +12% (B-464, B-465). Left: `v012-evals-off`, `v012-recall`, `v012-long360` (18.1 to 19.5 GiB of RAM, 13.7 of the card) |
| `cores-daily`: Qwen4 with and without asking Windows for the fast cores | since Windows build 26300 (B-441); llama.cpp is unaffected (B-442) | waits for 18.2 GiB of RAM |
| Inkling with `THINK=off` | it thinks on at effort 0 (B-420) | **done**: a thinking limit of 0 tokens (B-426). Its programs that way: 12 of 12, sooner than at its lowest level (B-432). `muse-gguf` the same: 12 of 12, 236 instead of 201 write tok/s (B-450); not a preset yet |
| `l0xre`: Muse in L0xRE's own file for 12 GB cards | its makers measured 11.2 to 11.4 GiB with the drafter, and a smaller loss than IQ2_S; `muse-gguf` takes 12.2 | **done**: preset `muse-l0xre` (B-431, B-434), since 2026-12-29 on v0.3.1 with the second version of the file: 260 write tok/s in 11.3 GiB, keeps a thinking limit, 12 of 12 programs (B-446 to B-448) |
| `gaps`: whole programs for Qwen4 on llama.cpp | that setup lacks them on the page | **dropped** (B-456): a fifth of `daily`'s speed for more RAM |
| AMD, and cards over 16 GB | the page can only say what fits, not how fast | needs such a card |

**The 2026-12-25 queue: smaller models** (the user, 2026-12-25: `daily` turns the PC into "a dedicated inferencing machine"). `daily` holds 12.8 GiB of the card and
17.0 of RAM; the target is ~15 GiB in all, most of it on the card, with room left there for the desktop. `make check` passes before every start (B-392).

| Step | Why | Free memory it needs (card / RAM) | State |
|---|---|---|---|
| `graphs`: `GGML_CUDA_DISABLE_GRAPHS=1` against without | a workaround for hangs on RTX 50 cards (llama.cpp #27330); kept for every run if it costs little | 9.0 to 11.6 / 5 GiB | **done**: it costs 23–29%, not used (B-396) |
| `coding`: Muse Glimmer 1.5, Inkling 2 Mini (three files), Ternary Bonsai 2.5 27B (two files), Ornith 1.5 9B, MiniCPM5-15B, Nanbeige4.3-3B, and `daily` to compare | the same ten prompts for every model (four of them whole programs), reasoning off and on, reads to ~120K tokens, peak RAM and video memory (the user, 00:20) | 9.0 to 14.0 / 5 to 18.2 GiB | **done** (B-398, B-402, B-406 to B-408). Not run: Inkling UD-IQ4_XS split with RAM, ~90 minutes and ~18 GiB of RAM for a setup that is no smaller |
| `loops`: 24 long answers each | a small pack can score well and still get stuck (B-388) | the same | **done for the five presets** (B-404); Bonsai and Ornith got a thinking limit (B-405) |
| ~~Accuracy sets~~ | the user takes quality from the public leaderboards, not from tests here: [read 2026-12-25](benchmarks/2026-12-25-small-models/leaderboards.md) (B-394) | – | dropped |
| A preset per model that passes | the choice the user asked for. `gmake models`, five presets, swapping and idle unload are in (B-395, B-398) and tested with real servers (B-401, B-409) | – | **done** |
| Qwen4 on llama.cpp's newest build, `card10-ram` | left over from 2026-12-23 | 21.5 and 15 GiB of RAM | dropped 2026-12-29 (B-456) |

Every step runs under the no-SSD rule, on the newest versions. Each run waits by itself until the PC has had no keyboard or mouse input for 5 minutes and other
programs keep the CPU under 60% and the GPU under 25%, and no server of this repo is running. The first unfinished job that fits the RAM available runs next.
A file named `HOLD` in the queue's folder pauses it after the run in progress.

**The 2026-12-23 queue** (finished but for its llama.cpp jobs): Basalt v0.11.0 (released 2026-12-22 22:42 local) replaced main 807657b; llama.cpp b13649 replaces b13638 once it has run Qwen4.

| Step | Why | RAM it needs available | State |
|---|---|---:|---|
| `daily`: v0.11.0 against v0.10.0, three alternating starts each | is the new release faster on this setup? It becomes the default if it is, and answers as well | 19.5 GiB | **done**: 679 / 601 against 664 / 591 off, level on and reading (B-372) |
| `evals`: all of HumanEval, MATH-500 and AIME 2025: v0.11.0 off and on, v0.10.0 off | what STQ 2.5's compression costs in right answers; a loop test with 694 texts | 19.5 GiB | **done**: the same answers on both versions off; on MATH-500 99.4%, HumanEval 97.6%, AIME 24 of 30 (B-373, B-374). Two more AIME runs: 26 and 28 (B-381) |
| `recall`: 60 records from ~135K tokens, 10 runs, v0.11.0 | v0.10.0: 97% (B-365) | 19.5 GiB | **done**: 96.8% (B-376) |
| `spec32`: v0.11.0 with `--spec 32` | its notes: 1,456 → 2,336 tok/s on repeating JSON on an RTX 5090 | 19.5 GiB | **done**: edits +24%, average +5% off, ~50K tokens less conversation; not the default (B-382) |
| `tight`: ~18.2 GiB of RAM available, three setups | `daily` didn't start there (B-370, B-371) | 18.4 GiB | a 1,024 MiB reserve starts at full speed, up to ~95K tokens (B-377). **2K chunks with it read ~135K tokens too**: now `daily`'s fallback (B-383) |
| `floor`: `daily`'s fallback at 17.7 GiB of RAM available | how low `daily` can start (18.2 passed, B-383) | 17.9 GiB | **done**: starts, up to ~120K tokens (B-386) |
| `card10`: Inkling 2 Mini (UD-IQ4_XS) on llama.cpp b13649, using ~8 GiB of VRAM, and with the whole card for its accuracy; the smaller IQ3_S with little RAM | an RTX 3080 10 GB has no setup that keeps the rule: Basalt needs an RTX 50 | 15 GiB | settings found (B-387); first runs thrown out, reasoning was at its default effort; it didn't get stuck in 24 runs, IQ3_S did in 3 of 24 (B-388). **8 GiB: 63 / 60, nothing off the SSD (B-389)**; The whole card: 97 / 91, 49 and 48 of 50 right, then **a blue screen in the NVIDIA driver** (B-391). IQ3_S with little RAM waits for the user (phase 4) |
| `long360`: a 360K window with a 1,024 MiB reserve, six tasks, recall at ~270K and ~345K tokens | a preset for prompts past 256K that keeps the rule (B-368), on the ~20 GiB this desktop has | 19.8 GiB | **done**: as fast as `daily`, ~346K tokens in 54.4 s, recall 85% at ~272K and 76% at ~346K; now the preset `long` (B-384) |
| `small`: Inkling 2 Mini, Muse Glimmer 1.5 STQ 2.5 and 3.0 on v0.11.0 | newest engine for the smaller models | 12–17 GiB | **done**: Inkling 267, Muse STQ 2.5 298, STQ 3.0 69 write tok/s (B-380) |
| `llamacpp`: Qwen4 on b13649, table in RAM, two starts | b13633 made Windows page while the PC was in use (B-356) | 21.5 GiB | waits for the user (phase 4) |

**The 2026-12-22 evening queue** (`docs/benchmarks/2026-12-22-no-ssd/queue.py`), closed:

| Order | Step | Why | State |
|---:|---|---|---|
| 1 | `daily`: Basalt v0.10.0 against main 807657b, three alternating starts each | the default's figures on three starts; is main (51 commits newer than the last one tested) faster? | **done**: main +2% writing, same reading (B-361); `daily` averages 638 / 565 |
| 1b | `margin`: `daily` with a smaller RAM copy of the experts | it leaves other programs only ~1.3–1.8 GB before Basalt refuses requests (B-360) | **done**: 1.6 GiB more left free at the same reading speed (B-364); not adopted: it reads the SSD at ~243K tokens (B-366) |
| 1c | `think`: 20 games with reasoning on, thinking saved | the pack thinks to the limit in 15 of 58 games (B-362) | **done**: 4 of 20; second-guessing, not a loop (B-363) |
| 2 | `recall`: 60 records copied back from ~135K tokens, 10 runs, both versions | the user's prompt size; never tested on this pack (B-355) | **done**: 97% / 96%, 1 run of 10 lost a block (B-365) |
| 3 | `loops`: the 3D game 40 times, both versions | main looped in 1 of 40 on NVFP4 (B-351) | **done**: no loop, but all games were identical, so `evals` is the loop test (B-367) |
| 4 | `million`: the same pack at 1M context | how long a prompt stays off the SSD | **done**: ~414K tokens in 68 s; ~555K needs the SSD (B-368) |
| 4b | `long400`: the same pack with a 400K window, six tasks, recall at ~270K and ~385K tokens | a preset for prompts past 256K that keeps the rule | moved to 2026-12-23 |
| 4c | `tight`: `daily`'s pack at ~18.2 GiB available with `--ram-reserve-mib` 1024 (4K chunks) and 1536 (2K) | with the user's apps open it didn't start (B-370) | moved to 2026-12-23 |
| 5 | `small`: Inkling 2 Mini, Muse Glimmer 1.5 STQ 2.5 and 3.0 on 807657b | newest engine for the smaller models | moved to 2026-12-23 |
| 6 | `llamacpp`: b13638, table in RAM, two starts | b13633 made Windows page at 16:38 while the PC was in use (B-356) | moved to 2026-12-23 |
| 7 | `evals`: all of HumanEval, MATH-500 and AIME 2025, reasoning off and on | what STQ 2.5's compression costs in right answers | moved to 2026-12-23 |

The afternoon queue (`docs/benchmarks/2026-12-22-basalt-main/queue.py`) is closed. Done: main 431e079 +2–3% on this setup (B-348) and +8% on NVFP4 with 1
loop in 40 games (B-349, B-351); v0.10.0 finishes 1M context (B-354); capping its RAM copy writes 6% faster on NVFP4 (B-353). Dropped,
because they read the SSD: the repeat of that cap and `recall` on NVFP4.

The 2026-12-21 queue (`docs/benchmarks/2026-12-21-basalt-010/queue.py`, all done):

| Order | Step | Why | State |
|---:|---|---|---|
| 1 | `placement`: NVFP4 and STQ 4.0, the n-gram table on the SSD and in RAM, load-only | does any full-size pack keep its weights off the SSD? | **done**: no, 4.9-6.7 GiB of experts go to the SSD (B-282) |
| 2 | `versions`: v0.10.0 against v0.8.0, three starts each, reasoning off and on, 32K / 131K reads | the newest release (2026-12-19) | **done**: 511 / 478 against 460 / 440 average write / total tok/s off, 380 / 364 against 348 / 333 on; reading level (B-284) |
| 3 | `strict`: the table in RAM with `--vision off`, and `--ram-reserve-mib 1024` | can Basalt's own settings make room? | **done**: no (B-285) |
| 4 | `stq25`: STQ 2.5 v3, table on the SSD against in RAM, two starts each, MATH-500 (50) | its experts all fit the card: the strict rule may pass, at KLD 0.166 | **done**: 590 / 538 off, 472 / 429 on; reads at half NVFP4's speed; with the table in RAM one start of two passed (B-289) |
| 5 | `engines`: FLYX v0.4.1 (`--ple host`), L0xRE v0.1.8.2, llama.cpp b13569, Betelgeuse `--lazy-mode off` | engines that keep the table in RAM; newer versions | **done**: L0xRE 92 and llama.cpp 108 write tok/s pass; Betelgeuse and FLYX page (B-290–B-293) |
| 6 | `build-main`, `small`: Basalt main `f4f4a07` with the Inkling and Muse families; Inkling 2 Mini, Muse Glimmer 1.5 STQ 3.0 / 2.5 (47.8 GB of downloads) | smaller models that fit the card whole | **failed at start** (a Qwen4-only flag, fixed, B-297); re-run as `small-runs` |
| 7 | `tiers`: a 10 GB card, a 16 GB-RAM PC and both (memory held before each start), over NVFP4, STQ 4.0, STQ 2.5, FLYX and the small models | the tier table and `make fit` | **done**: no Qwen4 setup passes with 8.5 GiB VRAM or 7 GiB RAM; Muse STQ 3.0 passes with 7 GiB RAM at 69 write tok/s (B-298, B-299) |
| 8 | `ple-ram`, `stq4`, `loops`, `evals` | the cost of the rule with the full packs; STQ 4.0 (best KLD); v0.10.0's 40 games and accuracy | **done**: the table in RAM costs NVFP4 47%; STQ 4.0 2–9% slower writing, 2.3–2.6× slower reading; 40 of 40 games; accuracy level: **v0.10.0 is `daily`** (B-302–B-305) |
| 9 | `small-runs`, `tiers-small`, `chunks`, `tiers-gguf`, `rstrata`, `flyx2`, `aime-on` (two waiting processes start them) | the small models again; them at a context a 10 GB card holds; 4K / 2K prompt chunks for STQ 2.5; llama.cpp and L0xRE with 8.5 GiB VRAM; RustingStrata v1.8.7; FLYX with its errors logged; AIME with reasoning on again | `small-runs` **done**: Muse STQ 2.5 297, Inkling 2 Mini 236, Muse STQ 3.0 69 write tok/s, none read the SSD (B-309); `tiers-small` **done**: on a 10 GB-class card only Inkling 2 Mini loads, 122 at 64K (B-310); `chunks` **done**: STQ 2.5 with the table in RAM and 4K chunks keeps the SSD out at 652 write tok/s in 2 starts of 3 (B-313); `tiers-gguf` onward **done** by 2026-12-22 07:02 (B-316–B-344; [report 14](reports/14-2026-12-22-0644.md)) |

The 2026-12-15 queue (`queue_rest.py`) is history: its Basalt items are superseded by v0.10.0; its Strata Compact and
RAM-reserve items wait for the no-SSD answer.

## Phase 3: next, no decision needed (in this order)

0. **Memory tiers**: the best model and engine per memory size, each passing the no-SSD check
   ([research](archive/2026-12-21-research-models.md), computed). This PC as a 10 GB card (`matrix.py --hold-vram-free-gib`)
   and with 16 GB of RAM (`--hold-ram-avail-gib`); a 5090 can't be imitated. Candidates to download, in order: Muse Glimmer
   1.5 30B STQ 3.0 / 2.5 (fits a 16 GB card whole; needs Basalt main from `386cf02`), Inkling 2 Mini (Basalt NVFP4-MX8),
   Qwen4 GSQ-RCO IQ3_XXS GGUF. Disk decides how many at once (127 GB free before STQ 4.0, ~95 after).
0b. ~~**`matrix.py`: a negative read is unknown, not a pass**~~ done 2026-12-22 (B-317): a session whose server process
   ended is "not measured"; a VRAM-held run also stops if the engine overflows the hold.
0a. ~~**The no-SSD guard, live**~~ done 2026-12-22 (B-319, B-320): ~1 MiB read across every test, a 135K prompt at 6,366
   read tok/s; the guard stopped a 16K-chunk start, but after two prompts: it armed late, fixed. Open from it: `make strict` runs ~1–2 GiB
   above Basalt's RAM floor and refused one request in the run. Whether a larger `--ram-reserve-mib` or `--vision off`
   alone changes that is untested.
0c. ~~**`make strict` picks its prompt chunk**~~ done 2026-12-22 (B-323, B-328): 16K from 23 GiB available, 8K from 21.5, 4K
   below, and a start the guard stops for its chunk is made again with the next smaller one. Live 2026-12-22 04:30
   (B-340): an 8K pick at 22.3 GiB and a 16K → 8K step-down at 20.5 GiB. To do: a 16K and a 4K pick, and the
   thresholds again once more starts are logged.
0d. **Mapped-file reads (B-325)**: **done**. The check counts each server's hard page faults (B-330) and fails llama.cpp
   and L0xRE without `--lazy-mode off` by placement (B-341: llama.cpp read ~2.5 GiB of its mapped table in one cold run
   with 0 faults counted). With the table in RAM, **llama.cpp `--lazy-mode off --cache-ram 0` passes from 21.5 GiB
   available at 118 / 111 write / total tok/s** (2 of 2 starts); L0xRE needs ~24 GiB (B-342). RustingStrata reads its table on demand too,
   20 KiB of faults a generated token, no switch known: fails (B-344).
0e. **New engine versions on the GPU**: **done**. Strata v0.2.37 writes 107 tok/s at 256K and still reads the SSD
   (B-334); Betelgeuse v0.10.1 runs through its PTX, then crashes on a 1,050-token prompt (B-333); `aime-on`: v0.10.0
   scores AIME 29 of 30 and HumanEval 158 of 164 with reasoning on (B-336), after a HumanEval grader fix (B-337).
1. ~~**Basalt v0.8.0 as `serve.py`'s default too**~~ overtaken: v0.10.0 on STQ 2.5 v3 is the default everywhere (B-357).
2. **The pin-budget draft** ([draft](upstream/basalt-pin-budget.md)): v0.10.0's RAM copy on NVFP4 goes over the driver's budget and a cap fixes it (+6%,
   B-353). Rewrite the draft with that result or retire it; the default pack no longer depends on it.
3. **Re-sweep the knobs that a new engine can move**, on whichever build becomes the default: `--spec`, the CPU pool,
   the prompt-chunk thresholds (8K / 16K by free RAM), `--vram-reserve-mib`, `--prefill-cpu-share`. Also new main
   flags: `--plan-reclaim-mib`, `--kv-pool`, `--gpu-plan`, `/v1/cache/clear`.
4. **Long context on the new default**, after `recall` and `million`: recall at 556K / 697K and writing at 556K, with `/v1/cache/clear` between
   requests (tests whether earlier requests slowing a later long one goes away).
5. **Benchmark tooling debts**:
   - prompt reading stores 2 runs per size and their "median" is the mean, so one stall halves it: store 3 runs and a
     true median, and flag RAM-guard stalls per read;
   - a "benchmarks over time" chart from the progress table and every matrix (the user asked for broad views);
   - `report.py` sets for the main-vs-release sweeps.
6. **A less public accuracy set** to judge quant or engine changes: LiveCodeBench (dated problems after the model's
   cutoff) and MBPP+ first; MMLU-Pro needs `pyarrow`; GPQA Diamond needs a gated Hugging Face consent (user).
7. **The kernel-pool drift** (paged pool 5.4 → 6.3 GB in a day, taking free RAM with it): find the owner by pool tag.
   `poolmon` comes with the WDK (a large install: ask first); look for a lighter route first. After the 2026-12-15 restart the
   paged pool was back to 0.65–0.8 GB, so watch it grow from there.

## Phase 4: waiting on the user (decisions, with what each could buy)

Nothing here happens without an explicit yes. Each is documented in [TUNING](TUNING.md) or LANDSCAPE.

| Decision | What it could buy | Cost / risk |
|---|---|---|
| ~~What the no-SSD rule forbids~~ **answered 2026-12-22: everything, table included** (asked 2026-12-21): only weights placed on the SSD, or also Basalt's n-gram table read from it (31-74 KiB a generated token, reads only) | allowing the table keeps NVFP4 / STQ 4.0 at full speed on 32 GB; forbidding it leaves STQ 2.5 / 2.0 (KLD 0.166 / 0.262 against 0.072) or slower GGUF engines | reads barely wear an SSD (wear comes from writes); the table reads come to ~15 MB/s at 500 write tok/s (31 KiB a token × 500, inferred) |
| ~~Run llama.cpp on the GPU again after the blue screen of 2026-12-23~~ **answered 2026-12-23 ~11:20: yes, with `make check` passing before every test** (my reading of the answer) | the smaller models, a 10 GB card, Qwen4 on the newest llama.cpp | it could happen again: every run now leaves at least 300 MiB of the card free or is stopped (B-392) |
| Windows Update restarts at night (active hours or a pause) | a queue can run through the night: it restarted the PC at 02:31 on 2026-12-15 and changed the NVIDIA driver and BIOS | a system setting |
| ~~Delete models that fail the no-SSD rule or that nothing uses~~ **answered 2026-12-28: all eight** (Strata Balanced v3, STQ 4.0, Inkling NVFP4 / IQ4_XS / IQ3_S, Muse STQ 3.0 / IQ3_XXS, Nanbeige) | 154 GB of disk (405 GB free after) | a re-test downloads them again: [how](journal/2026-12-28.md) (B-440) |
| ~~Delete `basalt-nvfp4` too~~ **answered 2026-12-29: yes, with the two commands that read the SSD** | 34.4 GB of disk | no command with a 1M window (B-457) |
| ~~A limit of 8,192 thinking tokens in `muse` and `minicpm` by default~~ **answered 2026-12-29: no** ("what if you need more reasoning?") | – | they think as long as they want; `THINK=8192` stays for whoever wants it (B-458) |
| Delete the old `benchmark-suite` branch | one branch fewer (it is fully merged into `main`) | five links in report 11 and its PR comment point at it and would break |
| Display on the CPU's iGPU (BIOS) | frees the ~1.2 GB dwm holds plus apps' VRAM: more expert-cache slots; writing can gain at most ~10% (the CPU wait), reading more (+10–16% at a 400 / 256 MiB reserve) | a BIOS change, monitor cable to the motherboard |
| "Prefer no sysmem fallback" for `basalt.exe` (NVIDIA driver setting) | stops silent spill to shared memory under VRAM pressure | driver setting |
| Lock pages in memory (security policy) | large pages for Basalt instead of 4 KiB (`doctor.py` warns) | a local security policy change, sign-out |
| TdrDelay (registry) | guards long kernels on a display-attached GPU against the 2 s driver timeout | registry change, reboot |
| Fixed-size page file (TUNING §4) | steadier commit charge (free commit falls to 0.2–2.0 GiB while serving) | system setting, disk |
| Test QEngine 2.3.0 (disk is no longer the limit: 156 GB free on C:) | a Windows-native rival with MTP / dynamic DFlash2 and 4-bit KV; 240 / 257 tok/s on 16 GB by its own figure, below ours | a 43.7 GiB download |
| Post the three upstream drafts ([pin budget](upstream/basalt-pin-budget.md), [VRAM pressure](upstream/basalt-vram-pressure.md), [long-context RAM](upstream/basalt-long-context-ram.md)) and our community row | upstream fixes that help this PC | outward-facing; the pin-budget draft needs the re-check above first |
| RAM: 2×32 GB DDR5 | every expert in RAM with margin, 16K chunks always, a larger pinned copy, long-context writing (556K: 506 tok/s from 19.3 GiB free against 360 at 17.75) | purchase; the community table can't say how much speed it adds |
| Linux (dual boot) | no WDDM; the fastest community 5080 rows are Linux | a second OS; the community table doesn't separate OS from RAM. The scripts and pinned downloads are ready for it, serving is untested there |
| Mac (Apple silicon) (the user, 2026-12-21: "eventually", after Windows) | the same repo on a Mac: unified memory has no VRAM / RAM split, so the no-SSD rule becomes one memory budget | no engine here supports Metal yet (Basalt, Betelgeuse, FLYX are CUDA); llama.cpp has Metal builds and Strata's recent releases add Mac support (LANDSCAPE, unmeasured for Qwen4). Needs a Mac to measure; nothing to do on this PC beyond keeping the scripts portable |

## Phase 5: watching (re-check each session or when news appears)

| What | Why | Trigger to act |
|---|---|---|
| Basalt after v0.12.0 | the default engine; its next release also has to show whether `long` can leave v0.11.0 (recall at ~135K and ~346K tokens, B-470) | a new tag, or main changes kernels / placement |
| qwen4_fast after v0.4.1 | sampling and a prefix cache on main | a release with sampling on Windows |
| llama.cpp DFlash2 for Qwen4 (PR #33695) | the fallback stack's speed | merged |
| QEngine 2.3.0 | Windows-native, dynamic DFlash2, 4-bit KV; 240 / 257 tok/s on 16 GB (its own figure) | the user says yes to the download (Phase 4) |
| Strata after v0.2.44, Betelgeuse after v0.10.1, RustingStrata after v1.9.0, L0xRE after v0.2.3 | the closest rivals, all measured here | a version that can keep the n-gram table off the SSD in 32 GB, or a large gain |
| sergqwer/strata-nvfp4, ik_llama.cpp, ExLlamaV3, aktor-lab fork, TensorFold FITQ | other engines; none beats Basalt on 16 GB by its own numbers | a published 16 GB figure above ours |
| Packs: EXL3 6.08 bpw (KLD 0.036, 39 GiB), MXFP8 (KLD 0.039), GSQ-RCO IQ3_XXS, FITQ presets, a pack with a `dmtp` section | accuracy above NVFP4 (KLD 0.072), or the DMTP drafter | disk and RAM allow, or a pack with `dmtp` ships |
| Drafters: incoai long-context DFlash2, diffbot tuned MTP head | better acceptance on long or thinking text | usable from Basalt |
| `--expert-profile` (precomputed hotness), the 5060 Ti "wave-8" recipe | GPU tier choice | a profile for the stock pack |
| Public claims (732 tok/s 5070 Ti Laptop, etc.) | unverifiable so far | code or weights published |

## Phase 6: the larger picture

- **Use it every day.** The presets and [GUIDE](GUIDE.md) are the start. Open:
  restart cleanly after the RAM guard stops requests, and add the editors and chat programs the user settles on to the guide.
  Proposals first; nothing installs as a service or startup task without a yes.
- **Accuracy as a first-class number.** Today the evals are public sets that likely leaked into training. Add one less
  contaminated set (Phase 3.6) so a faster pack or engine can be judged on answers, and, if a more accurate pack
  (EXL3 6.08, MXFP8) ever fits, measure what its accuracy costs in speed.
- **Know the ceiling.** The decode timing says a window is mostly the GPU's verify pass; the CPU-held experts are
  ~10%. Beyond engine releases, the remaining big levers are hardware (RAM, the iGPU, Linux), and each is a user
  decision. Keep measuring what each would buy before anyone spends on it.
- **Keep the record whole.** Every test, its conditions and its result; every claim checked; nothing only in scratch.

## Done when

There is no fixed end: the default is re-earned by measurement each time something new ships. A phase is done when
its items are measured and recorded, and the next session starts from this file and the journal's "Next" list.
