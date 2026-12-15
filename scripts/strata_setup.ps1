<#
.SYNOPSIS
  Make Strata's run config for one mode, so serve.ps1 -Stack strata can serve it in the foreground.

.DESCRIPTION
  Strata (Niko1221/Strata, the Terminal version pinned in config/pins.json, in <LOCALLM_HOME>\runtime\strata) builds its run config inside
  `strata launch`, which starts a background server. This script:
  1. hard-links the pinned pack (config/pins.json "strata-balanced-v3" or "strata-compact-v3") into the layout and names
     Strata looks for (<LOCALLM_HOME>\models\strata\models\qwen4-35b-a3b\: -Balanced.strata, -PLE-Q4.gguf, -MTP.strata),
     so nothing is downloaded or copied;
  2. runs `strata launch` once (engine components in the pin's "components" folder there; vision off, MTP on,
     one request at a time, no tuning, this computer only, no API key) and waits until it serves;
  3. copies the run config it wrote (%LOCALAPPDATA%\Strata\launch\<name>.json) to
     <LOCALLM_HOME>\runtime\strata\run-<build>-<mode>-<version>.json and stops the launch.
  The GPU and ~15 GiB of free RAM are needed while it runs; don't run it during a test.

.EXAMPLE
  .\scripts\strata_setup.ps1 -Mode fast     # 64K context, int8 KV
  .\scripts\strata_setup.ps1 -Mode long     # 256K context, int8 KV
  .\scripts\strata_setup.ps1 -Build compact -Mode long   # the smaller pack
#>
param(
    [ValidateSet('fast', 'long')] [string]$Mode = 'fast',
    [ValidateSet('balanced', 'compact')] [string]$Build = 'balanced',
    [string]$Kv = 'int8',
    [int]$Port = 8090,
    [string]$Runtime = 'strata'   # a Strata pin in config\pins.json: strata (newest), strata-v0.2.31
)
. "$PSScriptRoot\common.ps1"

$pinName = "strata-$Build-v3"
$pin = $Pins.models.$pinName
$src = Join-Path $ModelDir $pinName
$file = (Get-Culture).TextInfo.ToTitleCase($Build)
$dataDir = Join-Path $ModelDir 'strata'
$dst = Join-Path $dataDir 'models\qwen4-35b-a3b'
$names = [ordered]@{
    "Qwen4-35B-A3B-$file-v3.strata"              = "Qwen4-35B-A3B-$file.strata"
    'Qwen4-35B-A3B-PLE-Q4.gguf'                  = 'Qwen4-35B-A3B-PLE-Q4.gguf'
    'Qwen4-35B-A3B-MTP-ptq-e45bb9529f2e.strata'  = 'Qwen4-35B-A3B-MTP.strata'
}
Ensure-Dir $dst
foreach ($k in $names.Keys) {
    if (-not $pin.files.$k) { throw "$pinName has no pinned file $k" }
    $from = Join-Path $src $k
    if (-not (Test-Path $from)) { throw "Missing $from. Run: . .\scripts\common.ps1; Install-PinnedModel $pinName" }
    $to = Join-Path $dst $names[$k]
    if (-not (Test-Path $to)) { New-Item -ItemType HardLink -Path $to -Target $from | Out-Null; Write-Ok "linked $($names[$k])" }
}

$rt = $Pins.runtimes.$Runtime
if ($Runtime -notlike 'strata*' -or -not $rt.terminal) { throw "No Strata pin '$Runtime' in config\pins.json" }
$root = Join-Path $RuntimeDir 'strata'
$env:STRATA_COMPONENTS_DIR = Join-Path $root $rt.components
$env:PYTHONUTF8 = '1'
$strata = Join-Path $root "terminal\$($rt.terminal)\bin\strata.cmd"
$ctx = if ($Mode -eq 'long') { '256k' } else { '64k' }
$preset = "locallm-$Build-$Mode-$($rt.version)" -replace '\.', '-'   # Strata turns dots in preset names into dashes
$launchDir = Join-Path $env:LOCALAPPDATA 'Strata\launch'
$t0 = Get-Date

Write-Step "strata launch: $file, $ctx, $Kv KV (preset $preset)"
& $strata launch --family qwen4-35b-a3b --model $Build --data-dir $dataDir --context $ctx --kv $Kv --vision off --mtp on `
    --parallel 1 --tune skip --access local --port $Port --no-api-key --no-tui --yes --restart --save-preset $preset
$code = $LASTEXITCODE
# Strata writes <preset>.json (the run config) and <preset>.choices.json (the answers given to launch) there: take the first.
$cfg = Get-Item (Join-Path $launchDir "$preset.json") -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0.AddSeconds(-5) }
try {
    if ($code -ne 0) { throw "strata launch exited $code" }
    if (-not $cfg) { throw "no new run config $preset.json under $launchDir" }
    if (-not (Get-Content -Raw $cfg.FullName | ConvertFrom-Json).args) { throw "$($cfg.Name) has no engine args: not a run config" }
    $out = Join-Path $root "run-$Build-$Mode-$($rt.version).json"
    Copy-Item -Force $cfg.FullName $out
    Write-Ok "run config $($cfg.Name) -> $out"
} finally {
    & $strata launch --stop --preset $preset
}
