# Reports

Reports 1–11 were comments on [PR #1](https://github.com/JacobHaig/locallm/pull/1), saved from GitHub so the record doesn't
depend on the PR page (`python scripts/save_reports.py` refreshes them). PR #1 was merged into `main` on 2026-12-14
22:09 and work now goes straight to `main`, so from report 12 on each report is written here as a file and added to
this index by hand. The dated sections in [`../BENCHMARKS.md`](../BENCHMARKS.md) hold the data. Times are Eastern
(UTC−5).

| # | Posted | File | On GitHub | Opens with |
|---:|---|---|---|---|
| – | 2026-12-13 16:25 | [00-pr-description.md](00-pr-description.md) | [PR](https://github.com/JacobHaig/locallm/pull/1) | the PR description |
| 1 | 2026-12-13 16:26 | [01-2026-12-13-1626.md](01-2026-12-13-1626.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7680673283) | Report 1: Basalt v0.7.3 + STQ 3.0 bpw (all modes) |
| 2 | 2026-12-13 16:42 | [02-2026-12-13-1642.md](02-2026-12-13-1642.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7680927604) | Report 2: qwen4_fast v0.4.1 + IQ3_XXS (GSQ-RCO repack) |
| 3 | 2026-12-13 17:16 | [03-2026-12-13-1716.md](03-2026-12-13-1716.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7681489115) | Report 3: Basalt v0.7.3 + stock NVFP4 pack (all modes) |
| 4 | 2026-12-13 21:28 | [04-2026-12-13-2128.md](04-2026-12-13-2128.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7685569542) | Report 4: the desktop as used (NVFP4 `long`, apps open) |
| 5 | 2026-12-13 22:51 | [05-2026-12-13-2251.md](05-2026-12-13-2251.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7686966262) | Report 5: why prompt reading drifted, and a new default (`--prefill 16384`) |
| 6 | 2026-12-14 01:19 | [06-2026-12-14-0119.md](06-2026-12-14-0119.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7689615624) | Report 6: modes on the new defaults, the chunk by free RAM, engine knobs, and what the VRAM reserve protects |
| 7 | 2026-12-14 01:38 | [07-2026-12-14-0138.md](07-2026-12-14-0138.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7689986513) | Report 7: where writing time goes, and why 15 CPU workers win (2026-12-14, 01:19–01:35) |
| 8 | 2026-12-14 03:32 | [08-2026-12-14-0332.md](08-2026-12-14-0332.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7692415992) | Report 8: every mode on today's defaults, long context to a million tokens, and a lower prompt-chunk line (2026-12-14, 01:39–03:28) |
| 9 | 2026-12-14 06:30 | [09-2026-12-14-0630.md](09-2026-12-14-0630.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7697306405) | Report 9: accuracy across modes, recall past 556K, and the RAM guard (2026-12-14, 03:30–06:21) |
| 10 | 2026-12-14 08:08 | [10-2026-12-14-0808.md](10-2026-12-14-0808.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7699926110) | Report 10: every mode with reasoning on, a fairer grader, chunk and RAM-copy knobs, other RTX 5080s (2026-12-14, 06:33–08:05) |
| 11 | 2026-12-14 10:29 | [11-2026-12-14-1029.md](11-2026-12-14-1029.md) | [comment](https://github.com/JacobHaig/locallm/pull/1#issuecomment-7704233912) | Report 11: the drafter window with reasoning on; Basalt main built from source |
| 12 | 2026-12-15 20:45 | [12-2026-12-15-2045.md](12-2026-12-15-2045.md) | – | Report 12: Basalt against its rivals, and where things stand |
| 13 | 2026-12-21 19:55 | [13-2026-12-21-1955.md](13-2026-12-21-1955.md) | – | Report 13: Basalt v0.10.0 is the daily preset, and what runs without the SSD |
| 14 | 2026-12-22 06:44 | [14-2026-12-22-0644.md](14-2026-12-22-0644.md) | – | Report 14: `make strict` writes Qwen4 without the SSD, and llama.cpp does too at 18% of its speed |
| 15 | 2026-12-23 10:28 | [15-2026-12-23-1028.md](15-2026-12-23-1028.md) | – | Report 15: Basalt v0.11.0 runs Qwen4 at 679 write tok/s without the SSD, from 18.2 GiB of free RAM |
| 16 | 2026-12-25 07:57 | [16-2026-12-25-0757.md](16-2026-12-25-0757.md) | – | Report 16: smaller models for a PC that has other work to do |
| 17 | 2026-12-26 04:32 | [17-2026-12-26-0432.md](17-2026-12-26-0432.md) | – | Report 17: MiniCPM5 and Muse with the same reasoning |
| 18 | 2026-12-27 08:54 | [18-2026-12-27-0854.md](18-2026-12-27-0854.md) | – | Report 18: a faster Muse in less video memory, and what is still open |
| 19 | 2026-12-29 03:50 | [19-2026-12-29-0350.md](19-2026-12-29-0350.md) | – | Report 19: a better Muse, newer engines, and what the Windows update did |
| 20 | 2026-12-31 10:53 | [20-2026-12-31-1053.md](20-2026-12-31-1053.md) | – | Report 20: Basalt v0.12.0 is faster with both models |
| 21 | 2026-12-31 12:56 | [21-2026-12-31-1256.md](21-2026-12-31-1256.md) | – | Report 21: `daily` runs on Basalt v0.12.0, `long` stays on v0.11.0 |
