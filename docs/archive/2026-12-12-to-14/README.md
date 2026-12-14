# Working files, 2026-12-12 to 2026-12-14

Files from the agent's temporary scratch folder that weren't in the repo yet, saved on 2026-12-14 so nothing is lost
when that folder is cleared. User paths are replaced with `<LOCALLM_HOME>`, `<repo>`, `<scratch>` and `<user>`. The
dated sections in [`../../BENCHMARKS.md`](../../BENCHMARKS.md) and the [journal](../../journal/) tell the story; these
are the raw material behind it. Times are local (Eastern).

Left out on purpose:

- Logs already committed in a benchmark folder (36 of them: console and memory logs, matched line for line apart
  from paths).
- Pages and repositories downloaded from upstream projects (Basalt, llama.cpp, qwen4_fast, QEngine, Unsloth, NVIDIA's
  CUDA manifest, Basalt's community runs): they are linked and pinned in [`LANDSCAPE.md`](../../LANDSCAPE.md) and
  `config/pins.json`, and they are not ours to copy.
- The datasets (MATH-500, AIME 2025): pinned in `config/pins.json`.
- `dxdiag.txt` and two process lists: they hold the machine's name and the user's open programs; the hardware facts
  are in [`TUNING.md`](../../TUNING.md).
- Screenshots and HTML previews of reports that are committed, report drafts (the posted copies are in
  [`../../reports/`](../../reports/)), BENCHMARKS drafts already merged, and mid-run snapshots of committed matrices.

## Logs

Console output of runs whose data is committed in the linked folder.

| File | Time | What | Data |
|---|---|---|---|
| [`2026-12-12-install.log`](console/2026-12-12-install.log) | 2026-12-12 12:02 | `install.ps1`: Basalt release and the STQ 3.0 pack |  |
| [`2026-12-12-basalt-stq30-serve.log`](console/2026-12-12-basalt-stq30-serve.log) | 2026-12-12 12:16 | first Basalt start, STQ 3.0 pack, `fast` | [`2026-12-12-basalt-stq30-fast.json`](../../benchmarks/2026-12-12-basalt-stq30-fast.json) |
| [`2026-12-12-install-gguf.log`](console/2026-12-12-install-gguf.log) | 2026-12-12 12:26 | `install.ps1 -Stack llamacpp`: llama.cpp and the IQ4_XS GGUF |  |
| [`2026-12-12-llamacpp-fit-auto.log`](console/2026-12-12-llamacpp-fit-auto.log) | 2026-12-12 12:38 | llama-server with automatic layer fit |  |
| [`2026-12-12-llamacpp-nmax2.log`](console/2026-12-12-llamacpp-nmax2.log) | 2026-12-12 12:39 | llama-server, second try |  |
| [`2026-12-12-llamacpp-cache.log`](console/2026-12-12-llamacpp-cache.log) | 2026-12-12 12:39 | llama-server, cache try |  |
| [`2026-12-12-llamacpp-serve.log`](console/2026-12-12-llamacpp-serve.log) | 2026-12-12 12:42 | llama.cpp IQ4_XS `fast` start used for the first numbers | [`2026-12-12-llamacpp-iq4xs-fast.json`](../../benchmarks/2026-12-12-llamacpp-iq4xs-fast.json) |
| [`2026-12-13-probe-basalt.log`](console/2026-12-13-probe-basalt.log) | 2026-12-13 15:53 | `serve.ps1` start with 13.5 GiB VRAM free (low-VRAM warnings) |  |
| [`2026-12-13-matrix-basalt-stq30.log`](console/2026-12-13-matrix-basalt-stq30.log) | 2026-12-13 16:18 | matrix console, Basalt STQ 3.0 `fast` | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-qwen4fast-download.log`](console/2026-12-13-qwen4fast-download.log) | 2026-12-13 16:28 | qwen4_fast IQ3_XXS download |  |
| [`2026-12-13-qwen4fast-serve-1.log`](console/2026-12-13-qwen4fast-serve-1.log) | 2026-12-13 16:31 | qwen4_fast start tries (1 of 5) | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-qwen4fast-serve-2.log`](console/2026-12-13-qwen4fast-serve-2.log) | 2026-12-13 16:32 | qwen4_fast start tries (2 of 5) | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-qwen4fast-serve-3.log`](console/2026-12-13-qwen4fast-serve-3.log) | 2026-12-13 16:33 | qwen4_fast start tries (3 of 5) | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-qwen4fast-serve-4.log`](console/2026-12-13-qwen4fast-serve-4.log) | 2026-12-13 16:33 | qwen4_fast start tries (4 of 5) | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-qwen4fast-serve-5.log`](console/2026-12-13-qwen4fast-serve-5.log) | 2026-12-13 16:34 | qwen4_fast start tries (5 of 5) | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-nvfp4-download.log`](console/2026-12-13-nvfp4-download.log) | 2026-12-13 16:34 | NVFP4 pack download |  |
| [`2026-12-13-matrix-qwen4fast.log`](console/2026-12-13-matrix-qwen4fast.log) | 2026-12-13 16:41 | matrix console, qwen4_fast `fast` | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-matrix-nvfp4.log`](console/2026-12-13-matrix-nvfp4.log) | 2026-12-13 16:56 | matrix console, NVFP4 modes | [`2026-12-13-matrix`](../../benchmarks/2026-12-13-matrix) |
| [`2026-12-13-serve-calib.log`](console/2026-12-13-serve-calib.log) | 2026-12-13 17:09 | start used to calibrate the agent prompt (tokens per module) |  |
| [`2026-12-13-matrix-agent.log`](console/2026-12-13-matrix-agent.log) | 2026-12-13 17:17 | agent run that waited for 17 GiB free RAM (12.3 available) |  |
| [`2026-12-13-desk.log`](console/2026-12-13-desk.log) | 2026-12-13 20:52 | NVFP4 `long` with the desktop as used | [`2026-12-13-desktop`](../../benchmarks/2026-12-13-desktop) |
| [`2026-12-13-desk-sweep.log`](console/2026-12-13-desk-sweep.log) | 2026-12-13 21:11 | sweep @base / @novis / @rr1024 / @novis-rr1024 / @base2 | [`2026-12-13-desktop`](../../benchmarks/2026-12-13-desktop) |
| [`2026-12-13-placement-ab.log`](console/2026-12-13-placement-ab.log) | 2026-12-13 21:15 | A/B @base / @novis, 3 rounds | [`2026-12-13-desktop`](../../benchmarks/2026-12-13-desktop) |
| [`2026-12-13-desk-full.log`](console/2026-12-13-desk-full.log) | 2026-12-13 21:23 | NVFP4 `long`, all workloads, desktop as used | [`2026-12-13-desktop`](../../benchmarks/2026-12-13-desktop) |
| [`2026-12-13-prefill-share.log`](console/2026-12-13-prefill-share.log) | 2026-12-13 21:37 | `--prefill-cpu-share` sweep | [`2026-12-13-tuning`](../../benchmarks/2026-12-13-tuning) |
| [`2026-12-13-prefill-chunk.log`](console/2026-12-13-prefill-chunk.log) | 2026-12-13 21:43 | prompt chunk with CPU share 0 | [`2026-12-13-tuning`](../../benchmarks/2026-12-13-tuning) |
| [`2026-12-13-read-ab.log`](console/2026-12-13-read-ab.log) | 2026-12-13 22:00 | prompt reading A/B: base, 16K chunk, vision off, 3 rounds | [`2026-12-13-tuning`](../../benchmarks/2026-12-13-tuning) |
| [`2026-12-13-chunk-mid.log`](console/2026-12-13-chunk-mid.log) | 2026-12-13 22:18 | chunk auto / 16K / 24K / 32K, 3 rounds | [`2026-12-13-tuning`](../../benchmarks/2026-12-13-tuning) |
| [`2026-12-13-pin-fit.log`](console/2026-12-13-pin-fit.log) | 2026-12-13 22:35 | pinned RAM copy: auto, 16K, 16K + RAM reserve 3K / 4K, 3 rounds | [`2026-12-13-tuning`](../../benchmarks/2026-12-13-tuning) |
| [`2026-12-13-newdef.log`](console/2026-12-13-newdef.log) | 2026-12-13 22:42 | first start on the new `serve.ps1` defaults | [`2026-12-13-tuning`](../../benchmarks/2026-12-13-tuning) |
| [`2026-12-13-chunk-busy-desktop.log`](console/2026-12-13-chunk-busy-desktop.log) | 2026-12-13 23:34 | @bd: chunk sizes with RAM held to a busier desktop, 3 rounds | [`2026-12-13-chunk-by-ram`](../../benchmarks/2026-12-13-chunk-by-ram) |
| [`2026-12-14-chunk-18gib.log`](console/2026-12-14-chunk-18gib.log) | 2026-12-14 00:30 | @c18: 16K vs 8K chunks at ~18 GiB, 3 rounds | [`2026-12-13-chunk-by-ram`](../../benchmarks/2026-12-13-chunk-by-ram) |
| [`2026-12-14-chunk-195-stopped.log`](console/2026-12-14-chunk-195-stopped.log) | 2026-12-14 00:30 | @c195 first try, stopped before it began (rerun committed as console-c195.log) | [`2026-12-13-chunk-by-ram`](../../benchmarks/2026-12-13-chunk-by-ram) |
| [`2026-12-14-evals-reasoning-off-full.log`](console/2026-12-14-evals-reasoning-off-full.log) | 2026-12-14 04:03 | full console of the first reasoning-off eval run; from GSM8K #327 the server returned no tokens (the RAM guard) | [`2026-12-14-evals`](../../benchmarks/2026-12-14-evals) |
| [`2026-12-14-gpumem-soak.log`](console/2026-12-14-gpumem-soak.log) | 2026-12-14 04:12 | Basalt's GPU shared / dedicated memory and available RAM every few seconds in the soak | [`2026-12-14-evals`](../../benchmarks/2026-12-14-evals) |
| [`2026-12-14-resident-failed.log`](console/2026-12-14-resident-failed.log) | 2026-12-14 06:32 | first try: every variant refused the workload name `json` (rerun committed) | [`2026-12-14-resident`](../../benchmarks/2026-12-14-resident) |

## Data

| File | Time | What |
|---|---|---|
| [`agent-smoke.json`](data/agent-smoke.json) | 2026-12-13 17:09 | 2026-12-13 agent-prompt smoke result |
| [`perf-chunk.csv`](data/perf-chunk.csv) | 2026-12-13 21:40 | 2026-12-13 21:38 typeperf counters while reading prompts in chunks (prefill-chunk run) |
| [`matrix-backfilled.json`](data/matrix-backfilled.json) | 2026-12-13 22:20 | 2026-12-13-tuning matrix.json after `backfill.py` added engine facts |
| [`matrix-before-backfill.json`](data/matrix-before-backfill.json) | 2026-12-13 22:36 | 2026-12-13-tuning matrix.json before the backfill |
| [`matrix-before-regrade.json`](data/matrix-before-regrade.json) | 2026-12-14 06:28 | 2026-12-14-evals matrix.json before the 06:28 re-grade (the grader's first verdicts) |
| [`matrix-before-regrade2.json`](data/matrix-before-regrade2.json) | 2026-12-14 08:01 | 2026-12-14-evals matrix.json before the 08:01 re-grade |
| [`basalt-serve-help.txt`](data/basalt-serve-help.txt) | 2026-12-14 08:09 | `basalt serve --help` of the v0.7.3 release (2026-12-14 08:09): every engine flag |
| [`timeline.txt`](data/timeline.txt) | 2026-12-13 17:11 | timestamped timeline of 2026-12-12/13, rebuilt from the session transcript to backfill the journal |
| [`first-user-msg.txt`](data/first-user-msg.txt) | 2026-12-13 17:04 | the opening request, "Updated Report: Efficient Local LLMs (as of December 12, 2026)" |

## Scripts

One-off helpers used during the runs: summaries behind the BENCHMARKS tables, memory loggers, and patches since folded
into `scripts/`. They were written for one run each and are kept as written (paths replaced).

| File | Time | Opens with |
|---|---|---|
| [`ab_summary.py`](scripts/ab_summary.py) | 2026-12-14 00:54 | Per-variant summary of an A/B sweep (@<set>-<variant>-<n>): per start, then pooled over starts. |
| [`knobs_summary.py`](scripts/knobs_summary.py) | 2026-12-13 23:59 | Per-knob summary of the knob sweep: medians over both rotations. |
| [`chunk_summary.py`](scripts/chunk_summary.py) | 2026-12-14 06:51 | d = json.load(open(sys.argv[1])) |
| [`lc_summary.py`](scripts/lc_summary.py) | 2026-12-14 03:55 | Per-run long-context summary for keys matching a regex, with the engine log's per-request wait and hit rate. |
| [`math_on_summary.py`](scripts/math_on_summary.py) | 2026-12-14 07:31 | d = json.load(open(sys.argv[1])) |
| [`soak_summary.py`](scripts/soak_summary.py) | 2026-12-14 04:08 | Per soak start: answered before the guard, accuracy on answered, RAM trend; then answer flips between starts. |
| [`wait_summary.py`](scripts/wait_summary.py) | 2026-12-14 01:28 | Per start and workload: Basalt's --decode-timing and --wait-stats lines from engine logs. |
| [`spec_summary.py`](scripts/spec_summary.py) | 2026-12-14 08:45 | d = json.load(open(sys.argv[1])) |
| [`main_summary.py`](scripts/main_summary.py) | 2026-12-14 09:07 | d = json.load(open(sys.argv[1])) |
| [`misses.py`](scripts/misses.py) | 2026-12-14 03:08 | Classify each wrong record of saved long-context answers (files with a Session seed): shifted copy, invented, missing. |
| [`regrade.py`](scripts/regrade.py) | 2026-12-14 02:49 | Re-grade saved long-context answers with bench.longctx_recall; with --write, update the files' headers and |
| [`tables.py`](scripts/tables.py) | 2026-12-13 22:20 | Final tables for the night's sweeps, from a (backfilled) matrix.json. |
| [`backfill.py`](scripts/backfill.py) | 2026-12-13 22:08 | Add Basalt engine facts to single-session entries from the engine-<slug>.log saved next to matrix.json. |
| [`strip_host.py`](scripts/strip_host.py) | 2026-12-13 22:13 | Drop the machine name from a typeperf CSV header: "\\\\HOST\\Memory\\Pages/sec" -> "\\Memory\\Pages/sec". |
| [`serve-patch.py`](scripts/serve-patch.py) | 2026-12-13 22:26 | Apply the prompt-chunk / pinned-copy defaults to scripts/serve.ps1 (run only when no sweep is using it). |
| [`grader_block.py`](scripts/grader_block.py) | 2026-12-14 05:13 | def math_norm(s): |
| [`selftest_block.py`](scripts/selftest_block.py) | 2026-12-14 06:21 | (reply's answer, dataset's answer, same?) for math_equal: every case here came up in a real run or guards against one. |
| [`memlog.ps1`](scripts/memlog.ps1) | 2026-12-14 04:06 | while ($true) { |
| [`memlog2.ps1`](scripts/memlog2.ps1) | 2026-12-14 04:12 | while ($true) { |
| [`gpumem.ps1`](scripts/gpumem.ps1) | 2026-12-14 04:09 | while ($true) { |
| [`commitlog.ps1`](scripts/commitlog.ps1) | 2026-12-14 03:54 | while ($true) { |
| [`ceil.sh`](scripts/ceil.sh) | 2026-12-14 02:48 | common="--configs nvfp4:max --merge --reasoning none --no-prefill --prefill-runs 3 --longctx 524288 --out docs/benchmarks/2026-12-14-longctx |
| [`kv.sh`](scripts/kv.sh) | 2026-12-14 02:41 | common="--configs nvfp4:max --merge --reasoning none --no-prefill --prefill-runs 3 --longctx 524288 --out docs/benchmarks/2026-12-14-longctx |
| [`community.ps1`](scripts/community.ps1) | 2026-12-13 22:56 | Add-Cuda13ToPath |
| [`finish.sh`](scripts/finish.sh) | 2026-12-13 22:13 | Run after every sweep into 2026-12-13-tuning has finished (nothing else writes matrix.json then). |
| [`trylama.sh`](scripts/trylama.sh) | 2026-12-12 12:37 | usage: trylama.sh NAME extra-args...   starts llama-server, waits, quick bench, stops. |
| [`sanity.py`](scripts/sanity.py) | 2026-12-12 12:16 | U = sys.argv[1] |
| [`bhelp.ps1`](scripts/bhelp.ps1) | 2026-12-14 08:08 |  |
| [`save_reports.py`](scripts/save_reports.py) | 2026-12-14 17:49 | src, body, out = map(pathlib.Path, sys.argv[1:4]) |
| [`archive.py`](scripts/archive.py) | 2026-12-14 17:58 | Copy the session's working files that aren't in the repo yet, with user paths replaced by placeholders. |
| [`normcmp.py`](scripts/normcmp.py) | 2026-12-14 17:52 | scratch = pathlib.Path(sys.argv[1]) |
