# Tuning an RTX 5080 desktop for the 16 GB recipes

`scripts/doctor.py` checks all of this and changes none of it. Each step below is a manual, deliberate change.
Measured on this PC (2026-12-13), in order of impact: **free RAM**, then **VRAM held by other apps**. The card itself
is not the limit: PCIe Gen 5 ×16, Resizable BAR on, ~210 W of its 360 W while generating, ≤59 °C, no throttling.

## 1. Free the card's VRAM (biggest win)

Basalt sizes its expert cache from *free* VRAM at start. Every GiB the desktop holds is a GiB of experts served
from RAM over PCIe instead of from VRAM. Published 16 GB numbers assume ~15.5 GiB free; this desktop has measured
11–14 GiB free depending on what's open.

- **Run the display from the iGPU.** The Core Ultra 9 285K has Intel graphics. Enable it in the BIOS (often
  "iGPU Multi-Monitor" / "Primary Display: IGFX"), plug the monitor into the motherboard, and the 5080 becomes
  compute-only. Windows can still render games on the 5080 (Settings → Display → Graphics).
- Otherwise, close browsers, Electron apps, and anything with GPU acceleration before `serve.py`, and turn off
  hardware acceleration in apps that stay open. `doctor.py` lists who holds VRAM; measured on 2026-12-13: desktop
  compositor (dwm) ~1.2 GB, Discord ~0.9 GB, Brave ~0.5 GB, Orca ~0.2 GB, T3 Code ~0.1 GB. Discord and Brave both have
  a "hardware acceleration" switch in their settings.
- Check with `nvidia-smi --query-gpu=memory.used,memory.free --format=csv`.

If VRAM stays tight: `--mode mtp` (the MTP drafter is ~0.5 GiB smaller than DFlash2, and was the best free-prose
mode measured).

**Basalt's VRAM reserve (`--vram-reserve-mib`, 700 on Windows): leave it.** Measured 2026-12-14: 400 or 256 MiB give
the expert cache ~160–250 more slots and run 3–4% faster writing and 10–16% faster reading the agent prompt, but only
while nothing else wants VRAM. When another program took 300 MiB after Basalt had loaded (`scripts/vram_ballast.py`),
the driver moved VRAM contents into system RAM: code and game writing fell 50–70% and Basalt's RAM guard then refused
requests. With 700 MiB the same 300 MiB cost nothing, and 600 MiB cost 21–30% on short requests until the next long
prompt made Basalt shrink its cache (it re-checks free VRAM only when a request grows its KV cache). Use 400 only on a
quiet desktop: `--engine-args="--vram-reserve-mib 400"`. [BENCHMARKS](BENCHMARKS.md#2026-12-14-0054-what-the-vram-reserve-protects)

## 1b. Keep RAM free (the biggest factor measured so far)

The NVFP4 pack puts ~12.5 GiB on the GPU and ~7 GiB of experts in RAM. Basalt sizes that RAM tier from free RAM at
start, leaves the OS file cache a floor, and puts whatever doesn't fit **on the SSD**:

| Free RAM at load (Windows "available") | Basalt saw | What Basalt did | Measured (NVFP4 `long`, reasoning off) |
|---|---:|---|---|
| 17–21 GiB | – | 7.0–7.4 GiB of experts in RAM | 447 tok/s code, 819 edit, 13–18K prefill |
| 16.1 GiB, desktop apps open | 11.8 GiB | 7.4 GiB in RAM, 0.3 GiB on SSD | 381 code, 701 edit, 405 game, agent 433 write |
| 15.4 GiB, `--vision off` | 12.0 GiB | 7.6 GiB in RAM, none on SSD | 398 code, 740 edit, 429 game, agent 450 write |
| 13.3 GiB, desktop apps open | 9.0 GiB | 2.3 GiB in RAM, **5.6 GiB on SSD** | 161 code, 491 edit, 179 game, agent 184 write |
| 8.7 GiB (a build running beside it) | – | 1.0 GiB in RAM, **7.3 GiB on the SSD** | agent task: 124 tok/s write, 2.8K prefill |

**It falls off steeply.** Basalt keeps *(free RAM it sees − a floor)* of experts in RAM (its "RAM copy target").
While everything fits, the floor is ~4.2 GiB. Once experts spill to the SSD, Basalt also sets aside an OS file-cache
share for reading them (2.5 GiB at 9.0 GiB free, 3.4 GiB at 8.1), so the floor jumps to 6.6–7.5 GiB. Going from 11.8
to 9.0 GiB Basalt-free therefore cost 5.2 GiB of RAM experts, and code, game and agent writing dropped to 0.4–0.5×.
Basalt-free is about **4.3 GiB under Windows' figure with vision on and 3.4 GiB under it with `--vision off`**, so:

- Start the server with **≥16 GiB available** in Task Manager (≥15 GiB with `--engine-args="--vision off"`) to get
  (nearly) every expert in RAM; at 16.1 GiB only 0.3 GiB went to the SSD.
- `--vision off` (no image input) adds 1.0 GiB to the free RAM Basalt plans with (A/B, 3 starts each), but only
  ~0.2 GiB once loaded: use it when you don't need images and free RAM is right at the line.
- Don't lower `--ram-reserve-mib` to 1024 with vision on: Basalt then fills RAM to ~1 GiB free and the engine fails
  to start (`RAM ran out loading`). With vision off it starts but leaves only ~2.5 GiB free.

The start log says where experts went: `ram floor X GiB (Y file cache) of Z GiB free, N GiB experts on SSD`, and
`N experts on SSD (X GiB) · free X GiB RAM`. While serving, the RAM guard (`--ram-reserve-mib`, default 2048) holds
requests when free RAM falls under 2 GiB and stops a running one when it stays critical; that ended the 555K-token
test. Compilers, browsers and games started *after* the server is up eat into the same room.
`scripts\matrix.py --min-free-ram-gib 17` waits for the room before each benchmark config, and every matrix session
records `placed` (floor, file cache, Basalt-free, SSD, RAM and GPU GiB) parsed from the log.
Data: [`benchmarks/2026-12-13-desktop/`](benchmarks/2026-12-13-desktop/).

## 1d. Prompt chunk size and Basalt's pinned RAM copy

Two engine-log facts decide long-prompt reading and, past a limit, writing too. Every `matrix.py` session now stores
them as `sessions[].engine`, and the report plots them ("What decides it").

**Reading: borrowed cache slots without a RAM copy.** Each prompt chunk borrows GPU expert-cache slots (auto chunk,
~48K tokens here: ~4,850 slots, 8.0 GiB; `--prefill 16384`: 2,004 slots, 3.3 GiB). Afterwards their experts are
copied back, from Basalt's RAM copy if it holds them, else page-faulted in from the memory-mapped pack on the SSD
(4,500–10,200 disk reads/s during a 128K read, against 140–300 with 16K chunks). The fewer borrowed slots lack a RAM
copy, the faster prompts read: 32K prompts went from 3.3K tok/s (3,866 slots uncovered) through 12K (~2,800) to
18–19K (none, with 16K or 8K chunks); under ~1,500 the count no longer orders the speed (16.2–19.9K). With the auto chunk, reading depends on free RAM at start. With 16K chunks it
doesn't.

**Writing: the pin budget.** Basalt sizes its RAM copy (RAM-tier experts + copies of lendable slots + swap places)
from free RAM minus `--ram-reserve-mib`, then pins it with the driver. It pins only if the copy fits the GPU's DXGI
non-local budget minus current usage minus 1 GiB. The refusal prints 11.73 GiB with vision on and 12.57 with vision
off (15.10 − 2.37 or 1.53 − 1.00), but copies up to 11.95 / 12.64 GiB were pinned and 12.09 / 13.06 refused: **the
effective limit is ~12.0 GiB with vision on, 12.6–13.1 with vision off**. A bigger copy is kept pageable (`CUDA registration refused (over the pin
budget); none (kept pageable)` in the engine log), and writing drops 8.5% with vision on and 4.5% with vision off in
the interleaved A/B (per start, over all sweeps: pageable 437–496 tok/s, pinned 478–527).
A 16K-chunk start has ~1 GiB more free when it sizes the copy, so it crosses the limit first. The default can cross
it too when free RAM is high: vision off sat at 12.64 GiB, just pinned.

**What `serve.py` sets (every NVFP4 mode):** `--prefill 8192` below 19.0 GiB available and `--prefill 16384` from
there (since 2026-12-14 03:00; 19.6 GiB from 00:53; 16384 always on 2026-12-13), and above 19.6 GiB `--ram-reserve-mib`
= 2048 + the excess, in 256 MiB steps. The chunk rule: a 16K chunk borrows 2,004 slots, and Basalt's RAM copy holds
that many slot copies from ~19.0 GiB available (2,058–2,112 at 18.9–19.0 GiB); below it 8K chunks (1,143 slots) are
covered and 16K chunks are not (next paragraph). Why that rule: with 16K chunks the copy comes out at
Windows-available − 7.94 GiB (vision on; − 7.26 off), so it only crosses the limit above ~19.6 GiB, and the reserve
shrinks it 1:1. A fixed larger reserve would be wrong: it also raises Basalt's RAM floor 1:1 (`ram floor` 4.3 → 5.3
GiB at 3072), moving the placement cliff of §1b up. Interleaved A/B at ~20 GiB available (3 starts each):

| Flags | Agent read | 32K read | 128K read | Write | RAM copy pinned |
|---|---:|---:|---:|---:|---|
| (old default) | 13,188 | 10,910 | 9,462 | 503 | 3/3 |
| `--prefill 16384` | 17,442 | 18,482 | 18,813 | 469 | 0/3 |
| `--prefill 16384 --ram-reserve-mib 3072` | 18,561 | 19,107 | 18,156 | 506 | 3/3 |
| `--prefill 16384 --ram-reserve-mib 4096` | 15,569 | 16,954 | 17,213 | 496 | 3/3 (copy too small to cover the borrowed slots) |

**On a busier desktop** (16.5 GiB available, held by `scripts/ballast.py`, 3 starts each): Basalt's own chunk read the
agent prompt at 3.0K tok/s against 11.5K with 16K chunks and 13.0K with 8K chunks, and 128K prompts at 7.4K / 11.6K /
16.0K; writing 470 / 495 / 496. Smaller chunks borrow fewer slots than a small RAM copy can cover. At 18.0 GiB
(`chunk-18.json`, 3 starts each) 8K still read the agent prompt 19% faster than 16K (18.2K / 15.3K) and 32K prompts 4%
faster, 128K level, writing level: the copy held 1,148–1,332 slot copies, enough for 8K's 1,143 but not 16K's 2,004.
With both covered, 16K reads 3–5% faster: at 19.5 GiB (`chunk-195.json`) the agent prompt 18.7K against 18.2K and
128K prompts 19.3K against 18.3K, and at 19.0 GiB (`chunk-19.json`, the 16K starts at 18.9–19.0) 18.7K against 18.0K
and 18.9K against 18.3K; writing level; 3 starts each, no overlap. Hence the switch at 19.0 GiB (2026-12-14; it was
19.6, from one start at ~20 GiB).

Smaller than 8K doesn't pay at ~17 GiB (`chunk-4k.json`, 2026-12-14 06:58, 3 starts each): 4K and 6K chunks read 32K
prompts 14–17% and 8–12% slower than 8K, though 8K leaves 47–144 borrowed slots without a RAM copy there; the agent
prompt and writing were level. 6K read 128K prompts steadily (16.4–16.6K), where one 8K read in six stalled near the
RAM guard; `--prefill 6144` suits mostly-128K use at that RAM.

Override with `--engine-args="--prefill auto"` (Basalt's own sizing) or `--prefill 24576` / `--ram-reserve-mib N`.
24K and 32K chunks read 32K prompts as fast and the agent prompt ~15% slower than 16K (`chunk-mid.json`).

Check a start: `engine-*.log` next to the results, or `~\.cache\basalt\<pack>\engine.log`, lines
`allocating X GiB page-locked cache complement` and `mapped pinned cache complement ready: ...`.

**Capping the copy for RAM-guard margin** (`--resident-budget-gib N`, 2026-12-14, `resident-budget.json`): Basalt's own
copy grows into the free RAM, so a start leaves ~1.3–1.5 GiB above the RAM guard however much RAM it sees. A cap at
8 GiB (the 7.5 GiB RAM tier plus ~190 lend copies) left ~2.1 GiB, about 0.7 GiB more, and read 23K–32K prompts 8–24%
slower (11.8–14.4K against 12.8–18.0K tok/s); writing within 1–9%. Not applied: it trades every request's reading for
margin. Use `--engine-args="--resident-budget-gib 8"` when the desktop grows a lot while the server runs (BENCHMARKS
2026-12-14 06:42). Never cap below the RAM tier (`placed ram X GiB` in the start log): below it, experts go to the SSD.

## 1c. "Unlocking" the card: what exists, and what applies to an RTX 5080

Researched 2026-12-13 (sources linked). None of the known unlocks raises this card's inference speed.

| Option | Applies here? | Why / expected gain |
|---|---|---|
| [Zagitta/gpu-unlock](https://github.com/Zagitta/gpu-unlock) (lifts GeForce's half-rate FP16/BF16/TF32-with-FP32-accumulate tensor cap) | **No** | RTX 50 "not supported and unlikely to happen"; Linux only. On older cards it helps prefill 25–55%, "LLM decode: no change". A research repo logged 87 failed attempts on the 5090: the cap is fused ([shuttie/bf16-unlock-blackwell-research](https://github.com/shuttie/bf16-unlock-blackwell-research)). [Windows-GPU-UNLOCK](https://github.com/impacifist/Windows-GPU-UNLOCK) is Ampere-only. |
| Is NVFP4 capped on GeForce? | **No cap** | NVIDIA's whitepapers: FP4 900.4 dense TFLOPS on the 5080, twice its FP8 rate, the same ratio as the RTX PRO 6000. FP8 and BF16 with FP32 accumulate *are* halved (225 / 113 TFLOPS), which touches only Basalt's BF16/FP8 parts (some attention in prefill). |
| P2P patch ([tinygrad](https://github.com/tinygrad/open-gpu-kernel-modules)), vGPU unlock, NVENC patch | No | Multi-GPU, VM splitting, video encoding: Linux and/or irrelevant to one-card inference. |
| Power limit / XOC VBIOS | No | Limit 360 W = max; the card draws ~210 W while generating. Not power-limited. |
| Resizable BAR, PCIe Gen 5 ×16 | Already on | Checked with `nvidia-smi -q`. |
| HAGS (hardware GPU scheduling) | Already on | |
| TCC driver mode | No | GeForce doesn't support it, and not with a display attached. |
| **NVIDIA Control Panel → CUDA – Sysmem Fallback Policy → Prefer No Sysmem Fallback**, per program for `basalt.exe` | Yes (proposed) | Allocations fail instead of silently spilling into shared system memory (what made llama.cpp with `-ot` run at 7 tok/s). Risk: an out-of-memory error instead of a slowdown. No measured speed gain published. |
| "Prefer maximum performance" power mode | Maybe | No measurement found; low risk. |
| Memory overclock (MSI Afterburner, +500 MHz ≈ +3% bandwidth) | Maybe, small | No RTX 50 LLM measurement exists; at most proportional to the share of decode time spent reading VRAM. Risk: driver resets. Needs the user's OK. |
| Locked clocks (`nvidia-smi -lgc/-lmc`, admin) | For repeatable benchmarks only | No speed gain measured. |
| **Display on the iGPU** | Yes (proposed) | Frees the 1–3 GB the desktop holds (step 1) and removes the TDR risk. BIOS change. |

**Where the RAM-held experts run.** Basalt's logs show `pcie=0.0%` and warn `this CPU has no AVX-512: the expert
kernels run on AVX-2`: the ~7 GiB of experts in RAM are computed **on the CPU** by a worker pool (default on this
hybrid CPU: P-cores − 1 + half the E-cores = 15), not copied to the GPU. So for Basalt the levers past VRAM are the CPU
pool, RAM bandwidth and free RAM, not PCIe. This PC has 2×16 GB DDR5-5600 (Samsung M323R2GA3EB0-CWM, JEDEC, no XMP);
Arrow Lake is rated for DDR5-6400 and Intel's 200S Boost allows up to 8000 under warranty, which means a new kit. No
LLM measurement of RAM speed on this platform was found. More RAM (64 GB) would remove the SSD fallback and the
guard stops outright.

Lossless Basalt knobs to sweep (Flash-Next flags apply to Qwen4-35B-A3B): `--pool-workers`, `--pool-affinity`,
`--spec` (verify window, default 8), `--suffix-draft` (prompt lookup, default 3), `--adapt-swaps` (default 96),
`--prefill-cpu-share` (default 0.6), `--vram-reserve-mib`, `--expert-cache`. `--decode-timing` prints where decode
time goes. Results go in [BENCHMARKS.md](BENCHMARKS.md).

## 2. TDR (driver timeout)

A GPU that drives a display gets reset if one kernel runs longer than `TdrDelay` (2 s by default). Long prefills can
trip this. Admin PowerShell, then reboot:

```powershell
New-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -Name TdrDelay -PropertyType DWord -Value 60 -Force
```

Not needed if the display runs from the iGPU.

## 3. Lock pages in memory (large pages)

Without it Basalt uses 4 KiB pages and says so at start. It still works, a little slower. To grant it:
`secpol.msc` → Local Policies → User Rights Assignment → **Lock pages in memory** → add your user, then sign out
and back in. (`secpol.msc` doesn't exist on Windows 11 **Home**, which this machine runs. There the right can only
be granted with `ntrights`-style tools or LGPO, so skipping it is reasonable.)

## 4. Page file / commit charge

Windows charges every GPU allocation and all page-locked RAM to commit (RAM + page file). If Basalt says it can't
pin memory and reports little free commit, set the page file to at least 32 GB: System → Advanced system settings →
Performance → Advanced → Virtual memory. With only ~46 GB free on C:, a larger page file and the 28.5 GB model
compete for space; free some first.

Measured 2026-12-14 (BENCHMARKS 04:00), system-managed page file: idle, the desktop's commit charge is ~38,200 MiB
with an 18,122 MB page file. A `max` start takes it to 62,500–69,600 MiB (Basalt's private bytes ~18,000–18,900, the
rest the driver's backing for its VRAM); Windows grows the page file to 31–39 GB for the start and shrinks it back at
the stop. Free commit while serving: 0.2–2.0 GiB. Nothing failed, but in a 227 MiB moment another program's
allocation could have. **Option (needs the user's yes; not applied):** a fixed page file, initial = maximum =
40,960 MB, so the space is reserved up front instead of grown under pressure. Cost: ~23 GB more of C: held all the
time (54 GB free when idle). Measure before and after: free commit at the start's low point (`commit_free_mib` in
each session; a 5 s sampler like the one in the journal of 2026-12-14).

## 4b. Fast and slow cores (Windows build 26300, since 2026-12-28)

This CPU has 8 fast and 16 slow cores. Since the update of 2026-12-28 Windows puts a program that was started in the background on the slow ones: 6% of its time on a fast core in
[our probe](benchmarks/2026-12-28-background-cores/probe.py), 100% once it asks (`SetProcessInformation`, `ProcessPowerThrottling`, control 1, state 0; BIBLE B-441). The models don't notice: llama.cpp and
Basalt ask for themselves, and three setups on llama.cpp wrote at the same speed either way and as before the update (B-442). Nothing has to be set. `serve.py` asks for the other parts of a server too;
`LOCALLM_FULL_SPEED=0` leaves the choice to Windows.

## 5. Disk

- Nothing reads the model from the disk while it runs (the user's rule, 2026-12-22), so the disk only decides how long a start takes.
  `serve.py` passes `--ple-io ram`, which holds the 10.7 GiB n-gram table in RAM; with the STQ 2.5 v3 pack that fits 32 GB, with NVFP4 it
  doesn't. The `-ssd` presets pass `--ple-io direct`: 4 KiB random reads, ~30 KiB per generated token, so they need an NVMe SSD.
- Keep models out of OneDrive (the default `%LOCALAPPDATA%\locallm` already is). To use another drive:
  `$env:LOCALLM_HOME = 'D:\locallm'` (set it permanently with `setx LOCALLM_HOME D:\locallm`).

## 6. Context and KV cache

| Mode | Context | KV | Measured (NVFP4 pack, reasoning off) |
|---|---|---|---|
| `long` | 256K | NVFP4 (~1.8 GiB ceiling, elastic) | 212 / 447 / 531 / 819; +0.006 KLD vs int8; Basalt borrows expert slots for KV above ~64K |
| `fast` | 64K | int8 | 204 / 437 / 544 / 801 |
| `mtp` | 64K | int8, MTP drafter | 273 / 426 / 513 / 687 (best prose) |
| `max` | 1M | NVFP4 | 218 / 420 / 544 / 782; prompts past ~500K need more free RAM than this desktop has |

Bigger context takes VRAM from the expert cache. Use the smallest context your work needs.

The context *ceiling* itself costs nothing: Basalt's KV cache is elastic and takes expert-cache slots only as a prompt
fills it (1M and 576K ceilings wrote and read 556K prompts alike, BENCHMARKS 2026-12-14 02:56). What a long prompt
costs depends on free RAM at start. Its KV takes the expert cache's last slots (556K: ~2,280 of ~6,000), and Basalt
keeps those slots' experts in RAM only as far as its RAM copy reaches (sized at start: ~1,250 slot copies at 17.75
GiB available, ~2,300 at 19.3–20.3). The rest the CPU reads from the SSD while writing: 556K prompts wrote 506 tok/s
(median) from 19.3 GiB available, 360 at 17.75, and 258 when 33K and 135K requests had come first (BENCHMARKS
2026-12-14 03:07). `serve.py --mode max` warns below 19.3 GiB. Send long prompts back to back with
`--conversation-cache-min-free-mib 8192`, or Basalt's idle slot keeps the last conversation in RAM and the RAM guard
can stop the next read (02:25).

Past ~560K tokens even the largest pinned copy (~11.4 GiB, ~2,250 slot copies, the pin limit) falls short: an 839K
prompt's KV takes ~3,500 slots. There Basalt's own `--ram-reserve-mib 2048` (a ~13 GiB pageable copy, ~3,240 slot
copies) wrote 21% faster than `serve.py`'s pin rule at ~21 GiB available (318 against 263 tok/s, BENCHMARKS
2026-12-14 03:37), at the price of less RAM headroom (the RAM guard stopped one request in four). For `max` with
prompts well past 560K: `--engine-args="--ram-reserve-mib 2048"`. Below that, keep the default.

## 7. Pinning the expert cache (reproducible output)

On a display-attached card the free VRAM moves between starts, so the cache size, and with it greedy output,
can change run to run. Pin it:

```powershell
python scripts/serve.py --engine-args="--expert-cache 3500 --vram-reserve-mib 1024"
```

The aktor recipe uses 5700–6400 slots with ~14 GB free; scale down with free VRAM and benchmark.

## 8. WSL (only for wsl/tensorfold.sh)

`%UserProfile%\.wslconfig` caps WSL at `memory=8GB` (deliberately, for parallel builds in another project).
TensorFold's offload needs ≥24 GiB inside WSL. Raising the cap affects every WSL workload, so it's a trade-off: set
`memory=26GB`, `wsl --shutdown`, run TensorFold, then put it back. Also install the CUDA **13** toolkit inside WSL
from NVIDIA's WSL-Ubuntu repo (toolkit only, never a Linux driver package).

## 9. More RAM, or Linux? What Basalt's community table can and can't say (proposals only)

Basalt's community table (`basalt-bench --community`, preset `community-1`: one cold run per fixture, int8 KV, engine
defaults; other people's PCs, conditions such as open apps unknown) had 155 Qwen4-35B-A3B rows on 2026-12-14
([BENCHMARKS](BENCHMARKS.md#2026-12-14-0655-where-this-pc-sits-among-rtx-5080s-in-basalts-community-table),
[`benchmarks/2026-12-14-community/`](benchmarks/2026-12-14-community/)). Compared on Basalt 0.7.2–0.7.3, one desktop
GPU:

- **More RAM.** This PC's row (32 GB, 488 decode, 15.7K at 64K) sits with the other ≤32 GB Windows RTX 5080s (494,
  494, 388); the three Windows 5080s with more RAM (47, 47, 127 GB) write 525–564 and read 64K prompts at 18.5–19.3K.
  The 5070 Ti rows don't repeat it: on Windows the ≤32 GB ones write a median 526 (3 rows) and the larger ones 482 (8).
  So RAM size alone isn't shown to matter; three rows a side, with different CPUs and RAM speeds, can't separate it.
  What this repo measured is narrower: free RAM *at start* decides placement, pinning and how many borrowed slots
  the RAM copy covers (§1b, §1d). In the pinned, all-in-RAM starts of the chunk sweeps (16.5 to 20 GiB available) the
  agent task wrote at 495–531 tok/s, while prompt reading and 500K+ writing moved with free RAM. More RAM would help
  long prompts here, not short-answer writing. A 2×24 or 2×32 GB DDR5 kit is a purchase; check the board's QVL. RAM
  speed matters less: one Linux 5080 owner measured 588.5 decode at DDR5-4600 and 586.8 at 3600.
- **Linux.** Overall, the Linux rows' median decode is 13–20% above the Windows rows' (5080 610 vs 510, 5070 Ti 546
  vs 483, 5060 Ti 337 vs 293), with prompt reading about level. With RAM size matched the gap is smaller and mixed:
  5080 >32 GB +10% (10 Linux rows, 3 Windows; two of the Linux ones overclocked), 5070 Ti ≤32 GB +6%, 5070 Ti >32 GB
  −1%, 5060 Ti >32 GB +13%. The two Linux Arrow Lake 5080s write 646 and 684. There may be something there (no desktop on the card, no DXGI budget on
  pinned memory), but these rows don't size it. A dual-boot install is a system change. WSL2 rows exist only for
  RTX 5090s, where every expert fits in VRAM, so they say nothing about a 16 GB card.
