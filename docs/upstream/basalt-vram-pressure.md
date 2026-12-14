# Draft upstream report: Basalt restores its VRAM reserve only when a request grows the KV cache

Status: **draft, not posted** (posting to the Basalt repo needs the user's OK). Evidence:
[`benchmarks/2026-12-14-vram-pressure/`](../benchmarks/2026-12-14-vram-pressure/), journal 2026-12-14,
[BENCHMARKS](../BENCHMARKS.md#2026-12-14-0054-what-the-vram-reserve-protects).

---

**Title:** Windows: when another process takes VRAM after load, short requests run ~25% slower until a long prompt
makes the elastic KV shrink the expert cache

**Version:** v0.7.3 Windows x64, Qwen4-35B-A3B NVFP4 pack, `serve --ple-io direct --vision dynamic --kv nvfp4
--max-context 262144 --prefill 8192`, default `--vram-reserve-mib` (700). RTX 5080 16 GB (WDDM, drives the display),
32 GB RAM, Windows 11.

**Setup.** Once the server is ready, a second process allocates 600 MiB with `cudaMalloc` and writes it every 2 s
(an app's buffers, standing in for a browser video or a game launcher). Then: three code requests (55-token prompt,
768 out), three game requests (144-token prompt, ~2.3K out), three agent requests (23.4K-token prompt, ~3.5K out).

**What happens.** The expert cache keeps its size through the short requests, the card is over-full, and they run
~25% slower. The first agent request grows the elastic KV and only then does the cache shrink:

```
12-14 00:58:47 basalt serve: 863 MiB of VRAM free with everything loaded
                              ... (600 MiB taken by another process) ...
12-14 00:58:54 basalt serve: prompt 55 tokens ... 768 generated in 2822 ms (272.1 tok/s)
12-14 00:59:07 basalt serve: prompt 144 tokens ... 2328 generated in 7733 ms (301.1 tok/s)
12-14 00:59:22 basalt serve: elastic KV: 23664 cells backed (+134 MiB), the expert cache 5800 -> 5448 slots, in 40.0 ms
12-14 00:59:32 basalt serve: prompt 23401 tokens ... 3643 generated in 7854 ms (463.8 tok/s)
12-14 00:59:41 basalt serve: prompt 23402 tokens ... 3891 generated in 7835 ms (496.6 tok/s)
```

| VRAM taken after load | code tok/s | game tok/s | agent tok/s |
|---:|---:|---:|---:|
| 0 | 391 / 404 | 411 / 433 | 495 / 519 |
| 600 MiB | 302 / 282 | 306 / 342 | 496 / 505 |

(two starts each, at 18.0 and 16.4 GiB available RAM.)

With a smaller reserve (400 or 256 MiB) the same thing goes further: a 300 MiB grab cut code writing to 121–206
tok/s, and the RAM guard then stopped requests ("other programs took 1,063–1,275 MiB since the engine was ready"),
the driver having moved VRAM contents into system RAM. So the 700 MiB Windows default is right; the gap is only that
the reserve is restored lazily.

**Suggestion.** Re-check free VRAM between requests (or on a timer while idle, or at the start of every request, not
only when the KV grows) and shrink the expert cache when free VRAM has fallen below the reserve, the way the elastic
KV path already does. The shrink measured here took 40 ms.
