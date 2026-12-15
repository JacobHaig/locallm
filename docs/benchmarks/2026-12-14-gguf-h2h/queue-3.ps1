# Queue after queue-2.ps1 (2026-12-14 23:55). Each step waits for free RAM; a failed step is logged and the next runs.
# 1. RustingStrata again, reasoning off, with its expert profile warm (it learns which experts to keep on the GPU while
#    it runs and saves the profile at exit; the first pass measured the short tasks during that warm-up).
# 2. Strata's run configs (scripts\strata_setup.ps1 -Mode fast / long), each with a 25-minute limit.
# 3. Strata Balanced-v3 at 64K: the head-to-head set (workloads, 50 MATH-500, 4K / 32K / 60K reads).
# 4. Strata Balanced-v3 at 256K against Basalt v0.7.3 NVFP4 `long` (256K): workloads, 50 MATH-500, reads to 135K.
# 5. llama.cpp again with 2 GiB of VRAM left by --fit (the 32K read ran out of VRAM at the default 1 GiB margin).
# 6. Basalt `long`: the agent task with a ~135K-token codebase (the user's working context).
param([int]$After)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
. .\scripts\common.ps1
$h2h = Join-Path $repo 'docs\benchmarks\2026-12-14-gguf-h2h'
$sb = Join-Path $repo 'docs\benchmarks\2026-12-15-strata-basalt'
$big = Join-Path $repo 'docs\benchmarks\2026-12-15-agent-135k'
$log = Join-Path $h2h 'queue.log'
Ensure-Dir $sb; Ensure-Dir $big
function Say([string]$m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
function WaitRam([double]$gib, [int]$maxMin = 120) {
    $end = (Get-Date).AddMinutes($maxMin)
    while ((Get-RamAvailableGiB) -lt $gib -and (Get-Date) -lt $end) { Start-Sleep 30 }
    Say ("RAM available {0:N1} GiB (wanted {1})" -f (Get-RamAvailableGiB), $gib)
}
function Matrix([string]$console, [string[]]$a) {
    python -u scripts\matrix.py @a *>&1 | Out-File -Encoding utf8 $console
    Say "matrix $($a -join ' ') -> exit $LASTEXITCODE"
}
if ($After) { Wait-Process -Id $After -ErrorAction SilentlyContinue }
Say 'queue-3 start'

# 0. L0xRE again (the queue-2 run paged and was stopped): serve.ps1 now passes --load-mode none and -kvo.
Matrix (Join-Path $h2h 'console-l0xre-2.log') @('--configs', 'l0xre:h2h', '--workloads', 'prose,code,struct,edit,game,agent',
    '--evals', 'math500', '--eval-limit', '50', '--min-free-ram-gib', '14', '--max-wait-min', '120', '--merge', '--out', $h2h)

Matrix (Join-Path $h2h 'console-rstrata-warm.log') @('--configs', 'rstrata:h2h', '--tag', '@warm', '--reasoning', 'off',
    '--workloads', 'prose,code,struct,edit,game,agent', '--no-prefill', '--min-free-ram-gib', '14', '--max-wait-min', '120',
    '--merge', '--out', $h2h)

foreach ($mode in 'fast', 'long') {
    WaitRam 15
    $p = Start-Process powershell -PassThru -WindowStyle Hidden -WorkingDirectory $repo -RedirectStandardOutput (Join-Path $h2h "strata-setup-$mode.log") `
        -RedirectStandardError (Join-Path $h2h "strata-setup-$mode.err.log") -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'scripts\strata_setup.ps1', '-Mode', $mode
    if (-not $p.WaitForExit(25 * 60 * 1000)) {
        Say "strata_setup $mode still running after 25 min: stopping it"
        & (Join-Path $RuntimeDir 'strata\terminal\0.1.80\bin\strata.cmd') launch --stop --preset "locallm-$mode" *>&1 | Out-Null
        Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    }
    Say "strata_setup $mode -> exit $($p.ExitCode); config: $(Test-Path (Join-Path $RuntimeDir "strata\run-$mode.json"))"
}

if (Test-Path (Join-Path $RuntimeDir 'strata\run-fast.json')) {
    Matrix (Join-Path $h2h 'console-strata-fast.log') @('--configs', 'strata:fast', '--workloads', 'prose,code,struct,edit,game,agent',
        '--evals', 'math500', '--eval-limit', '50', '--min-free-ram-gib', '14', '--max-wait-min', '120', '--merge', '--out', $h2h)
}
$cfgs = if (Test-Path (Join-Path $RuntimeDir 'strata\run-long.json')) { 'strata:long,nvfp4:long' } else { 'nvfp4:long' }
Matrix (Join-Path $sb 'console.log') @('--configs', $cfgs, '--workloads', 'prose,code,struct,edit,game,agent',
    '--evals', 'math500', '--eval-limit', '50', '--min-free-ram-gib', '16', '--max-wait-min', '120', '--merge', '--out', $sb)

Matrix (Join-Path $h2h 'console-llamacpp-fitt2048.log') @('--configs', 'llamacpp:h2h', '--tag', '@fitt2048', '--engine-args=-fitt 2048',
    '--workloads', 'prose,code,struct,edit,game,agent', '--evals', 'math500', '--eval-limit', '50', '--min-free-ram-gib', '14',
    '--max-wait-min', '120', '--merge', '--out', $h2h)

Matrix (Join-Path $big 'console.log') @('--configs', 'nvfp4:long', '--workloads', 'agent', '--agent-context', '135000', '--no-prefill',
    '--min-free-ram-gib', '16', '--max-wait-min', '120', '--merge', '--out', $big)
Say 'queue-3 done'
