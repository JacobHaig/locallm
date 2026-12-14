# Shared helpers. Dot-source from the other scripts: . "$PSScriptRoot\common.ps1"
# Windows PowerShell 5.1 compatible. Keep this file ASCII-only (5.1 reads BOM-less files as ANSI).

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$RepoRoot = Split-Path -Parent $PSScriptRoot
$Pins = Get-Content -Raw (Join-Path $RepoRoot 'config\pins.json') | ConvertFrom-Json

# Binaries and models live OUTSIDE the repo: the repo sits in OneDrive, and syncing or evicting a
# 28 GB memory-mapped model file breaks serving. Override with $env:LOCALLM_HOME (e.g. D:\locallm).
if ($env:LOCALLM_HOME) { $LocalLmHome = $env:LOCALLM_HOME } else { $LocalLmHome = Join-Path $env:LOCALAPPDATA 'locallm' }
$RuntimeDir = Join-Path $LocalLmHome 'runtime'
$ModelDir   = Join-Path $LocalLmHome 'models'
$LogDir     = Join-Path $LocalLmHome 'logs'
$Cuda13Dir  = Join-Path $RuntimeDir 'cuda13'

function Write-Step([string]$msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Write-Ok([string]$msg)   { Write-Host "  ok   $msg" -ForegroundColor Green }
function Write-Warn2([string]$msg){ Write-Host "  warn $msg" -ForegroundColor Yellow }
function Write-Bad([string]$msg)  { Write-Host "  FAIL $msg" -ForegroundColor Red }

function Ensure-Dir([string]$path) {
    if (-not (Test-Path $path)) { New-Item -ItemType Directory -Force -Path $path | Out-Null }
}

function Get-FreeBytes([string]$path) {
    Ensure-Dir $path
    $root = [System.IO.Path]::GetPathRoot((Resolve-Path $path).Path)
    return (New-Object System.IO.DriveInfo($root)).AvailableFreeSpace
}

function Assert-Sha256([string]$file, [string]$expected) {
    $actual = (Get-FileHash -Algorithm SHA256 -Path $file).Hash.ToLower()
    if ($actual -ne $expected.ToLower()) {
        throw "SHA-256 mismatch for $file`n  expected $expected`n  actual   $actual"
    }
}

# Download a pinned zip (curl.exe ships with Windows and resumes; Invoke-WebRequest is slow on 5.1),
# verify its hash, and extract it to $dest. Skips work already done.
function Install-PinnedZip($pin, [string]$dest) {
    $stamp = Join-Path $dest '.locallm-sha256'
    if ((Test-Path $stamp) -and ((Get-Content $stamp -Raw).Trim() -eq $pin.sha256)) {
        Write-Ok "$dest already at $($pin.version)"
        return
    }
    $cache = Join-Path $LocalLmHome 'downloads'
    Ensure-Dir $cache
    $zip = Join-Path $cache ([System.IO.Path]::GetFileName($pin.url))
    if (-not ((Test-Path $zip) -and ((Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower() -eq $pin.sha256))) {
        Write-Step "Downloading $($pin.url)"
        & "$env:SystemRoot\System32\curl.exe" -L --fail --retry 3 -C - -o $zip $pin.url
        if ($LASTEXITCODE -ne 0) { throw "download failed: $($pin.url)" }
    }
    Assert-Sha256 $zip $pin.sha256
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Ensure-Dir $dest
    Expand-Archive -Path $zip -DestinationPath $dest -Force
    # Flatten a single top-level folder (basalt-vX.Y.Z-windows-x64\...).
    $children = @(Get-ChildItem $dest)
    if ($children.Count -eq 1 -and $children[0].PSIsContainer) {
        Get-ChildItem -Force $children[0].FullName | Move-Item -Destination $dest
        Remove-Item -Force $children[0].FullName
    }
    Set-Content -Path $stamp -Value $pin.sha256 -NoNewline
    Write-Ok "installed $($pin.version) -> $dest"
}

function Find-Hf {
    $hf = Get-Command hf -ErrorAction SilentlyContinue
    if ($hf) { return $hf.Source }
    $uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($uv) { return 'uvx-hf' }
    throw "Need the Hugging Face CLI: 'pip install -U huggingface_hub' or install uv (https://docs.astral.sh/uv/)."
}

# Download pinned model files with the HF CLI (resumable), then verify every file's SHA-256.
function Install-PinnedModel([string]$name) {
    $m = $Pins.models.$name
    if (-not $m) { throw "unknown model '$name'. Known: $(($Pins.models.PSObject.Properties.Name) -join ', ')" }
    $dest = Join-Path $ModelDir $name
    Ensure-Dir $dest
    $files = @($m.files.PSObject.Properties.Name)

    # A file another installed model pins with the same hash (the n-gram table is shared) is hard-linked, not downloaded.
    foreach ($f in $files) {
        $target = Join-Path $dest $f
        if (Test-Path $target) { continue }
        foreach ($other in $Pins.models.PSObject.Properties) {
            if ($other.Name -eq $name) { continue }
            foreach ($of in $other.Value.files.PSObject.Properties) {
                $src = Join-Path (Join-Path $ModelDir $other.Name) $of.Name
                if ($of.Value -eq $m.files.$f -and (Test-Path $src) -and -not (Test-Path $target)) {
                    Ensure-Dir (Split-Path $target)
                    New-Item -ItemType HardLink -Path $target -Target $src | Out-Null
                    Write-Ok "linked $f from $($other.Name)"
                }
            }
        }
    }

    $missing = 0
    foreach ($f in $files) { if (-not (Test-Path (Join-Path $dest $f))) { $missing++ } }
    if ($m.extra_files) { foreach ($f in $m.extra_files) { if (-not (Test-Path (Join-Path $dest $f))) { $missing++ } } }
    if ($missing -gt 0) {
        $free = Get-FreeBytes $dest
        $need = [int64]$m.bytes + 2GB
        if ($free -lt $need) {
            throw ("Not enough disk on {0}: {1:N1} GB free, {2:N1} GB needed for '{3}'. Free space, or set `$env:LOCALLM_HOME to another drive." -f $dest, ($free/1GB), ($need/1GB), $name)
        }
        Write-Step ("Downloading {0} ({1:N1} GB) from {2}@{3}" -f $name, ($m.bytes/1GB), $m.repo, $m.revision.Substring(0,8))
        $hf = Find-Hf
        $want = @($files | Where-Object { -not (Test-Path (Join-Path $dest $_)) }) + @($m.extra_files | Where-Object { $_ })
        $hfArgs = @('download', $m.repo) + $want + @('--revision', $m.revision, '--local-dir', $dest)
        # Out-Host: hf prints the download path to stdout, which would otherwise become part of this function's return value.
        if ($hf -eq 'uvx-hf') { & uvx --from 'huggingface_hub[cli]' hf @hfArgs | Out-Host } else { & $hf @hfArgs | Out-Host }
        if ($LASTEXITCODE -ne 0) { throw "hf download failed for $name" }
    }
    Write-Step "Verifying SHA-256 of $name (takes a minute on 30 GB)"
    foreach ($f in $files) {
        Assert-Sha256 (Join-Path $dest $f) $m.files.$f
        Write-Ok $f
    }
    return $dest
}

function Get-GpuFreeMiB {
    $line = & nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>$null | Select-Object -First 1
    if ($line) { return [int]$line.Trim() } else { return -1 }
}

function Get-RamAvailableGiB {
    # Windows' "Available" memory (free + standby), the figure Basalt's expert placement follows at start.
    return [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
}

function Add-Cuda13ToPath {
    if (-not (Test-Path (Join-Path $Cuda13Dir 'cublas64_13.dll'))) {
        throw "CUDA 13 runtime missing in $Cuda13Dir. Run: .\scripts\install.ps1 -Stack basalt (or llamacpp)"
    }
    if (-not ($env:PATH -split ';' | Where-Object { $_ -eq $Cuda13Dir })) { $env:PATH = "$Cuda13Dir;$env:PATH" }
}
