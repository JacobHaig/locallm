# Queue after queue-4.ps1 (2026-12-15): Strata's Compact build, the one its setup recommends for this PC. Same tests as
# Strata Balanced and Basalt in queue-4: download (15.3 GB, pinned), run configs, 256K context, the 135K-token agent task,
# then 64K. Start: python scripts\awake.py powershell -NoProfile -ExecutionPolicy Bypass -File <this file> -After <PID>
param([int]$After)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
. .\scripts\common.ps1
$sb = $PSScriptRoot
$log = Join-Path $sb 'queue.log'
function Say([string]$m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
function Matrix([string]$console, [double]$gib, [string[]]$a) {
    Say ("start {0}; RAM available {1:N1} GiB" -f ($a -join ' '), (Get-RamAvailableGiB))
    python -u scripts\matrix.py @a --runtime strata --min-free-ram-gib $gib --max-wait-min 60 --merge --out $sb *>&1 | Out-File -Encoding utf8 (Join-Path $sb $console)
    Say "exit $LASTEXITCODE"
}
if ($After) { Wait-Process -Id $After -ErrorAction SilentlyContinue }
Say 'queue-5 start: download Compact'
try { Install-PinnedModel 'strata-compact-v3' *>&1 | Out-File -Encoding utf8 (Join-Path $sb 'strata-compact-download.log'); Say 'download ok' }
catch { Say "download failed: $_"; exit 1 }
foreach ($mode in 'long', 'fast') {
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\strata_setup.ps1 -Build compact -Mode $mode *>&1 | Out-File -Encoding utf8 (Join-Path $sb "strata-setup-compact-$mode.log")
    Say "strata_setup compact $mode -> exit $LASTEXITCODE"
}
$evals = @('--workloads', 'prose,code,struct,edit,game,agent', '--evals', 'math500', '--eval-limit', '50')
Matrix 'console-strata-compact-v0.2.32.log' 16 (@('--configs', 'strata-compact:long', '--tag', '@v0.2.32') + $evals)
Matrix 'console-strata-compact-v0.2.32-agent135k.log' 16 @('--configs', 'strata-compact:long', '--tag', '@v0.2.32-agent135k', '--workloads', 'agent', '--agent-context', '135000', '--no-prefill')
Matrix 'console-strata-compact-v0.2.32-64k.log' 15 (@('--configs', 'strata-compact:fast', '--tag', '@v0.2.32') + $evals)
Say 'queue-5 done'
