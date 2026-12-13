<#
.SYNOPSIS
  Start an OpenAI-compatible server for Qwen4-35B-A3B at http://127.0.0.1:8090/v1

.PARAMETER Mode
  fast    64K context, int8 KV. Highest decode speed. (default)
  long    256K context, NVFP4 KV (Basalt) / q8_0 KV at 128K (llama.cpp).
  mtp     Basalt only: MTP drafter instead of DFlash2. ~0.5 GiB less VRAM; try when VRAM is tight.
  (qwen4fast: fast = 64K int8 KV, long = 256K int4 KV; DFlash2 + suffix-automaton "hybrid" drafting in both.)

.EXAMPLE
  .\scripts\serve.ps1
  .\scripts\serve.ps1 -Mode long
  .\scripts\serve.ps1 -Stack llamacpp
  .\scripts\serve.ps1 -Model basalt-nvfp4
  .\scripts\serve.ps1 -Stack qwen4fast
  .\scripts\serve.ps1 -DryRun
  .\scripts\serve.ps1 -EngineArgs '--expert-cache 3500'   # extra engine flags, appended verbatim
#>
param(
    [ValidateSet('basalt', 'llamacpp', 'qwen4fast')] [string]$Stack = 'basalt',
    [string]$Model,
    [ValidateSet('fast', 'long', 'mtp')] [string]$Mode = 'fast',
    [int]$Port = 8090,
    [string]$Listen = '127.0.0.1',
    [switch]$DryRun,
    [string]$EngineArgs = ''
)
. "$PSScriptRoot\common.ps1"

if (-not $Model) { $Model = @{ basalt = 'basalt-stq-3.0'; llamacpp = 'gguf-iq4xs'; qwen4fast = 'qwen4fast-iq3xxs' }[$Stack] }
$m = $Pins.models.$Model
if (-not $m) { throw "unknown model '$Model'" }
$modelFile = Join-Path (Join-Path $ModelDir $Model) (@($m.files.PSObject.Properties.Name)[0])
if (-not (Test-Path $modelFile) -and -not $DryRun) { throw "Model not installed: $modelFile`nRun: .\scripts\install.ps1 -Stack $Stack -Model $Model" }

Add-Cuda13ToPath

$free = Get-GpuFreeMiB
if ($free -ge 0 -and $free -lt 14000) {
    Write-Warn2 ("Only {0} MiB VRAM free. Published 16 GB numbers assume ~15.5 GiB. Fewer experts will stay on the GPU." -f $free)
    Write-Warn2 "Close GPU-heavy apps (browsers, games, Electron apps), or drive the display from the iGPU. See docs/TUNING.md."
    if ($Model -eq 'basalt-stq-3.0' -and $free -lt 12000) { Write-Warn2 "Also consider -Model basalt-stq-2.75 (install it first)." }
}

if ($Stack -eq 'basalt') {
    $dir = Join-Path $RuntimeDir 'basalt'
    $exe = Join-Path $dir 'bin\basalt.exe'
    # --ple-io direct streams the 10.7 GiB n-gram table from disk: ~12-14 GiB process RAM, safe on 32 GB Windows.
    $cmdArgs = @('serve', '--model', $modelFile, '--gpu', '0', '--host', $Listen, '--port', "$Port", '--ple-io', 'direct', '--vision', 'dynamic')
    switch ($Mode) {
        'fast' { $cmdArgs += @('--kv', 'int8', '--max-context', '65536') }
        'long' { $cmdArgs += @('--kv', 'nvfp4', '--max-context', '262144') }
        'mtp'  { $cmdArgs += @('--kv', 'int8', '--max-context', '65536', '--drafter', 'mtp') }
    }
}
elseif ($Stack -eq 'qwen4fast') {
    if ($Mode -eq 'mtp') { throw "Mode mtp is Basalt-only." }
    $dir = Join-Path $RuntimeDir 'qwen4fast'
    $exe = Join-Path $dir '.venv\Scripts\python.exe'
    if ($Mode -eq 'long') { $ctx = @('--max-seq', '262144', '--kv', 'int4') } else { $ctx = @('--max-seq', '65536', '--kv', 'int8') }
    $cmdArgs = @('tools\serve.py', '--models-dir', (Join-Path $ModelDir $Model), '--track', 'iq3_xxs', '--mode', 'hybrid',
        '--host', $Listen, '--port', "$Port", '--model-id', 'qwen4') + $ctx
}
else {
    if ($Mode -eq 'mtp') { throw "Mode mtp is Basalt-only; llama.cpp always uses the built-in MTP head." }
    $dir = Join-Path $RuntimeDir 'llamacpp'
    $exe = Join-Path $dir 'llama-server.exe'
    if ($Mode -eq 'long') { $ctx = '131072' } else { $ctx = '32768' }
    # --fit (default on) sizes GPU layers / CPU experts to free VRAM. Don't add -ot: any tensor override makes
    # --fit abort, and the weights then overflow into WDDM shared memory (measured: 7 tok/s instead of 50-110).
    # MTP is grafted into every Unsloth quant; draft-mtp uses it. Sampling = Qwen's thinking-mode defaults.
    $cmdArgs = @('-m', $modelFile, '--host', $Listen, '--port', "$Port", '-c', $ctx, '-fa', 'on',
        '-ctk', 'q8_0', '-ctv', 'q8_0',
        '--spec-type', 'draft-mtp', '--spec-draft-n-max', '3',
        '--temp', '1.0', '--top-p', '0.95', '--top-k', '20', '--min-p', '0.0', '--alias', 'qwen4')
}
if ($EngineArgs.Trim()) { $cmdArgs += @($EngineArgs.Trim() -split '\s+') }

Write-Step "$Stack / $Model / mode $Mode"
Write-Host "  $exe $($cmdArgs -join ' ')"
if ($DryRun) { return }

Write-Host "  API: http://${Listen}:$Port/v1   (Ctrl+C to stop)" -ForegroundColor Green
Push-Location $dir
try { & $exe @cmdArgs } finally { Pop-Location }
