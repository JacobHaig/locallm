<#
.SYNOPSIS
  Check this machine against what the fast Qwen4-35B-A3B stacks need. Read-only; changes nothing.
#>
. "$PSScriptRoot\common.ps1"
$problems = 0

Write-Step "GPU"
$gpu = & nvidia-smi --query-gpu=name,driver_version,compute_cap,memory.total,memory.used,memory.free --format=csv,noheader,nounits 2>$null | Select-Object -First 1
if (-not $gpu) { Write-Bad "nvidia-smi not found or no NVIDIA GPU"; $problems++ }
else {
    $g = $gpu -split ',\s*'
    Write-Ok ("{0}, driver {1}, sm_{2}, {3} MiB total" -f $g[0], $g[1], ($g[2] -replace '\.',''), $g[3])
    if ($g[2] -ne '12.0') { Write-Warn2 "Not a desktop Blackwell (sm_120). The presets here are tuned for RTX 50-series 16 GB." }
    if ([double]($g[1] -split '\.')[0] -lt 580) { Write-Bad "Driver older than R580; Basalt and CUDA 13 need R580+"; $problems++ }
    $used = [int]$g[4]; $freeV = [int]$g[5]
    if ($used -gt 1500) {
        Write-Warn2 ("{0} MiB VRAM already in use by other processes. Every GiB here is a GiB of experts that falls back to RAM." -f $used)
        Write-Warn2 "Biggest fix: plug the monitor into the motherboard (iGPU) so the 5080 is compute-only. See docs/TUNING.md."
    } else { Write-Ok "$freeV MiB VRAM free" }
    # nvidia-smi shows N/A per process under WDDM; Windows' own GPU counters have the numbers.
    $samples = (Get-Counter '\GPU Process Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
        Where-Object { $_.CookedValue -gt 50MB }
    $byApp = $samples | ForEach-Object {
        $procId = [int]($_.InstanceName -replace '^pid_(\d+)_.*', '$1')
        [pscustomobject]@{ Name = (Get-Process -Id $procId -ErrorAction SilentlyContinue).ProcessName; MB = $_.CookedValue / 1MB }
    } | Where-Object { $_.Name -and $_.Name -notmatch '^(basalt|llama-server|qwen4_fast.*)$' } |
        Group-Object Name | ForEach-Object { [pscustomobject]@{ Name = $_.Name; MB = [int]($_.Group | Measure-Object MB -Sum).Sum } } |
        Sort-Object MB -Descending
    if ($byApp) {
        Write-Host "  VRAM held by other apps (close them, or turn off their hardware acceleration)."
        Write-Host "  Windows counters: they can add up to more than nvidia-smi shows, as WDDM evicts idle apps' memory:"
        foreach ($a in $byApp) {
            $hint = if ($a.Name -eq 'dwm') { '  (Windows desktop; only the iGPU frees this)' } else { '' }
            Write-Host ("    {0,6} MiB  {1}{2}" -f $a.MB, $a.Name, $hint)
        }
    }
}
$adapters = @(Get-CimInstance Win32_VideoController | Where-Object { $_.Name -notmatch 'NVIDIA' -and $_.Name -notmatch 'Basic Display' -and $_.Name -notmatch 'Virtual' })
if ($adapters.Count -eq 0) { Write-Warn2 "No integrated GPU visible to Windows (disabled in BIOS?). Enabling it lets the desktop leave the 5080's VRAM alone." }
else { Write-Ok ("Other display adapter(s): {0}" -f (($adapters | ForEach-Object { $_.Name }) -join ', ')) }

Write-Step "System memory"
$ramGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
$os = Get-CimInstance Win32_OperatingSystem
$availGB = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
if ($ramGB -lt 24) { Write-Bad "$ramGB GB RAM; the 16 GB recipes need >= 24 GB (32 GB recommended)"; $problems++ }
elseif ($availGB -lt 16) { Write-Warn2 "$ramGB GB RAM, $availGB GB available now. NVFP4 keeps every expert in RAM only with >= 16 GB available at server start (15 with --vision off); below that some are read from the SSD (0.4-0.5x speed). Apps holding RAM are listed below." }
else { Write-Ok "$ramGB GB RAM ($availGB GB available now: enough to keep every NVFP4 expert in RAM, >= 16 GB at server start)." }
if ($availGB -lt 16) {
    Write-Host "  Apps holding the most RAM (working set, summed per app; close or wait for them, this script never does):"
    Get-Process | Group-Object ProcessName | ForEach-Object {
        [pscustomobject]@{ Name = $_.Name; MB = [int](($_.Group | Measure-Object WorkingSet64 -Sum).Sum / 1MB) }
    } | Sort-Object MB -Descending | Select-Object -First 8 | ForEach-Object { Write-Host ("        {0,-28} {1,6} MB" -f $_.Name, $_.MB) }
}
$commitFreeGB = [math]::Round($os.FreeVirtualMemory / 1MB, 1)   # KB -> GB
$pf = Get-CimInstance Win32_PageFileUsage | Select-Object -First 1
if ($pf) { Write-Ok ("Page file {0} MB; free commit now {1} GB" -f $pf.AllocatedBaseSize, $commitFreeGB) }
else { Write-Warn2 "No page file. Windows charges pinned RAM and GPU allocations to commit; a load may fail to pin." }
if ($commitFreeGB -lt 20) { Write-Warn2 "Low free commit. If Basalt reports it cannot pin memory, enlarge the page file." }

Write-Step "Disk ($LocalLmHome)"
$freeDisk = Get-FreeBytes $LocalLmHome
$freeGB = [math]::Round($freeDisk / 1GB, 1)
$needGB = [math]::Round($Pins.models.'basalt-nvfp4'.bytes / 1GB + 3, 1)
$haveModel = Test-Path (Join-Path $ModelDir 'basalt-nvfp4')
if ($freeGB -lt $needGB -and -not $haveModel) { Write-Bad "$freeGB GB free; the default model needs ~$needGB GB. Free space or set `$env:LOCALLM_HOME to another NVMe drive."; $problems++ }
else { Write-Ok "$freeGB GB free" }
if ($LocalLmHome -match 'OneDrive') { Write-Bad "LOCALLM_HOME is inside OneDrive; models must not sync. Point it elsewhere."; $problems++ }
$disk = Get-PhysicalDisk | Where-Object { $_.DeviceId -eq '0' } | Select-Object -First 1
if ($disk -and $disk.MediaType -eq 'HDD') { Write-Warn2 "Rotational disk: use --ple-io ram instead of direct (needs >= 48 GB RAM)." }

Write-Step "Windows settings"
$tdr = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -Name TdrDelay -ErrorAction SilentlyContinue).TdrDelay
if (-not $tdr) { Write-Warn2 "TdrDelay not set (Windows default 2 s). A display-attached GPU can hit a driver timeout during long kernels. See docs/TUNING.md." }
else { Write-Ok "TdrDelay = $tdr s" }
$priv = (& "$env:SystemRoot\System32\whoami.exe" /priv) -match 'SeLockMemoryPrivilege'
if ($priv) { Write-Ok "Lock pages in memory: granted (large pages)" }
else { Write-Warn2 "'Lock pages in memory' not granted: Basalt falls back to 4 KiB pages (works, slightly slower). See docs/TUNING.md." }

Write-Step "Tools"
foreach ($t in @('uv', 'hf', 'curl.exe', 'python')) {
    $c = Get-Command $t -ErrorAction SilentlyContinue
    if ($c) { Write-Ok "$t -> $($c.Source)" }
    elseif ($t -eq 'uv') { Write-Bad "uv missing (Basalt's Python server needs it): winget install astral-sh.uv"; $problems++ }
    elseif ($t -eq 'hf') { Write-Warn2 "hf CLI missing; install.ps1 falls back to uvx" }
    else { Write-Warn2 "$t missing" }
}

Write-Step "Installed runtimes ($RuntimeDir)"
foreach ($r in @('cuda13', 'basalt', 'llamacpp')) {
    $stamp = Join-Path (Join-Path $RuntimeDir $r) '.locallm-sha256'
    if (Test-Path $stamp) {
        if ((Get-Content $stamp -Raw).Trim() -eq $Pins.runtimes.$r.sha256) { Write-Ok "$r $($Pins.runtimes.$r.version)" }
        else { Write-Warn2 "$r installed but not the pinned version; re-run install.ps1" }
    } else { Write-Host "  --   $r not installed" }
}
foreach ($name in $Pins.models.PSObject.Properties.Name) {
    $f = Join-Path (Join-Path $ModelDir $name) (@($Pins.models.$name.files.PSObject.Properties.Name)[0])
    if (Test-Path $f) { Write-Ok "model $name" }
}

Write-Host ""
if ($problems -eq 0) { Write-Host "No blocking problems." -ForegroundColor Green } else { Write-Host "$problems blocking problem(s)." -ForegroundColor Red; exit 1 }
