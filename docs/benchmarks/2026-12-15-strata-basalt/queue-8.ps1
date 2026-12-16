# Queue after queue-7.ps1 (2026-12-15): the agent task with a ~135K-token codebase again on Basalt v0.7.3 and v0.8.0,
# alternating, two starts each. v0.7.3's run in queue-4 started while other programs took RAM: 6.5 GiB of experts went to
# the SSD and the RAM guard refused requests, so it doesn't count.
param([int]$After)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
. .\scripts\common.ps1
$sb = $PSScriptRoot
$log = Join-Path $sb 'queue.log'
function Say([string]$m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
if ($After) { Wait-Process -Id $After -ErrorAction SilentlyContinue }
Say 'queue-8 start'
foreach ($i in 2, 3) {
    foreach ($v in 'v0.7.3', 'v0.8.0') {
        $rt = if ($v -eq 'v0.8.0') { @('--runtime', 'basalt-v0.8.0') } else { @() }
        Say ("start nvfp4:long@{0}-agent135k-{1}; RAM available {2:N1} GiB" -f $v, $i, (Get-RamAvailableGiB))
        python -u scripts\matrix.py --configs nvfp4:long --tag "@$v-agent135k-$i" @rt --workloads agent --agent-context 135000 --no-prefill `
            --min-free-ram-gib 18 --max-wait-min 45 --merge --out $sb *>&1 | Out-File -Encoding utf8 (Join-Path $sb "console-basalt-$v-agent135k-$i.log")
        Say "exit $LASTEXITCODE"
    }
}
Say 'queue-8 done'
