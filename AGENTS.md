# Agent guide for locallm

Goal: run **Qwen4-35B-A3B** as fast as possible, at the best accuracy, **without reading it from the SSD**, on this one PC (RTX 5080 16 GB driving the
desktop, Core Ultra 9 285K, 32 GB RAM, Windows 11 Home), behind an OpenAI-compatible API at `http://127.0.0.1:8090/v1`.
The repo writes no engine; it pins, installs, serves, benchmarks and documents the community stacks.

## Start of a session

1. Read the latest entry in [`docs/journal/`](docs/journal/): it ends with a **Next** list, which is the queue.
   [`docs/ROADMAP.md`](docs/ROADMAP.md) is the whole plan behind that queue (now, next, waiting on the user,
   watching, the larger picture): keep it current when plans change or a phase lands.
2. Before testing anything, search [`docs/BIBLE.md`](docs/BIBLE.md) (every work item so far, dated, with its
   result): if it was done, skip it or re-run it as a new dated entry that links the old one. For a model, read its row in
   [`docs/MODELS.md`](docs/MODELS.md) first: what it measured, where it stands, why it was kept or dropped.
3. Skim [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) (best numbers so far, with conditions) and
   [`docs/LANDSCAPE.md`](docs/LANDSCAPE.md) (everything considered, and its status).
4. `git status`, `git log --oneline -10`. Work happens on **`main`** of the private repo `JacobHaig/locallm`: commit and
   push straight to `main`, no branches or pull requests (the user, 2026-12-14 22:10). The old `benchmark-suite`
   branch and PR #1 were merged into `main` that night.
5. **Check the date and the versions** (the user, 2026-12-22): `date`, then `gmake versions`. Sessions here run for days, so do it
   again whenever the date has changed, and before queueing any benchmark: pin and install what is newer first
   (`gmake install-<engine>-latest MODEL=none`), look at Basalt's main too (`gh api repos/jesdga95/basalt/commits`), and test the newest. Not
   before every single run.
6. `python scripts/doctor.py` (`gmake check`) for free VRAM/RAM/disk and which apps hold VRAM. Numbers depend on these.

## Keep the record (the user asked for this explicitly, again on 2026-12-29)

**The record has to stand on its own: models get deleted and can't just be run again.** "We need to make sure we actually have the full history of what we did
and where we think those models lie." Journal, Bible, MODELS.md and the raw data are written *with* the work, not after it, and **`gmake records` must pass before
the last push of a work item**: it finds missing journal days, Bible rows and index entries, broken links, stray empty files, and models without a verdict.

- **Models, one verdict per file.** [`docs/MODELS.md`](docs/MODELS.md) says for every model file ever pinned what it measured, where it ranks, what was *not* measured, and why
  it is in use, to test or dropped. The row is made the day the file is pinned, the verdict the day it is tested. [`docs/MODEL-RUNS.md`](docs/MODEL-RUNS.md) lists every
  run by model with the command that downloads the file again: `python scripts/records.py runs` rewrites it after each benchmark.
- **Dashboard, after every benchmark.** The user wants one page with all the numbers by category, "and I want you to maintain it over time" (2026-12-31). [`docs/dashboard.html`](docs/dashboard.html):
  name a new setup or a new pair of engine versions in `config/setups.json`, then `python scripts/records.py runs` writes the page. `gmake records` fails while it is out of date. Never edit the page by hand.
- **Journal, every day.** Append to `docs/journal/YYYY-MM-DD.md` as work happens (template in
  [`docs/journal/README.md`](docs/journal/README.md)): what was asked, what changed, every test with its conditions and
  result, what was learned, what was decided and why, problems, next steps. Add the day to the journal index.
- **Bible, every work item.** [`docs/BIBLE.md`](docs/BIBLE.md) is the transactional log the user asked for: one
  row per work item (model, pack, engine, mode, knob, test, tool, report, decision) with ID, date and time,
  conditions, result numbers, outcome (ADOPTED / BETTER, NOT ADOPTED / NO EFFECT / WORSE / FAILED / BLOCKED /
  FOUND / CORRECTED / OPEN), evidence link and "re-test when". Add the row when the item finishes, in the same
  commit as its results; a repeat is a new row that links the old ID; update the index by subject and the open
  list at the end.
- **README speed table.** The top of `README.md` ("Speed on this PC") shows the best measured read / write /
  total tok/s per framework, mode and task, reasoning off and on, plus accuracy. Update it whenever a result beats
  it or the default changes, with the date and a link to the BENCHMARKS section.
- **Every number says what it is (the user, 2026-12-14 22:35).** No bare figures: every speed is labelled **read
  tok/s** (prompt tokens ÷ seconds to the first output token), **write tok/s** ((output tokens − 1) ÷ seconds from
  the first to the last output token) or **total tok/s** (output ÷ the whole request), with the unit in the column
  header or the cell ("JSON write tok/s: 491"). Next to every result give its inputs: prompt size in tokens, output
  size in tokens, the context window the server was started with, reasoning off or on, engine, weights, mode, and free
  RAM / VRAM at start. Put time to first token next to read speeds. Lead with reading and long prompts (the user
  works at ~135K tokens of context), and say what is good (higher or lower, and against what baseline). Structure
  every results document in sections: **how to read the numbers → inputs (setup and tests) → reading results →
  writing results → accuracy → other configurations**. README's "Speed on this PC" is the model.
- **Landscape, every find.** Any engine, fork, quant, drafter, tool, tuning trick or social-media claim that comes up
  goes into `docs/LANDSCAPE.md` with link, date, status (`default` / `tested` / `installed` / `rejected` / `watch`) and
  the evidence. Nothing gets lost.
- **Benchmarks, as they happen.** Raw output into `docs/benchmarks/<date>-<name>/` (matrix.json, matrix.md, server
  logs, generated code, report.html); a dated section plus the progress table in `docs/BENCHMARKS.md`; render with
  `scripts/report.py`. Always record free VRAM before load, free RAM, and what else was running.
- **Reports in `docs/reports/`.** When a result set lands, write a short report as the next numbered file in
  [`docs/reports/`](docs/reports/) (`12-YYYY-MM-DD-HHMM.md`, …), built from the committed files with every figure
  checked against them, add it to that folder's index, and commit it to `main`. Reports 1–11 were comments on PR #1
  (merged); `scripts/save_reports.py` refreshes those copies only. No new PRs or PR comments.
- **Nothing only in scratch.** Console logs, helper scripts and data that back a result go into the repo (the run's
  benchmark folder, or `docs/archive/`), with user paths replaced by `<LOCALLM_HOME>` / `<repo>` / `<user>`. The
  agent's scratch folder is temporary.
- Commit and push to **`main`** as work lands, often, without asking (the user, 2026-12-14: "continue to make commits
  without me asking", "Make sure we keep committing frequently", "just merge right to main … Don't do pull requests,
  just do commits"). **No CI.**

## Rules

- **Nothing reads the model from the SSD while it runs** (the user, 2026-12-22: "I never want it"). Loading it once at start is fine;
  after that no weights, no n-gram table, no paging. The scripts hold the rule, don't work around it: `serve.py` refuses a setup that
  would, `ssd_guard.py` stops a server that does, and **every benchmark runs under both** (`matrix.py` has no switch for it; a stopped start
  has no result). There is no exception any more: the user had the two presets that read it, `low-ram-ssd` and `million-ssd`, deleted
  on 2026-12-29 (B-457). Don't make a new one without being asked.
- **`make check` before every test** (the user, 2026-12-23, after the blue screen: "Every time you do these tests, make sure there's always enough memory by using the
  make check command"). `scripts/memcheck.py` does it: `matrix.py` and `loopcheck.py` run `make check` for the RAM and video memory the test needs and don't start
  without them (exit 5), then stop the server when free RAM stays under 1.5 GiB or free video memory under 300 MiB (exit 3). Queues name both figures per job
  (`scripts/jobs.py`). A server started by hand for a test gets the same: `gmake check ARGS='--need-ram 5 --need-vram 11'` first.
- **Keep the newest version of each engine, not the old ones** (the user, 2026-12-22). When a newer one has been tested and works, move the
  default in `config/pins.json`, delete the older runtime folders and downloads, and drop presets and docs that need them. The pins stay, so
  an old result can be repeated. A version that beats the newest here is the one to keep, with the reason in its pin. An engine that no model on the disk needs goes too:
  Strata, RustingStrata, Betelgeuse, FLYX and qwen4_fast went on 2026-12-29 (B-456); `gmake install-<engine>` brings one back.
- **Never close or kill the user's apps.** If RAM or VRAM is short, say which apps hold it (`doctor.py`, or the
  process list) and wait or ask. Only stop the servers this repo starts: `gmake stop`, or
  `common.stop_servers()`, which stops processes whose program file is under `<LOCALLM_HOME>/runtime` and nothing else
  (the user's own `llama-server.exe` stays). Never
  kill by a command-line substring: it matched this agent's own shell twice. `scripts/ballast.py` and
  `scripts/vram_ballast.py` (RAM / VRAM held to simulate a busier desktop) are stopped through their own process
  handles, never by image name (`python.exe`).
- **No hardware or system changes without an explicit yes**: clocks, power limits, BIOS, registry (TdrDelay), driver
  settings, page file. Document the option in `docs/TUNING.md`, propose it, measure before and after once approved.
- **Don't waste disk space or downloads** (the user, 2026-12-29: "make sure we're being cautious with the amount of things that we're downloading").
  Before downloading a model, compare it on paper with the pick in MODELS.md: it must have a chance to be faster, smaller or better, fit this PC, and be testable with the memory that is normally free
  (Swift-Qwen4 was fetched, 29 GB, for a test that needs the user's programs closed: don't repeat that). One file per model, the one that fits, not three sizes. `gmake disk` shows what is there and what may go.
- **Delete a model when it isn't good enough or its testing is done** (the same message; before, every deletion was asked for). First its verdict, committed; then
  `python scripts/records.py delete MODEL`, which refuses a model that a command uses, that isn't *dropped* in MODELS.md, or whose verdict isn't committed. Still ask before deleting one that a command
  uses, that was never tested, or that isn't in `config/pins.json` (the user's own files). Disk on C: is tight; the page file can grow to 40 GB.
- Models and runtimes live in `%LOCALAPPDATA%\locallm` (override `LOCALLM_HOME`), never in the repo: it is in OneDrive.
- Every download is pinned with SHA-256 in `config/pins.json`.
- Don't put the user's name or email in requests to outside services.
- This repo has no Plane project; no Plane identifiers in PR titles.

## Machine facts and gotchas

- Port 8080 belongs to Orca: the server uses **8090**.
- **Scripts are Python (stdlib) with Makefile targets for what a person runs; they must also run on Linux. No new `.ps1`,
  `.cmd` or `.bat`** (the user, 2026-12-15). Windows-only calls go behind `common.WIN`. `.ps1` names in dated entries are
  history: same name, now `.py`. **No WSL**: nothing may need it (the user, 2026-12-29), and it isn't installed. So Linux paths can't be run here: say "not tried on Linux".
- The Makefile documents itself: `##@ Name -- note` starts a category, `target: ## text` lists a target, `## text` above
  `NAME ?= value` lists a setting (never a comment on the assignment line: make keeps the space before `#`). A new target
  for something a person runs goes in a category with its `##` line.
- GNU make here is `gmake` (Strawberry Perl). Makefile recipes use single quotes only: a double quote makes it run Git's
  `sh.exe`, and Ctrl+C then no longer reaches the server (tested 2026-12-15).
- An engine installed with `uv` shares its files with uv's cache: after deleting it, `uv cache clean <its own packages>`, never the whole cache (the user's).
- Python 3.14 with `uv`; `hf` CLI; `gh` logged in. Running `basalt.exe` by hand needs the CUDA 13 DLLs on PATH:
  `common.add_cuda13_to_path()`, or start it through `serve.py`.
- WDDM: `nvidia-smi` shows per-process VRAM as N/A; `doctor.py` reads the GPU Process Memory counters instead
  (they overlap; the sum can exceed the total).
- The card: PCIe Gen 5 ×16, Resizable BAR on, HAGS on, power limit fixed at 360 W (max = default), ~210 W used while
  generating. Generation is limited by RAM-held experts and app-held VRAM, not power or heat. Basalt computes the
  RAM-held experts **on the CPU** (15-worker pool; `pcie=0.0%` in its logs). Its "no AVX-512 ... AVX-2" warning is
  generic: NVFP4 rows run its AVX-VNNI-INT8 kernel, which this 285K has (CPUID checked). RAM: 2×16 GB DDR5-5600.
- No RTX "unlock" applies to the 5080 (see `docs/TUNING.md` §1c); don't re-research it unless something new ships.
- Basalt's community table (`benchmarks/2026-12-14-community/`, TUNING §9): this PC writes like the other ≤32 GB
  Windows RTX 5080s. Linux and bigger-RAM rows are often faster, but split by card and RAM the pattern doesn't hold
  (Windows 5070 Tis with >32 GB write less). Don't credit OS or RAM size from those rows alone.
- Basalt sizes its GPU and RAM expert tiers from free memory at start, and the drop is steep: with **≥16 GiB
  available in Windows** (≥15 with `--vision off`) every expert sits in RAM; at 13.3 GiB, 5.6 GiB went to the SSD and
  code / game / agent writing ran at 0.4–0.5×. Basalt's own "free" is ~4.3 GiB under Windows' (3.4 with vision off).
  Its RAM guard (`--ram-reserve-mib`, default 2048) stops long prompts when free RAM falls under 2 GB; 1024 with
  vision on fails to start. Check `[server] ram floor ... experts on SSD`, `loaded ... cuda0=...GiB ram=...GiB`, or the
  `placed` numbers `matrix.py` stores per session (TUNING §1b).
- Basalt pins its RAM copy of the experts only if it fits the GPU's DXGI non-local budget minus usage minus 1 GiB
  (~12.0 GiB vision on, 12.6–13.1 off). Over it, the copy stays pageable and writing drops 4.5–8.5%. Long-prompt reading
  depends on how many cache slots a prompt chunk borrows without a RAM copy (re-read from the SSD): 16K chunks borrow
  2,004 (covered from ~19.0 GiB available), 8K chunks 1,143. `serve.py` passes `--prefill 8192` below 19.0 GiB
  available and `16384` from there, plus above 19.6 GiB a larger `--ram-reserve-mib`, for every NVFP4 mode; sweeps
  that want a fixed chunk pass `--prefill N` (or `auto`, Basalt's own). 4K / 6K chunks read slower than 8K at ~17 GiB
  (32K prompts 8–17%). Each `matrix.py` session stores both facts as `sessions[].engine` (TUNING §1d).
- `serve.py`'s larger `--ram-reserve-mib` (above 19.6 GiB available) is also Basalt's RAM guard: at 5,120 MiB v0.7.3 refused
  requests with 1.9–3.4 GB free once other programs took ~4 GB (BIBLE B-263). The everyday presets
  (`start.py`) therefore pass `--ram-reserve-mib 2048`; `daily` goes down to 1024 with 2K chunks below 19.5 GiB available (B-383).
- Basalt main between releases: `scripts/build_basalt.py` builds the pinned commit (`config/pins.json` "basalt-src")
  with CUDA 13.0.2 redistributables in `%LOCALAPPDATA%\locallm\toolchain` (no system install; the system CUDA is
  12.9) and VS 2022 Build Tools, in ~3 min; `--revert <sha> --suffix x` A/Bs one commit. Main 8a71034 wrote faster
  than v0.7.3 on nearly every task (`long` +1–10%, `mtp` +0–12%) with the same answers (BENCHMARKS 2026-12-14 10:25,
  11:04); `945cafc` (8-token fused CPU gate/up) alone measured nothing. v0.12.0 is the
  default since 2026-12-31 (BENCHMARKS 2026-12-31 10:53, 12:56: Muse +17 to +22% writing, Qwen4 +12%, as many of the 694 problems right). `long` stays on v0.11.0, which is why that one is
  still installed: v0.12.0 missed the recall mark and is no faster at 346K tokens (B-470). Older versions are removed.
  Main's server needs `uv sync` in its runtime folder (pyproject + uv.lock); the build script does it.
- Engine knobs already swept (2026-12-14, LANDSCAPE "Engine knobs"): keep Basalt's auto CPU pool (15 workers);
  `--adapt-swaps`, `--suffix-draft`, `--spec 6` / `12` don't help. With reasoning on (BENCHMARKS 2026-12-14 08:48),
  `--spec 4` writes slower and `12` / `16` trade +1–6% on maths for −11 to −15% on JSON: keep 8. Keep
  `--vram-reserve-mib` at Basalt's 700: 400 or 256 run 3–16% faster only until another program takes ~300 MiB of
  VRAM, then writing falls 50–70% and the RAM guard refuses requests (`scripts/vram_ballast.py`, `matrix.py
  --vram-ballast-mib`, TUNING §1).
- Where writing time goes (`--decode-timing --wait-stats`, BENCHMARKS 2026-12-14 01:21 / 01:35): a decode window
  is ~10–12 ms, 82–84% of it the GPU's verify pass, of which ~1 ms waits for the CPU-held experts; drafting is the
  rest. So more VRAM can buy at most ~10% writing. Other pool sizes lose exactly that wait (8 workers queue, 23 add
  ~40 µs per layer). `--profile` prints nothing for single requests (multi-slot batch path only).
- Long context (`matrix.py --longctx`, BENCHMARKS 2026-12-14 02:25 / 02:41): copying 60 hashed records back is exact
  at 33K and loses whole blocks of 20 records from ~135K on (v0.7.3: mean 94% at 135K, 2 of 11 runs lost the middle block; 77% at 556K,
  28 runs, NVFP4 or int8 KV alike, int8 much slower; 82% at 697K; 59% at 839K; a third at 1.02M; BIBLE B-355). Basalt's idle slot keeps the last conversation in RAM even with its conversation cache off, and the next long read can hit the RAM guard: pass
  `--conversation-cache-min-free-mib 8192` when sending long prompts back to back. Answers in `longctx/` carry the
  prompt's seed (`bench.longctx_record` rebuilds any record); the model sometimes writes all records on one line.
  Writing at 500K+ needs free RAM: a long prompt's KV takes expert-cache slots whose experts then come from Basalt's
  RAM copy, or the SSD past it (556K: 506 tok/s from 19.3 GiB available, 360 at 17.75; the ceiling doesn't matter).
  Well past 560K, Basalt's own `--ram-reserve-mib 2048` (a larger, unpinned RAM copy) wrote 839K prompts 21% faster
  than serve.py's pin rule (318 against 263 tok/s, BENCHMARKS 03:37), but 1 request in 4 hit the RAM guard.
- The desktop's available RAM drifted from 21 to 16 GiB overnight on 2026-12-13/14 with the kernel pools at 5.4 GB
  paged / 1.8 GB nonpaged; sessions now record `kernel_paged_mib` / `kernel_nonpaged_mib`. Check them before trusting
  a "free RAM" comparison across hours.
- A Basalt start takes the commit charge from ~37 to up to 68 GiB (its private bytes plus the driver's backing for
  its VRAM); the system-managed page file grows from 18 to 31–39 GB for the start and shrinks after. Free commit
  while serving: 0.2–2.0 GiB (TUNING §4 has a fixed-size option, not applied).
- `scripts/evals.py` (or `matrix.py --evals gsm8k,humaneval,math500,aime25 [--eval-limit N] --workloads ""`):
  accuracy on GSM8K, HumanEval, MATH-500 (last `\boxed{}`, LaTeX clean-up) and AIME 2025 (30), datasets pinned in
  `config/pins.json`. HumanEval runs the model's code in `python -I` with file and process calls disabled. All are
  public (likely trained on): compare modes and knobs, not models. Every mode scores the same within noise (2026-12-14:
  GSM8K / HumanEval 93–99%, MATH-500 93–94%, AIME 12–14 of 30 with reasoning off; MATH-500 99%, AIME 27–29 with it
  on): two starts of one config differ by ~1–2% of problems, and with reasoning on (sampling) one config moves by up
  to 6 problems in 250 between runs. With reasoning on, `mtp` writes MATH-500 12–13% slower than `long` / `fast` (its
  drafts are accepted less on thinking text). Read every miss before trusting a grader: three rounds of reading
  turned 2–16 "wrong" MATH-500 answers per run right (`evals.py --regrade` rewrites saved runs; `--selftest` holds the cases).
  Use `--tag` for a repeat, or `--merge` replaces the earlier result for that config and set.
- `bench.py`'s prefill prompt overshoots its target by ~7% at 1M tokens; the agent prompt is calibrated at 668
  tokens per module.
- qwen4_fast on Windows is greedy-only and maps its n-gram table into RAM (free RAM drops ~15 GB).
- The user often has Discord, Brave, Steam, VS Code and Orca open; they hold 2–5 GB of VRAM and 5–10 GB of RAM.
- `codebase-memory-mcp` (the user's code-index tool) re-indexes this repo when files change, rewriting its ~265 MB index:
  with `docs/benchmarks/` indexed, a benchmark's log writes made it write ~17 MiB/s (~60 GB an hour) and compete for disk
  and CPU (BIBLE B-335). `.cbmignore` keeps `docs/benchmarks/` out; keep benchmark output there, not elsewhere in the repo.
- Without input the display turns off after 15 minutes and the PC sleeps after 30 (the user's settings; don't change them).
  Windows logs "entering Modern Standby" at the first; clocks don't drop there (BIBLE B-260). On 2026-12-15 01:15 a result
  file was cut off mid-write in that state, most likely by sleep, so `matrix.py` holds a power request (`scripts/awake.py`)
  and counts those entries in `sessions[].standby_events`; start queues through `awake.py` so the gaps between runs are
  covered too. Windows Update can still restart the PC at night.
- 2026-12-23 11:09: a blue screen in `nvlddmkm.sys` (0xD1) 44 minutes into a llama.cpp b13649 run with the whole card (BIBLE B-391); writing had been falling for ~8 minutes.
  That run had the fullest card of 129 (~181 MiB free; `daily` never left under 777), which may be the cause (inferred, B-392). llama.cpp may run again under the memory rule above. After a restart, read the System event log (ids 41, 1001) before starting a queue again.
  `nvlddmkm` event 153 alone is not a crash: it comes when a server is cut off while it computes (B-427). End the client first, then the server.
- Windows build 26300 since 2026-12-28 02:30 (26200 before) runs background programs on the slow cores unless they ask (B-441). llama.cpp and Basalt ask for themselves, so results of llama.cpp from both sides of
  that date compare (B-442), and Qwen4 on Basalt isn't slower either (B-465). `serve.py` asks for the rest of a server (`common.keep_full_speed`); a script that computes on the CPU itself calls `common.full_speed()`.
- `serve.py` gives a model that sits whole on the card two reading threads. With layers in RAM that costs three quarters of the writing speed (B-443), so it leaves them alone when `-ngl` is given.
- Driver 617.24 and BIOS 1.21.0 since 2026-12-15 02:44 (610.60 before): compare engines within one side of that line.
- A server's own read counter misses pages of a mapped file (a GGUF the engine maps) read back in: RustingStrata's
  counter read 0 while its hard faults came to 20 KiB a generated token, its n-gram table (BIBLE B-344). `common.server_io()` also returns the servers'
  hard page faults (`common.hard_faults`, NtQuerySystemInformation / `majflt`), and `matrix.py` and the SSD guard count
  them as reads (4 KiB each, a lower bound); `common.volume_io()` is the whole drive, every program. Faults miss reads
  too: llama.cpp b13569 read ~2.5 GiB of its mapped n-gram table in one run with 0 faults and 0 file reads (BIBLE B-341;
  `PrefetchVirtualMemory`, inferred). `--load-mode none` doesn't stop it: `--lazy-mode auto` maps tensors over 4 GiB.
  So `matrix.py` fails llama.cpp and L0xRE without `--lazy-mode off` by placement. To see what a mapping reads, evict the
  file cache (read a bigger file) and time reads of the GGUF (`docs/benchmarks/2026-12-21-basalt-010/cache_probe.py`).
- llama.cpp passes on only the reasoning efforts a model's template lists: send `"none"`, never `"off"` (it is dropped and the model runs at its
  default). Inkling can't switch reasoning off: its lowest effort still thinks (`--reasoning-budget 0` with a closing sentence stops it, `make inkling THINK=off`, B-426). A server can also go on writing tokens that carry no text; `bench.py` counts
  their time as `silent_s`. Before trusting a new model or pack, run the loop check (`scripts/loopcheck.py`, BIBLE B-388).
- Idle unload (`start.py --idle`, 15 minutes): ask Basalt's `/health` (`loaded`, `loading`) or llama.cpp's `/props` (`is_sleeping`) whether a model is loaded, never the process list: Basalt's launcher has the
  engine's file name and stays (BIBLE B-401). Every Basalt model logs "MiB of VRAM free with everything loaded" when its load ends; only Qwen4 logs prompt slots.
- Bonsai and Ornith need `--reasoning-budget` with reasoning on, or they think past any limit (B-405). MiniCPM5 cut off at a limit thinks on in its answer: give llama.cpp a closing sentence too (`LLAMA_ARG_THINK_BUDGET_MESSAGE`, B-412).
  L0xRE keeps `--reasoning-budget` from v0.3.1 on (B-447); v0.2.3 ignored it (B-436).
  Muse can't switch reasoning off ("none" is its level `low`), and Basalt ends thinking early to keep a quarter of the output for the answer unless `--answer-room 0`. To compare models with reasoning on, give them the same token limit. `muse` picks its window by the free video memory (`start.window_for`, B-403).
- Muse as a GGUF: its template has no level below `low`, so "none" would run it at `xhigh`; its pins carry `lowest_effort: "low"` (`common.lowest_effort`). llama.cpp loads a drafter for its `-md` file even with
  `--spec-type none`; `serve.py` leaves the file out then.
- To tell whether a server pages, read the per-process counters (`\Process(*)\Page Faults/sec`, `IO Read Bytes/sec`):
  the machine-wide `Pages Input/sec` also counts the user's own work (Go test runs read 2–6 MB/s each and fault
  ~12,000 pages/s; 2026-12-15 00:35). llama.cpp-based servers need `--load-mode none` here: with mmap the mapped
  file stays in their working set (BIBLE B-245).

## Commands

```
gmake | gmake models | gmake daily|muse [DRY=1] [IDLE=15] [THINK=off|8192|free] | gmake stop | gmake check | gmake claude DIR=path | gmake queue [ONLY="cpu"]   # `make` on Linux; docs/GUIDE.md
gmake bench | gmake bench-read | gmake evals | gmake selftest | gmake scrub DIR=docs/benchmarks/<run>   # ARGS="..." adds the script's flags
python scripts/start.py <preset> [--dry-run] [--engine-args="..."]   # the presets (--list)
python scripts/start.py long            # 360K window, off the SSD, ~20 GiB of RAM available
python scripts/doctor.py
gmake records | gmake disk    # is the record complete? | what takes the disk, what may go
python scripts/records.py runs | delete MODEL    # rewrite docs/MODEL-RUNS.md and docs/dashboard.html after a benchmark | delete a dropped model
gmake dashboard | gmake fit [VRAM=10 RAM=12 REASONING=off CARD=older]    # every number by category (docs/dashboard.html) | the setups that fit, as a list
python scripts/setups.py                               # its rows, and results no setup in config/setups.json uses yet
python scripts/install.py [--stack basalt|llamacpp|qwen4fast|betelgeuse|strata] [--model <pin>]
python scripts/install.py --stack basalt --version v0.8.0 --skip-model   # a pinned version (make install-basalt VERSION=v0.8.0 MODEL=none)
python scripts/pin.py --list | python scripts/pin.py <engine> latest      # make versions | make pin-<engine> VERSION=latest
make install-basalt-latest MODEL=none | make daily VERSION=latest        # pin + install the newest release | try it on a preset
python scripts/strata_setup.py --build balanced|compact --mode fast|long [--runtime strata-v0.2.31]   # Strata's run config (needs the GPU)
python scripts/serve.py [--mode long|fast|mtp|max] [--engine-args="..."] [--runtime basalt-<sha>] [--dry-run]
python scripts/serve.py --stack strata|betelgeuse|rstrata|l0xre|llamacpp|flyx [--mode fast|long]
python scripts/awake.py python <queue.py>              # keep the PC out of standby while a queue runs
python scripts/pagecheck.py [docs/benchmarks/<run>]             # can the web pages a model wrote start? (after every new model; needs Node)
python scripts/scrub.py docs/benchmarks/<dir>          # user paths out of logs, before committing them
python scripts/scrub.py --stage <file>                 # the same into git's index only, for a file a queue still writes
python scripts/build_basalt.py [--revert <commit> --suffix <name>]   # Basalt main from source -> runtime/basalt-<sha>
python scripts/bench.py --workloads all [--thinking] [--prefill 4096,32768] [--json out.json]
python scripts/matrix.py --configs nvfp4:long,nvfp4:fast [--workloads agent --no-prefill --merge] [--engine-args "..." --tag @x]
python scripts/evals.py [--evals gsm8k,humaneval,math500,aime25] [--limit 250] [--thinking]   # accuracy, against a running server
python scripts/sweep.py config/sweeps/basalt-knobs.json [--only @kn-base-1,@kn-pool8-1]   # one engine flag at a time
python scripts/ballast.py --target-avail-gib 16.5   # hold RAM (a busier desktop); sweeps take "ballast": {...}
python scripts/vram_ballast.py --mib 600            # hold VRAM; sweep variants take {"engine_args": "...", "vram_ballast_mib": N}
python scripts/report.py docs/benchmarks/<dir>/matrix.json [--extra docs/benchmarks/2026-12-12-llamacpp-iq4xs-fast.json]
```

## Where things are

| Path | What |
|---|---|
| `Makefile`, `docs/GUIDE.md` | everyday use: presets, and the walkthrough for the user |
| `scripts/` | start (presets), ssd_guard, claude_local, doctor, install, build_basalt, build_betelgeuse, strata_setup, serve, bench, evals, matrix, sweep, report, ballast, vram_ballast, awake, scrub, records, setups, figures, dashboard, save_reports, common |
| `config/pins.json` | every runtime and model download, pinned |
| `config/sweeps/` | engine-flag sweeps run by `scripts/sweep.py` |
| `config/setups.json`, `docs/dashboard.html` | the dashboard and what is typed in for it: the setups, each with its results in `docs/benchmarks/`, the leaderboard scores, and the pairs of engine versions. The rest comes from the stored results |
| `docs/STACKS.md` | per-stack facts and the posted claims, checked |
| `docs/TUNING.md` | Windows / VRAM / RAM / GPU tuning, and the RTX "unlock" options |
| `docs/BENCHMARKS.md` | dated results and the progress table |
| `docs/LANDSCAPE.md` | every framework, library, quant, drafter and claim considered |
| `docs/MODELS.md`, `docs/MODEL-RUNS.md` | one verdict per model file, and every run by model (`scripts/records.py`) |
| `docs/BIBLE.md` | every work item so far, in order, with its outcome and evidence; index by subject; open items |
| `docs/ROADMAP.md` | the whole plan: done, now, next, waiting on the user, watching, the larger picture |
| `docs/journal/` | one file per day |
| `docs/reports/` | the reports: 1–11 posted on PR #1 (merged; `scripts/save_reports.py`), 12 on written here directly |
| `docs/archive/` | working logs, data and one-off helper scripts not tied to one benchmark folder, with an index |
| `docs/benchmarks/` | raw data, logs, generated games, HTML reports |
