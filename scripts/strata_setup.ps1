<#
.SYNOPSIS
  Make Strata's run config for one mode, so serve.ps1 -Stack strata can serve it in the foreground.

.DESCRIPTION
  Strata (Niko1221/Strata, Terminal 0.1.80 in <LOCALLM_HOME>\runtime\strata) builds its run config inside
  `strata launch`, which starts a background server. This script:
  1. hard-links the pinned Balanced-v3 files (config/pins.json "strata-balanced-v3") into the layout and names Strata
     looks for (<LOCALLM_HOME>\models\strata\models\qwen4-35b-a3b\: -Balanced.strata, -PLE-Q4.gguf, -MTP.strata),
     so nothing is downloaded or copied;
  2. runs `strata launch` once (engine components in <LOCALLM_HOME>\runtime\strata\components; vision off, MTP on,
     one request at a time, no tuning, this computer only, no API key) and waits until it serves;
  3. copies the run config it wrote (%LOCALAPPDATA%\Strata\launch\<name>.json) to
     <LOCALLM_HOME>\runtime\strata\run-<mode>.json and stops the launch.
  The GPU and ~15 GiB of free RAM are needed while it runs; don't run it during a test.

.EXAMPLE
  .\scripts\strata_setup.ps1 -Mode fast     # 64K context, int8 KV
  .\scripts\strata_setup.ps1 -Mode long     # 256K context, int8 KV
#>
param(
    [ValidateSet('fast', 'long')] [string]$Mode = 'fast',
    [string]$Kv = 'int8',
    [int]$Port = 8090
)
. "$PSScriptRoot\common.ps1"

$pin = $Pins.models.'strata-balanced-v3'
$src = Join-Path $ModelDir 'strata-balanced-v3'
$dataDir = Join-Path $ModelDir 'strata'
$dst = Join-Path $dataDir 'models\qwen4-35b-a3b'
$names = [ordered]@{
    'Qwen4-35B-A3B-Balanced-v3.strata'           = 'Qwen4-35B-A3B-Balanced.strata'
    'Qwen4-35B-A3B-PLE-Q4.gguf'                  = 'Qwen4-35B-A3B-PLE-Q4.gguf'
    'Qwen4-35B-A3B-MTP-ptq-e45bb9529f2e.strata'  = 'Qwen4-35B-A3B-MTP.strata'
}
Ensure-Dir $dst
foreach ($k in $names.Keys) {
    if (-not $pin.files.$k) { throw "strata-balanced-v3 has no pinned file $k" }
    $from = Join-Path $src $k
    if (-not (Test-Path $from)) { throw "Missing $from. Run: . .\scripts\common.ps1; Install-PinnedModel strata-balanced-v3" }
    $to = Join-Path $dst $names[$k]
    if (-not (Test-Path $to)) { New-Item -ItemType HardLink -Path $to -Target $from | Out-Null; Write-Ok "linked $($names[$k])" }
}

$root = Join-Path $RuntimeDir 'strata'
$env:STRATA_COMPONENTS_DIR = Join-Path $root 'components'
$env:PYTHONUTF8 = '1'
$strata = Join-Path $root 'terminal\0.1.80\bin\strata.cmd'
$ctx = if ($Mode -eq 'long') { '256k' } else { '64k' }
$preset = "locallm-$Mode"
$launchDir = Join-Path $env:LOCALAPPDATA 'Strata\launch'
$t0 = Get-Date

Write-Step "strata launch: Balanced, $ctx, $Kv KV (preset $preset)"
& $strata launch --family qwen4-35b-a3b --model balanced --data-dir $dataDir --context $ctx --kv $Kv --vision off --mtp on `
    --parallel 1 --tune skip --access local --port $Port --no-api-key --no-tui --yes --restart --save-preset $preset
$code = $LASTEXITCODE
$cfg = Get-ChildItem -Path $launchDir -Filter *.json -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -ge $t0.AddSeconds(-5) } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
try {
    if ($code -ne 0) { throw "strata launch exited $code" }
    if (-not $cfg) { throw "no run config written under $launchDir" }
    $out = Join-Path $root "run-$Mode.json"
    Copy-Item -Force $cfg.FullName $out
    Write-Ok "run config $($cfg.Name) -> $out"
} finally {
    & $strata launch --stop --preset $preset
}
