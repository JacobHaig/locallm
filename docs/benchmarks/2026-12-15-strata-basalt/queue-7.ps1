# Queue after queue-6.ps1 (2026-12-15): does Basalt v0.8.0 still need serve.ps1's larger --ram-reserve-mib above 19.6 GiB
# available? The rule keeps the RAM copy of the experts pinned (v0.7.3: writing +4.5-8.5%), but it is also the RAM guard:
# on 2026-12-15 19:00 v0.7.3 ran with 5120 MiB, other programs took ~4 GB, and requests were refused with 2-3 GB free.
# v0.8.0 sizes its page-locked copy itself (45% roof). Alternating starts, gate 20.5 GiB so the rule applies.
param([int]$After)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
. .\scripts\common.ps1
$out = Join-Path $repo 'docs\benchmarks\2026-12-15-basalt-080'
Ensure-Dir $out
$log = Join-Path $PSScriptRoot 'queue.log'
function Say([string]$m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
if ($After) { Wait-Process -Id $After -ErrorAction SilentlyContinue }
Say 'queue-7 start'
foreach ($i in 1, 2) {
    foreach ($t in 'rule', 'res2048') {
        $extra = if ($t -eq 'res2048') { @('--engine-args=--ram-reserve-mib 2048') } else { @() }
        Say ("start nvfp4:long@v0.8.0-{0}-{1}; RAM available {2:N1} GiB" -f $t, $i, (Get-RamAvailableGiB))
        python -u scripts\matrix.py --configs nvfp4:long --tag "@v0.8.0-$t-$i" --runtime basalt-v0.8.0 @extra --reasoning off `
            --workloads 'prose,code,struct,edit,game,agent' --prefill '32768,131072' --min-free-ram-gib 20.5 --max-wait-min 45 --merge --out $out *>&1 |
            Out-File -Encoding utf8 (Join-Path $out "console-v0.8.0-$t-$i.log")
        Say "exit $LASTEXITCODE"
    }
}
Say 'queue-7 done'
