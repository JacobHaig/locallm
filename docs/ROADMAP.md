# Roadmap

The whole plan, large picture first: where the project stands, what runs next, what waits on a decision from the
user, and what is only being watched. The day-to-day queue lives at the end of the latest
[journal](journal/) entry ("Next"); this file is the map that queue comes from. Update both when work lands or
plans change. Last updated: **2026-12-14 21:30** (Eastern).

## The goal

Qwen4-35B-A3B on this one PC (RTX 5080 16 GB driving the desktop, Core Ultra 9 285K, 32 GB RAM, Windows 11), behind
an OpenAI-compatible API at `http://127.0.0.1:8090/v1`, **writing and reading as fast as the machine allows without
giving up accuracy**, with every claim measured here and every step written down. The repo writes no engine: it
pins, installs, serves, benchmarks and documents the community stacks, and switches the default whenever something
measures better at equal accuracy.

## Where it stands (2026-12-14)

| | Now | How we know |
|---|---|---|
| Default stack | Basalt v0.7.3 · stock NVFP4 pack · `long` (256K context, DFlash2 drafter) via `scripts/serve.ps1` | [BENCHMARKS](BENCHMARKS.md) |
| Writing, reasoning off (tok/s, median of starts) | prose 210 · code 419 · JSON 491 · edit 732 · 3D game 428 (v0.7.3, apps open, 16–17 GiB free) | 2026-12-14 10:25 |
| Writing on Basalt main 8a71034 (built here) | prose 214 · code 423 · JSON 538 · edit 758 · game 452: 1–10% faster, same answers | 2026-12-14 10:25 / 11:04 |
| Prompt reading | ~16,000 tok/s at 23K and 135K; 19,259 at 135K with 19.5 GiB free; 5,643 at 1.02M (`max`) | Progress table |
| Accuracy (right answers) | GSM8K / HumanEval 93–99%, MATH-500 93–94%, AIME 2025 12–14 / 30 with reasoning off; MATH-500 99%, AIME 27–29 / 30 with it on; every mode the same within noise | 2026-12-14 evals |
| Long context | exact recall to 135K, ~98% at 556K, then falls (82% at 697K, a median 65% at 839K, a third at 1.02M) | 2026-12-14 02:25 – 03:58 |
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

## Phase 1: done (2026-12-12 to 2026-12-14)

- Benchmark suite: `bench.py` (six workloads, prompt reading to 1M, long-context recall), `matrix.py`, `sweep.py`,
  `report.py` (HTML reports), `evals.py` (GSM8K, HumanEval, MATH-500, AIME 2025, with an audited grader),
  `ballast.py` / `vram_ballast.py` (simulate a busier desktop), `doctor.ps1`.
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
- Record: journal per day, LANDSCAPE, BENCHMARKS, 11 reports on PR #1 (saved in `docs/reports/`), working files
  archived.

## Phase 2: now

| Item | State |
|---|---|
| **GGUF engine head-to-head** (the user's posts, 2026-12-14): llama.cpp b12977, RustingStrata v1.8.5, L0xRE-Runtime v0.1.8.1, Betelgeuse v0.10.0 (built here for sm_120), Strata v0.2.31, all on Unsloth UD-IQ4_XS at 64K; the six workloads, reasoning off and on, 4K / 32K / 60K reads, 50 MATH-500 | running from 22:11: llama.cpp (reasoning off done; reasoning on ran paging, 1.7–3.2 GB available, re-run when RAM allows), then `gguf-h2h/queue-2.ps1`: Strata's download and the Betelgeuse build in the gap, then RustingStrata, L0xRE and Betelgeuse, each start waiting for 14 GiB available (the desktop held ~10 GiB free without a server at 22:45) |
| **Strata against Basalt** (the user: "they compete … test both with the most updated versions") | Strata v0.2.31 on its own Balanced-v3 pack (24.9 GB, QAT, MTP sidecar), downloading; then interleaved starts against Basalt NVFP4 `long` (v0.7.3 and main c2fe821) with the same RAM gate, speed and MATH-500; Strata on the GGUF too (the head-to-head row) |
| **Free writing with a ~135K-token codebase** (the user works at ~135,000 tokens of context, 2026-12-14 22:35) | the agent task with `--agent-context 135000` on Basalt `long` (v0.7.3), reasoning off and on: read tok/s and time to first token for the 135K prompt, then write and total tok/s for the code it writes; needs a start with ≥16 GiB available; after Strata |
| **Basalt main c2fe821** (65 commits past 8a71034): faster NVFP4 prompt-reading attention (`693b8c0`), a new NVFP4 MoE tile kernel for compact GPUs (`0409074`), a 45% roof on the page-locked RAM copy and lend regions kept under it (`85e7f98`…`df43581`), tiered VRAM slots (`4864ded`), faster prefix hashing (`9f5a8d5`) | built (21:27); its sweep (`basalt-main2.json`) waits until the GGUF engines and Strata are done, then runs against v0.7.3 and 8a71034, `long`, reasoning off and on, 32K / 128K reads, 50 MATH-500 problems; `mtp` after if `long` gains |
| **Basalt v0.7.4** | not released (checked 21:13; v0.7.3 of 2026-12-11 is the newest tag). Check every session. |
| Desktop RAM | 6.5–17 GB available through the evening with the user's apps running; Basalt sweeps wait for ≥16.3 GiB, the GGUF engines for 14 (with mmap, llama.cpp paged at 10.6) |
| Disk | 209 GB free on C: from 22:23 (the user removed games) |

## Phase 3: next, no decision needed (in this order)

1. **Basalt main c2fe821 sweep** (above). If it beats v0.7.3 and 8a71034 again: say so, and keep v0.7.3 the default
   until a release unless the user asks to switch.
2. **The pin-budget question on main**: the 45% roof changes how much of the RAM copy Basalt page-locks. Re-check
   [the draft](upstream/basalt-pin-budget.md) against c2fe821's logs; the full re-test needs a start with ≥19.6 GiB
   available. Rewrite or retire the draft by what main does now.
3. **v0.7.4 when it ships**: install pinned, A/B against v0.7.3 (and main) on `long` and `mtp`, reasoning off and on,
   with MATH-500; switch the default if it is faster and as accurate; update `serve.ps1` if its flags changed.
4. **Re-sweep the knobs that a new engine can move**, on whichever build becomes the default: `--spec`, the CPU pool,
   the prompt-chunk thresholds (8K / 16K by free RAM), `--vram-reserve-mib`, `--prefill-cpu-share`. Also new main
   flags: `--plan-reclaim-mib`, `--kv-pool`, `--gpu-plan`, `/v1/cache/clear`.
5. **Long context on the new default**: recall at 556K / 697K and writing at 556K, with `/v1/cache/clear` between
   requests (tests whether earlier requests slowing a later long one goes away).
6. **Benchmark tooling debts**:
   - prompt reading stores 2 runs per size and their "median" is the mean, so one stall halves it: store 3 runs and a
     true median, and flag RAM-guard stalls per read;
   - a "benchmarks over time" chart from the progress table and every matrix (the user asked for broad views);
   - `report.py` sets for the main-vs-release sweeps.
7. **A less public accuracy set** to judge quant or engine changes: LiveCodeBench (dated problems after the model's
   cutoff) and MBPP+ first; MMLU-Pro needs `pyarrow`; GPQA Diamond needs a gated Hugging Face consent (user).
8. **The kernel-pool drift** (paged pool 5.4 → 6.3 GB in a day, taking free RAM with it): find the owner by pool tag.
   `poolmon` comes with the WDK (a large install: ask first); look for a lighter route first.
9. **Report 12** in `docs/reports/`: the `945cafc` refutation, `mtp` on main, c2fe821, the GGUF head-to-head, the saved records.

## Phase 4: waiting on the user (decisions, with what each could buy)

Nothing here happens without an explicit yes. Each is documented in [TUNING](TUNING.md) or LANDSCAPE.

| Decision | What it could buy | Cost / risk |
|---|---|---|
| Switch the default to Basalt main now | +1–10% writing (`long`), +0–12% (`mtp`), measured | unreleased code; in 15 starts of main builds the only refusals came from the RAM guard (the desktop's RAM) |
| Display on the CPU's iGPU (BIOS) | frees the ~1.2 GB dwm holds plus apps' VRAM: more expert-cache slots; writing can gain at most ~10% (the CPU wait), reading more (+10–16% at a 400 / 256 MiB reserve) | a BIOS change, monitor cable to the motherboard |
| "Prefer no sysmem fallback" for `basalt.exe` (NVIDIA driver setting) | stops silent spill to shared memory under VRAM pressure | driver setting |
| Lock pages in memory (security policy) | large pages for Basalt instead of 4 KiB (`doctor.ps1` warns) | a local security policy change, sign-out |
| TdrDelay (registry) | guards long kernels on a display-attached GPU against the 2 s driver timeout | registry change, reboot |
| Fixed-size page file (TUNING §4) | steadier commit charge (free commit falls to 0.2–2.0 GiB while serving) | system setting, disk |
| Free disk on C: (51 GB free; the page file can grow to 40 GB) | lets QEngine 2.3.0 (43.7 GiB checkpoint, MTP / dynamic DFlash2, 4-bit KV) be tested | the user's files |
| Post the three upstream drafts ([pin budget](upstream/basalt-pin-budget.md), [VRAM pressure](upstream/basalt-vram-pressure.md), [long-context RAM](upstream/basalt-long-context-ram.md)) and our community row | upstream fixes that help this PC | outward-facing; the pin-budget draft needs the re-check above first |
| RAM: 2×32 GB DDR5 | every expert in RAM with margin, 16K chunks always, a larger pinned copy, long-context writing (556K: 506 tok/s from 19.3 GiB free against 360 at 17.75) | purchase; the community table can't say how much speed it adds |
| Linux (dual boot) | no WDDM; the fastest community 5080 rows are Linux | a second OS; the community table doesn't separate OS from RAM |

## Phase 5: watching (re-check each session or when news appears)

| What | Why | Trigger to act |
|---|---|---|
| Basalt releases and main | the default engine; main has moved 571 commits since v0.7.3 | a tag (Phase 3.3), or main changes kernels / placement |
| qwen4_fast after v0.4.1 | sampling and a prefix cache on main | a release with sampling on Windows |
| llama.cpp DFlash2 for Qwen4 (PR #33695) | the fallback stack's speed | merged |
| QEngine 2.3.0 | Windows-native, dynamic DFlash2, 4-bit KV; 240 / 257 tok/s on 16 GB (its own figure) | disk freed (Phase 4) |
| Strata, sergqwer/strata-nvfp4, ik_llama.cpp, ExLlamaV3, aktor-lab fork, TensorFold FITQ | other engines; none beats Basalt on 16 GB by its own numbers | a published 16 GB figure above ours |
| Packs: EXL3 6.08 bpw (KLD 0.036, 39 GiB), MXFP8 (KLD 0.039), GSQ-RCO IQ3_XXS, FITQ presets, a pack with a `dmtp` section | accuracy above NVFP4 (KLD 0.072), or the DMTP drafter | disk and RAM allow, or a pack with `dmtp` ships |
| Drafters: incoai long-context DFlash2, diffbot tuned MTP head | better acceptance on long or thinking text | usable from Basalt |
| `--expert-profile` (precomputed hotness), the 5060 Ti "wave-8" recipe | GPU tier choice | a profile for the stock pack |
| Public claims (732 tok/s 5070 Ti Laptop, etc.) | unverifiable so far | code or weights published |

## Phase 6: the larger picture

- **Use it every day.** The server should be something to rely on, not only benchmark: pick the mode by free RAM at
  start (as the prompt chunk is), restart cleanly after the RAM guard stops requests, and document client setups
  (editors, chat UIs) against `:8090`. Proposals first; nothing installs as a service or startup task without a yes.
- **Accuracy as a first-class number.** Today the evals are public sets that likely leaked into training. Add one less
  contaminated set (Phase 3.7) so a faster pack or engine can be judged on answers, and, if a more accurate pack
  (EXL3 6.08, MXFP8) ever fits, measure what its accuracy costs in speed.
- **Know the ceiling.** The decode timing says a window is mostly the GPU's verify pass; the CPU-held experts are
  ~10%. Beyond engine releases, the remaining big levers are hardware (RAM, the iGPU, Linux), and each is a user
  decision. Keep measuring what each would buy before anyone spends on it.
- **Keep the record whole.** Every test, its conditions and its result; every claim checked; nothing only in scratch.

## Done when

There is no fixed end: the default is re-earned by measurement each time something new ships. A phase is done when
its items are measured and recorded, and the next session starts from this file and the journal's "Next" list.
