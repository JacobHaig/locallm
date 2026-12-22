# Roadmap

The whole plan, large picture first: where the project stands, what runs next, what waits on a decision from the
user, and what is only being watched. The day-to-day queue lives at the end of the latest
[journal](journal/) entry ("Next"); this file is the map that queue comes from. Update both when work lands or
plans change. Last updated: **2026-12-22 14:35** (Eastern).

**Status: ready to use; the 2026-12-21 queue is done** (Basalt v0.10.0, the no-SSD rule, new engines; [report 14](reports/14-2026-12-22-0644.md)), and the 2026-12-22 queue measures Basalt main 431e079 and llama.cpp b13633. For everyday use:
`gmake daily` (Basalt v0.10.0 since 2026-12-21; `make` on Linux), explained in [GUIDE](GUIDE.md). Any engine version installs with
`make install-<engine> VERSION=...` ([DEPENDENCIES](../DEPENDENCIES.md) lists what a clone needs). `serve.py` without options
still starts v0.7.3.

**The user's rule since 2026-12-21: no weights read from the SSD while writing.** Measured: Basalt as started here reads
its n-gram table from the SSD (31-74 KiB a generated token, no writes); with the table in RAM, NVFP4 and STQ 4.0 put 4.9-6.7
GiB of experts on the SSD on this 32 GB PC (BIBLE B-278, B-282). Which of these the rule forbids is the user's call
(Phase 4).

## The goal

Qwen4-35B-A3B on this one PC (RTX 5080 16 GB driving the desktop, Core Ultra 9 285K, 32 GB RAM, Windows 11), behind
an OpenAI-compatible API at `http://127.0.0.1:8090/v1`, **writing and reading as fast as the machine allows without
giving up accuracy**, with every claim measured here and every step written down. The repo writes no engine: it
pins, installs, serves, benchmarks and documents the community stacks, and switches the default whenever something
measures better at equal accuracy.

## Where it stands (2026-12-15)

| | Now | How we know |
|---|---|---|
| For everyday use | `make daily`: Basalt v0.10.0 · stock NVFP4 pack · 256K context, with its chat page (since 2026-12-21) | [GUIDE](GUIDE.md) |
| Benchmark default | Basalt v0.7.3 · stock NVFP4 pack · `long` (256K context, DFlash2 drafter) via `scripts/serve.py` | [BENCHMARKS](BENCHMARKS.md) |
| Writing, reasoning off (tok/s, median of starts) | prose 210 · code 419 · JSON 491 · edit 732 · 3D game 428 (v0.7.3, apps open, 16–17 GiB free) | 2026-12-14 10:25 |
| The same on 2026-12-15 (NVIDIA driver 617.24, 22.5 GiB free, one start) | prose 215 · code 431 · JSON 573 · edit 818 · game 494 write tok/s; a 135,185-token prompt at 20,415 read tok/s (6.6 s) | 2026-12-15 19:35 |
| Basalt v0.8.0, the next default if it holds up (one start, 18.5 GiB free) | prose 227 · code 459 · JSON 581 · edit 830 · game 479 write tok/s; a 135,184-token prompt at 20,010 read tok/s (6.8 s); 1 of 3 games looped | 2026-12-15 19:35 |
| A coding task with a 137,600-token codebase | Basalt v0.8.0: first word after 6.6 s, 529 write tok/s, 12.9 s in all. Strata v0.2.32: 30.1 s, 58, 95 s | 2026-12-15 19:35 |
| Rivals | Strata v0.2.32 (Balanced) reads ~4× and writes 4–15× slower at 256K; Betelgeuse, the fastest GGUF engine, reads ~3× and writes 2.4–3.3× slower; same accuracy | 2026-12-15 00:19 / 19:35 / 20:28 |
| Writing on Basalt main 8a71034 (built here) | prose 214 · code 423 · JSON 538 · edit 758 · game 452: 1–10% faster, same answers | 2026-12-14 10:25 / 11:04 |
| Prompt reading | ~16,000 tok/s at 23K and 135K; 19,259 at 135K with 19.5 GiB free; 5,643 at 1.02M (`max`) | Progress table |
| Accuracy (right answers) | GSM8K / HumanEval 93–99%, MATH-500 93–94%, AIME 2025 12–14 / 30 with reasoning off; MATH-500 99%, AIME 27–29 / 30 with it on; every mode the same within noise | 2026-12-14 evals |
| Long context | v0.7.3, mean recall: exact at 33K, 94% at 135K (2 of 11 runs lost a block), 77% at 556K, 59% at 839K, a third at 1.02M; v0.10.0 being measured | 2026-12-22 16:38 |
| Where the time goes | a decode window is ~10–12 ms, 82–84% of it the GPU's verify pass; the CPU-held experts cost ~10% | 2026-12-14 01:21 |
| What limits it most | free RAM at start (every expert in RAM only from ~16 GiB available) and VRAM held by the desktop and apps (~1–2 GB) | TUNING §1, §1b |

From the first day to now: prose 65 → 214, code 111 → 423, JSON 125 → 538, edit 133 → 758 tok/s, prompt reading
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
- Every PowerShell script replaced by a Python one behind a Makefile, so the repo also runs on Linux (the installs were tried in
  WSL; serving there wasn't). `make` lists the targets by category: servers, everyday, measure (`bench-read` for the
  ~135K-token read), install and build, upkeep (2026-12-17).
- Record: journal per day, the Bible, LANDSCAPE, BENCHMARKS, reports 1–12 in `docs/reports/`, working files archived.

## Phase 2: now (the 2026-12-22 queue)

```
gmake queue                  # all of it; gmake queue ONLY=strict runs one part (docs/benchmarks/2026-12-22-basalt-main/queue.py)
```

| Order | Step | Why | State |
|---:|---|---|---|
| 1 | `build`: Basalt main 431e079 (2026-12-22, 584 commits after v0.10.0), Qwen4 only | NVFP4 decode kernels, DFlash2 on WDDM, STQ CPU tasks (B-345) | **done** in 2.9 min |
| 2 | `strict`: main against v0.10.0 on `make strict`'s setup (STQ 2.5, table in RAM, 4K chunks), two starts each | is main faster without the SSD? | **done**: +2–3% writing, same reading and accuracy (B-348) |
| 3 | `daily`: the same on `make daily`'s setup (NVFP4) | is main faster for everyday use? | **done**: +8% writing, but one of 12 games looped (B-349); 1 of 40 in `loops` (B-351): stays on v0.10.0 |
| 4 | `llamacpp`: b13633 against b13569, the table in RAM at 21.5 GiB available | the GGUF setup that passes the no-SSD check, and the 3080's engine | queued; skipped below 22 GiB available |
| 5 | `million`: v0.10.0 against v0.8.0 at 1M context | the last preset on v0.8.0; if v0.10.0 holds up, v0.8.0 goes (B-347) | v0.10.0 refused the 1M prompt once (B-352) and finished it twice since, capped and uncapped (B-354) |
| 6 | `budget`, `cap`: `daily` with v0.10.0's RAM copy capped at 11.5 GiB so it page-locks | the likely reason main is faster on the same PC | **`budget` done**: +6% writing (B-353); `cap` repeats it, and at 17 GiB available |
| 7 | `recall`: 60 records copied back from ~135K and ~556K tokens, v0.10.0 against v0.7.3, 8 runs each | never tested after v0.7.3 at the user's prompt size (B-355); before v0.7.3 is removed | queued |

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
1. **Basalt v0.8.0 as `serve.py`'s default too** (above), if it wins: `install.py`, `serve.py`, README, and a re-check of the
   prompt-chunk and RAM-reserve rules, which were measured on v0.7.3.
2. **The pin-budget question on v0.8.0**: its 45% roof changes how much of the RAM copy Basalt page-locks. Re-check
   [the draft](upstream/basalt-pin-budget.md) against the v0.8.0 logs and `queue-7`'s result, then rewrite or retire it.
3. **Re-sweep the knobs that a new engine can move**, on whichever build becomes the default: `--spec`, the CPU pool,
   the prompt-chunk thresholds (8K / 16K by free RAM), `--vram-reserve-mib`, `--prefill-cpu-share`. Also new main
   flags: `--plan-reclaim-mib`, `--kv-pool`, `--gpu-plan`, `/v1/cache/clear`.
4. **Long context on the new default**: recall at 556K / 697K and writing at 556K, with `/v1/cache/clear` between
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
| **What the no-SSD rule forbids** (2026-12-21): only weights placed on the SSD, or also Basalt's n-gram table read from it (31-74 KiB a generated token, reads only) | allowing the table keeps NVFP4 / STQ 4.0 at full speed on 32 GB; forbidding it leaves STQ 2.5 / 2.0 (KLD 0.166 / 0.262 against 0.072) or slower GGUF engines | reads barely wear an SSD (wear comes from writes); the table reads come to ~15 MB/s at 500 write tok/s (31 KiB a token × 500, inferred) |
| Switch `serve.py`'s default to Basalt v0.8.0 now, before its tests (the `daily` preset already uses it) | in one start each: +1–16% writing on five of six tasks, −3% on the game; the read tests came out 2–11% slower, from 4 GiB less free RAM | 1 of 3 games looped to the token limit (v0.7.3: 1 of 234); the 40-game test hasn't run |
| Windows Update restarts at night (active hours or a pause) | a queue can run through the night: it restarted the PC at 02:31 on 2026-12-15 and changed the NVIDIA driver and BIOS | a system setting |
| Delete what is no longer used | ~3.4 GB: qwen4_fast (1.7), old Basalt main builds (0.8), downloads (0.9), and 30 GB for the shared GGUF file or 41 GB for Strata's Balanced pack once their tests are closed | a later re-test downloads them again |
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
| Basalt after v0.8.0 | the default engine | a new tag, or main changes kernels / placement |
| qwen4_fast after v0.4.1 | sampling and a prefix cache on main | a release with sampling on Windows |
| llama.cpp DFlash2 for Qwen4 (PR #33695) | the fallback stack's speed | merged |
| QEngine 2.3.0 | Windows-native, dynamic DFlash2, 4-bit KV; 240 / 257 tok/s on 16 GB (its own figure) | the user says yes to the download (Phase 4) |
| Strata after v0.2.32, Betelgeuse after v0.10.0 | the closest rivals, both measured here | a new version that claims a large gain on a 16 GB card |
| sergqwer/strata-nvfp4, ik_llama.cpp, ExLlamaV3, aktor-lab fork, TensorFold FITQ | other engines; none beats Basalt on 16 GB by its own numbers | a published 16 GB figure above ours |
| Packs: EXL3 6.08 bpw (KLD 0.036, 39 GiB), MXFP8 (KLD 0.039), GSQ-RCO IQ3_XXS, FITQ presets, a pack with a `dmtp` section | accuracy above NVFP4 (KLD 0.072), or the DMTP drafter | disk and RAM allow, or a pack with `dmtp` ships |
| Drafters: incoai long-context DFlash2, diffbot tuned MTP head | better acceptance on long or thinking text | usable from Basalt |
| `--expert-profile` (precomputed hotness), the 5060 Ti "wave-8" recipe | GPU tier choice | a profile for the stock pack |
| Public claims (732 tok/s 5070 Ti Laptop, etc.) | unverifiable so far | code or weights published |

## Phase 6: the larger picture

- **Use it every day.** The presets and [GUIDE](GUIDE.md) are the start. Open: pick `daily` or `low-ram` by free RAM by itself,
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
