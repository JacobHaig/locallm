# Draft upstream report: Basalt sizes the cache complement past the Windows pin budget

Status: **draft, not posted** (posting to the Basalt repo needs the user's OK). **Re-check on main first** (2026-12-14):
main's #2395 (740393c, after v0.7.3) caps cumulative host-VMM pins at WDDM's 50%-of-RAM ceiling less 3 GiB and pins a
copy past it as "page-locked and mapped" (seen at 9.1–9.2 GiB on main 8a71034, built here). Whether a 12+ GiB copy
still ends up pageable needs a start with ≥19.6 GiB available, which this desktop didn't have that morning. Evidence:
[`benchmarks/2026-12-13-tuning/`](../benchmarks/2026-12-13-tuning/), journal 2026-12-13, [TUNING §1d](../TUNING.md#1d-prompt-chunk-size-and-basalts-pinned-ram-copy).

---

**Title:** Windows: cache complement sized from available RAM, then refused pinning (over the DXGI non-local budget); decode ~8% slower

**Version:** v0.7.3 Windows x64, Qwen4-35B-A3B NVFP4 pack, `serve --ple-io direct --vision dynamic --kv nvfp4
--max-context 262144`. RTX 5080 16 GB (WDDM, drives the display), 32 GB RAM, Windows 11.

**What happens.** `FileExpertSource::plan_cache_complement` sizes the complement from `host_available_memory()`.
On Windows that is `os_available_memory()` with `pinnable = available` (`platform/memory_available.cpp`). The pin
path then checks the size against the adapter's DXGI non-local budget minus current usage minus `pin_reserve`
(`RamAllocation::allocate` → `query_host_pin_budget`; `pin_ram_bounded`). When the complement is larger, host VMM is
skipped, registration is capped and refused, and the copy is kept pageable:

```
FileExpertSource: allocating 12.09 GiB page-locked cache complement
FileExpertSource: mapped pinned cache complement ready: resident 12.09 GiB, pinned 11.01 GiB in 8 s; registered
  11274 MiB in 11 ranges; CUDA0 DXGI non-local budget 15.10 GiB, mapping allowance 15.10 GiB, used 2.37 GiB,
  reserve 1.00 GiB; CUDA registration refused (over the pin budget); none (kept pageable)
```

**Effect.** Agent-task decode (23K-token prompt, ~3.5K tokens out, reasoning off, 3 runs per start), 47 starts on
one evening with all routed experts in GPU + RAM (none on SSD):

| Complement | Vision | Pinned | Starts | Decode tok/s, median of starts (range) |
|---|---|---|---:|---:|
| 8.7–11.95 GiB | on | yes (host VMM) | 29 | 505 (478–522) |
| 12.1–12.6 GiB | off | yes (host VMM) | 5 | 514 (506–527) |
| 12.1–12.6 GiB | on | no (kept pageable) | 10 | 462 (445–496) |
| 13.1 GiB | off | no (kept pageable) | 3 | 494 (437–496) |

Interleaved A/B (3 starts each, same free RAM): `--prefill 16384` wrote 463 tok/s median against 506 for the auto
chunk, only because its start had ~1 GiB more free when sizing the complement and crossed the limit (complements up
to 11.95 GiB were pinned, 12.09 GiB and up refused; the refusal printed an allowance of 11.73 GiB).
Draft acceptance and expert-cache hit rates were the same.

**Suggestion.** Clamp the complement (first the copies of lendable slots, then swap places) to the pin allowance when
it is sized, so it stays pinned: a smaller pinned copy beat a larger pageable one by 4–9% in the medians here. Or log a
warning at sizing time that names `--ram-reserve-mib` as the workaround.

**Workaround (measured, 3 interleaved starts each):** `--prefill 16384 --ram-reserve-mib 3072` shrinks the complement
by 1 GiB (10.7–11.3 GiB, pinned) and decodes at 506 tok/s against 469 for `--prefill 16384` alone (12.1–12.4 GiB,
pageable), with prompt reading within ±4%. But the reserve also raises the RAM floor for the RAM tier, so we only
raise it when available RAM is high (`scripts/serve.ps1`).
