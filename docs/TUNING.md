# Tuning an RTX 5080 desktop for the 16 GB recipes

`scripts\doctor.ps1` checks all of this and changes none of it. Each step below is a manual, deliberate change.
Measured on this PC (2026-12-13), in order of impact: **free RAM**, then **VRAM held by other apps**. The card itself
is not the limit: PCIe Gen 5 ×16, Resizable BAR on, ~210 W of its 360 W while generating, ≤59 °C, no throttling.

## 1. Free the card's VRAM (biggest win)

Basalt sizes its expert cache from *free* VRAM at start. Every GiB the desktop holds is a GiB of experts served
from RAM over PCIe instead of from VRAM. Published 16 GB numbers assume ~15.5 GiB free; this desktop has measured
11–14 GiB free depending on what's open.

- **Run the display from the iGPU.** The Core Ultra 9 285K has Intel graphics. Enable it in the BIOS (often
  "iGPU Multi-Monitor" / "Primary Display: IGFX"), plug the monitor into the motherboard, and the 5080 becomes
  compute-only. Windows can still render games on the 5080 (Settings → Display → Graphics).
- Otherwise, close browsers, Electron apps, and anything with GPU acceleration before `serve.ps1`, and turn off
  hardware acceleration in apps that stay open. `doctor.ps1` lists who holds VRAM; measured on 2026-12-13: desktop
  compositor (dwm) ~1.2 GB, Discord ~0.9 GB, Brave ~0.5 GB, Orca ~0.2 GB, T3 Code ~0.1 GB. Discord and Brave both have
  a "hardware acceleration" switch in their settings.
- Check with `nvidia-smi --query-gpu=memory.used,memory.free --format=csv`.

If VRAM stays tight: `-Mode mtp` (the MTP drafter is ~0.5 GiB smaller than DFlash2, and was the best free-prose
mode measured).

## 1b. Keep RAM free (the biggest factor measured so far)

The NVFP4 pack puts ~12.5 GiB on the GPU and ~7 GiB of experts in RAM. Basalt sizes that RAM tier from free RAM at
start, leaves the OS file cache a floor, and puts whatever doesn't fit **on the SSD**:

| Free RAM at load | What Basalt did | Measured |
|---|---|---|
| 17–21 GiB | 7.0–7.4 GiB of experts in RAM | 447 tok/s code, 819 edit, 13–18K prefill |
| 8.7 GiB (a build running beside it) | 1.0 GiB in RAM, **7.3 GiB on the SSD** | agent task: 124 tok/s write, 2.8K prefill |

The start log says it: `N experts on SSD (X GiB) · free X GiB RAM`. While serving, the RAM guard
(`--ram-reserve-mib`, default 2048) holds requests when free RAM falls under 2 GiB and stops a running one when it
stays critical; that ended the 555K-token test. Compilers, browsers and games started *after* the server is up eat
into the same room. `scripts\matrix.py --min-free-ram-gib 17` waits for the room before each benchmark config.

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

## 5. Disk

- `--ple-io direct` reads the 10.7 GiB n-gram table in 4 KiB random reads per token, so it needs an **NVMe SSD**.
  On a rotational disk use `--ple-io ram` (locks the table in RAM; needs ≥48 GB RAM).
- Keep models out of OneDrive (the default `%LOCALAPPDATA%\locallm` already is). To use another drive:
  `$env:LOCALLM_HOME = 'D:\locallm'` (set it permanently with `setx LOCALLM_HOME D:\locallm`).

## 6. Context and KV cache

| Mode | Context | KV | Measured (NVFP4 pack, reasoning off) |
|---|---|---|---|
| `long` (default) | 256K | NVFP4 (~1.8 GiB ceiling, elastic) | 212 / 447 / 531 / 819; +0.006 KLD vs int8; Basalt borrows expert slots for KV above ~64K |
| `fast` | 64K | int8 | 204 / 437 / 544 / 801 |
| `mtp` | 64K | int8, MTP drafter | 273 / 426 / 513 / 687 (best prose) |
| `max` | 1M | NVFP4 | 218 / 420 / 544 / 782; prompts past ~500K need more free RAM than this desktop has |

Bigger context takes VRAM from the expert cache. Use the smallest context your work needs.

## 7. Pinning the expert cache (reproducible output)

On a display-attached card the free VRAM moves between starts, so the cache size, and with it greedy output,
can change run to run. Pin it:

```powershell
.\scripts\serve.ps1 -EngineArgs '--expert-cache 3500 --vram-reserve-mib 1024'
```

The aktor recipe uses 5700–6400 slots with ~14 GB free; scale down with free VRAM and benchmark.

## 8. WSL (only for wsl/tensorfold.sh)

`%UserProfile%\.wslconfig` caps WSL at `memory=8GB` (deliberately, for parallel builds in another project).
TensorFold's offload needs ≥24 GiB inside WSL. Raising the cap affects every WSL workload, so it's a trade-off: set
`memory=26GB`, `wsl --shutdown`, run TensorFold, then put it back. Also install the CUDA **13** toolkit inside WSL
from NVIDIA's WSL-Ubuntu repo (toolkit only, never a Linux driver package).
