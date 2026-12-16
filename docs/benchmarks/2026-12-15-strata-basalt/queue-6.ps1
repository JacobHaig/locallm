# Queue after queue-5.ps1 (2026-12-15): is Basalt v0.8.0 ready to be the default?
# 1. The 3D game 40 times, reasoning off: v0.8.0's first run looped to the 16,384-token limit in 1 of 3 (v0.7.3: 1 of 234).
# 2. Two more starts of each version, alternating, `long`: workloads, 32K / 131K reads (the first pair ran in queue-4).
# 3. v0.8.0's accuracy on the full sets v0.7.3 was scored on (HumanEval, MATH-500, AIME 2025), reasoning off and on.
# 4. `mtp` mode on both. Start: python scripts\awake.py powershell ... -File <this file> -After <PID of queue-5>
param([int]$After)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
. .\scripts\common.ps1
$out = Join-Path $repo 'docs\benchmarks\2026-12-15-basalt-080'
Ensure-Dir $out
$log = Join-Path $PSScriptRoot 'queue.log'
function Say([string]$m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
function Matrix([string]$version, [string]$config, [string]$tag, [string[]]$a) {
    $rt = if ($version -eq 'v0.8.0') { @('--runtime', 'basalt-v0.8.0') } else { @() }
    Say ("start {0}@{1}{2} {3}; RAM available {4:N1} GiB" -f $config, $version, $tag, ($a -join ' '), (Get-RamAvailableGiB))
    python -u scripts\matrix.py --configs $config --tag "@$version$tag" @rt @a --min-free-ram-gib 16 --max-wait-min 60 --merge --out $out *>&1 |
        Out-File -Encoding utf8 (Join-Path $out "console-$($config.Replace(':', '-'))-$version$tag.log")
    Say "exit $LASTEXITCODE"
}
if ($After) { Wait-Process -Id $After -ErrorAction SilentlyContinue }
Say 'queue-6 start'
$tasks = @('--workloads', 'prose,code,struct,edit,game,agent')
Matrix 'v0.8.0' 'nvfp4:long' '-loops' @('--workloads', 'game', '--runs', '40', '--reasoning', 'off', '--no-prefill')
foreach ($i in 2, 3) {
    foreach ($v in 'v0.7.3', 'v0.8.0') { Matrix $v 'nvfp4:long' "-$i" ($tasks + @('--prefill', '32768,131072')) }
}
Matrix 'v0.8.0' 'nvfp4:long' '-evals' @('--workloads=', '--evals', 'humaneval,math500,aime25', '--no-prefill')
foreach ($v in 'v0.8.0', 'v0.7.3') { Matrix $v 'nvfp4:mtp' '' ($tasks + @('--evals', 'math500', '--eval-limit', '50')) }
Say 'queue-6 done'
