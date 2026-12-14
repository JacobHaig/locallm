# Draft upstream report: long prompts' KV pushes experts past Basalt's RAM copy, and the CPU then reads them from the SSD

Status: **draft, not posted** (posting to the Basalt repo needs the user's OK). Evidence:
[`benchmarks/2026-12-14-longctx/`](../benchmarks/2026-12-14-longctx/), journal 2026-12-14,
BENCHMARKS sections [03:07](../BENCHMARKS.md#2026-12-14-0307-long-prompts-write-at-half-speed-on-less-free-ram) and
[03:37](../BENCHMARKS.md#2026-12-14-0337-past-560k-tokens-a-larger-unpinned-ram-copy-writes-21-faster).

---

**Title:** Windows, 16 GB card: writing after a 500K+ prompt runs at half speed when the elastic KV takes expert-cache
slots that the resident RAM copy doesn't cover

**Version:** v0.7.3 Windows x64, Qwen4-35B-A3B NVFP4 pack, `serve --ple-io direct --vision dynamic --kv nvfp4
--max-context 1048576 --prefill 8192` (or 16384), `--conversation-cache-min-free-mib 8192`.
RTX 5080 16 GB (WDDM, drives the display), Core Ultra 9 285K, 32 GB DDR5, Windows 11.

**Setup.** A ~556K-token prompt (records with hashed values), then ~1,600 tokens written. RAM available to Windows
at start held fixed with a locked block (a helper process) at 17.75 GiB, or left at 19.3–21 GiB.

**What happens.** The elastic KV takes ~2,280 of ~6,000 expert-cache slots. With 19.3+ GiB available the resident
copy holds ~2,250 slot copies and writing runs at ~500 tok/s; at 17.75 GiB it holds ~1,250 and writing drops, all
at the same expert-cache hit rate (95–97%):

```
# 19.3+ GiB available: copy 11.53 GiB pinned
basalt: FileExpertSource: allocating 11.53 GiB page-locked cache complement
basalt serve: elastic KV: 555960 cells backed (+3836 MiB), the expert cache 6034 -> 3729 slots, in 314.4 ms
  total: 1.854 ms/window waited (the peer past CUDA0 0.000, the CPU pool 1.828), 0.00 peer entries/layer
  CPU entries -> landed after the doorbell: 1: 9.52/window 87.1 us
basalt decode timing: 255 windows, slot 0, avg T 6.91, 6.35 tokens/window, 13.17 ms/window: shared verify 11.32
basalt serve: prompt 555517 tokens = 0 reused + 555517 read in 38170 ms (14553.9 tok/s), 1619 generated in 3357 ms (482.2 tok/s)

# 17.75 GiB available: copy 9.70 GiB pinned
basalt: FileExpertSource: allocating 9.70 GiB page-locked cache complement
basalt serve: elastic KV: 555960 cells backed (+3836 MiB), the expert cache 6007 -> 3717 slots, in 301.3 ms
  total: 6.289 ms/window waited (the peer past CUDA0 0.000, the CPU pool 6.273), 0.00 peer entries/layer
  CPU entries -> landed after the doorbell: 1: 9.88/window 167.1 us
basalt decode timing: 240 windows, slot 0, avg T 6.95, 6.52 tokens/window, 18.96 ms/window: shared verify 15.58
basalt serve: prompt 555542 tokens = 0 reused + 555542 read in 49282 ms (11272.8 tok/s), 1565 generated in 4551 ms (343.9 tok/s)
```

Over 3–4 starts each: 556K writing 506 tok/s (median) at 19.3+ GiB, 360 at 17.75 GiB, and 258 at 17.75 GiB when the
same start had served 33K and 135K prompts first (wait 8.4–11.8 ms per window, one CPU expert 221–255 µs). The CPU
computes the same share of experts at under half speed, which looks like their weights coming from the mapped file.

At 839K (~3,500 slots taken) even the largest pinned copy falls short. Basalt's default `--ram-reserve-mib 2048`
gives a 13.0 GiB pageable copy (~3,240 slot copies) instead of the 11.3 GiB pinned one a larger reserve keeps, and
writes 21% faster (318 against 263 tok/s; wait 3.9–4.8 against 9.8–11.5 ms per window), so for these prompts the
pageable copy's coverage matters more than its pinning.

**Questions.**

1. When the elastic KV takes slots whose experts aren't in the copy, does `homes_take` find RAM for them, or do they
   stay on the mapped file? A log line when it falls back would make this visible.
2. Could the copy's lend region be sized for the context ceiling (the slots a full context would take), not only the
   prompt chunk's borrow, when RAM allows?
3. Why would 33K and 135K requests earlier in the same start make the 556K decode slower still (258 against 360 tok/s
   at the same RAM)? The KV took its slots in three steps instead of one.

The RAM guard also stopped several of these requests with "other programs took 1,476–2,540 MiB since the engine was
ready". In v0.7.3 that figure is the drop in available RAM minus the engine's working-set growth, so memory the
driver holds for the engine would land there too; we haven't checked which it was. Main's 57d33cf (2026-12-14) measures
the engine's growth from its private footprint after startup shedding instead; we'll re-check the message once a
release has it.

**A related one, on short requests.** On `long` (256K, 20.4 GiB available at start, `--ram-reserve-mib 3072`), ~320
short GSM8K questions in a row ran fine, then the guard stopped every request for the rest of the run ("RAM low
(2,778–3,005 MiB free < 3,072 MiB guard): request stopped; other programs took 1,491–1,718 MiB"). Basalt's working
set, private bytes and the system's commit charge were flat through it, and the desktop's idle available RAM had
fallen ~2.2 GiB over those minutes with no process growing, so the message looks right. The guard gave back its mapped
experts view, a parked conversation and some checkpoint blocks, but RAM never came back, and every later request was
refused at once. At 19.0 GiB with the default 2048 reserve, 700 of the same questions ran clean.

4. Could the guard, under sustained pressure, shed part of the RAM copy (the lend copies first) instead of refusing
   every request until a restart? A start leaves ~1.2–2.3 GiB above the guard whatever the reserve, so any program that
   grows by more than that after the start stops the server until RAM comes back. Measured here with
   `--resident-budget-gib` (v0.7.3, `long`, 8K chunks): going from 959 lend copies (9.28 GiB copy) to 185 (8.0 GiB)
   frees 1.28 GiB (~1.7 MiB a copy) and costs prompt reading, not writing: a 23K agent prompt read at 11.9K instead of
   15.7K tok/s, a 32K prompt at 14.4K instead of 18.0K. A slower read is a better failure than a refused request.
   The margin is thin even with nothing else growing: at 16.7–17.2 GiB available (`long`, 4K / 6K / 8K chunks, nine
   starts), free RAM fell to 1.8–2.0 GiB around 32K and 128K reads in seven starts (`RAM low: N MiB free < 2048 MiB
   guard`, nothing refused), and in one 128K read, while it warned, the first 8K chunk took 10 s (794 tok/s; the read
   ended at 7,776 against ~17K in the others).
