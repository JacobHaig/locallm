<#
.SYNOPSIS
  Install an inference stack and its model, pinned and hash-checked.

.EXAMPLE
  .\scripts\install.ps1                         # Basalt + stock NVFP4 pack, 34.4 GB (recommended)
  .\scripts\install.ps1 -Model basalt-stq-3.0   # STQ 3.0 bpw pack, 28.5 GB: less disk, slower and less accurate
  .\scripts\install.ps1 -Stack llamacpp         # llama.cpp + Unsloth UD-IQ4_XS GGUF (fallback)
  .\scripts\install.ps1 -Stack qwen4fast        # chenwainuo/qwen4_fast + IQ3_XXS track
  .\scripts\install.ps1 -SkipModel              # runtime only (about 1 GB)
  .\scripts\install.ps1 -RuntimePin basalt-v0.8.0 -SkipModel   # another pinned Basalt, beside the default
#>
param(
    [ValidateSet('basalt', 'llamacpp', 'qwen4fast')] [string]$Stack = 'basalt',
    [string]$Model,
    [switch]$SkipModel,
    [string]$RuntimePin = 'basalt'   # Basalt only: a "basalt*" release pin in config\pins.json -> runtime\<pin>
)
. "$PSScriptRoot\common.ps1"

if (-not $Model) { $Model = @{ basalt = 'basalt-nvfp4'; llamacpp = 'gguf-iq4xs'; qwen4fast = 'qwen4fast-iq3xxs' }[$Stack] }
if ($Stack -eq 'basalt' -and $Model -notlike 'basalt-*') { throw "Stack basalt needs a basalt-* model" }
if ($Stack -eq 'llamacpp' -and $Model -notlike 'gguf-*') { throw "Stack llamacpp needs a gguf-* model" }
if ($Stack -eq 'qwen4fast' -and $Model -notlike 'qwen4fast-*') { throw "Stack qwen4fast needs a qwen4fast-* model" }

Write-Step "LOCALLM_HOME = $LocalLmHome"
Ensure-Dir $RuntimeDir; Ensure-Dir $ModelDir; Ensure-Dir $LogDir

# CUDA 13 runtime + cuBLAS 13 (both stacks). Your system CUDA 12.9 toolkit is not used.
Write-Step "CUDA 13 runtime DLLs"
Install-PinnedZip $Pins.runtimes.cuda13 $Cuda13Dir

if ($Stack -eq 'basalt') {
    $pin = $Pins.runtimes.$RuntimePin
    if ($RuntimePin -notlike 'basalt*' -or -not $pin.url) { throw "No Basalt release pin '$RuntimePin' in config\pins.json" }
    $dir = Join-Path $RuntimeDir $RuntimePin
    Write-Step "Basalt $($pin.version)"
    Install-PinnedZip $pin $dir

    # basalt serve runs a Python server as a child, using <archive>\.venv when present (docs/platforms.md).
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw "Basalt needs uv: winget install astral-sh.uv" }
    Write-Step "Python 3.12 environment for the Basalt server"
    Push-Location $dir
    try {
        if (Test-Path 'uv.lock') {   # v0.8.0 on
            & uv sync --locked --python 3.12; if ($LASTEXITCODE -ne 0) { throw "uv sync failed" }
        } else {
            if (-not (Test-Path '.venv\Scripts\python.exe')) {
                & uv venv --python 3.12 .venv; if ($LASTEXITCODE -ne 0) { throw "uv venv failed" }
            }
            & uv pip install --python .venv\Scripts\python.exe -r requirements.txt; if ($LASTEXITCODE -ne 0) { throw "uv pip install failed" }
        }
    } finally { Pop-Location }

    Add-Cuda13ToPath
    Write-Step "Smoke test: engine version and GPU detection"
    Push-Location $dir
    try {
        & .\bin\basalt.exe --version
        $plan = (& .\bin\basalt.exe --gpu-plan 2>&1 | Out-String) | ConvertFrom-Json
        if ($plan.error -or $plan.visible_count -lt 1) { throw "Basalt cannot see a GPU: $($plan.error)" }
        Write-Ok ("Basalt sees: {0}" -f (($plan.cards | ForEach-Object { $_.name }) -join ', '))
    } finally { Pop-Location }
}
elseif ($Stack -eq 'qwen4fast') {
    # Engine binaries (CUDA 12 DLLs inside) go next to tools\serve.py from the same tag, where serve.py looks for them.
    $bin = Join-Path $RuntimeDir 'qwen4fast-bin'
    $dir = Join-Path $RuntimeDir 'qwen4fast'
    Write-Step "qwen4_fast $($Pins.runtimes.qwen4fast.version)"
    Install-PinnedZip $Pins.runtimes.qwen4fast $bin
    Install-PinnedZip $Pins.runtimes.'qwen4fast-src' $dir
    Copy-Item (Join-Path $bin '*.exe'), (Join-Path $bin '*.dll') $dir -Force
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw "qwen4_fast's server needs uv: winget install astral-sh.uv" }
    Push-Location $dir
    try {
        if (-not (Test-Path '.venv\Scripts\python.exe')) {
            & uv venv --python 3.12 .venv; if ($LASTEXITCODE -ne 0) { throw "uv venv failed" }
        }
        & uv pip install --python .venv\Scripts\python.exe tokenizers jinja2; if ($LASTEXITCODE -ne 0) { throw "uv pip install failed" }
        Write-Step "Smoke test: GPU detection"
        cmd /c '.\qwen4_fast_iq.exe --help 2>&1' | Select-String 'GPU:' | Out-Host  # it prints to stderr
    } finally { Pop-Location }
}
else {
    $dir = Join-Path $RuntimeDir 'llamacpp'
    Write-Step "llama.cpp $($Pins.runtimes.llamacpp.version) (CUDA 13.5, native sm_120)"
    Install-PinnedZip $Pins.runtimes.llamacpp $dir
    Add-Cuda13ToPath
    & (Join-Path $dir 'llama-server.exe') --version
}

if (-not $SkipModel) {
    $path = Install-PinnedModel $Model
    Write-Ok "model ready: $path"
}

Write-Host ""
Write-Host "Next: .\scripts\serve.ps1 -Stack $Stack -Model $Model" -ForegroundColor Green
