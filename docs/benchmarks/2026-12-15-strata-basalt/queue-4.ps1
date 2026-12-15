# Queue of 2026-12-15 (evening). Start it through scripts\awake.py so the PC stays out of Modern Standby:
#   python scripts\awake.py powershell -NoProfile -ExecutionPolicy Bypass -File docs\benchmarks\2026-12-15-strata-basalt\queue-4.ps1
# Both rivals released today, and Windows Update changed the NVIDIA driver (610.60 -> 617.24) and the BIOS (1.21.0)
# overnight, so Basalt v0.7.3 runs again as the baseline.
# 1. 256K context: Strata v0.2.32, Basalt v0.8.0, Basalt v0.7.3: workloads, 50 MATH-500, reads of 4K / 32K / 131K.
# 2. 256K context: the agent task with a ~135K-token codebase (the user's working size), the same three.
# 3. 64K context: Strata v0.2.32, then v0.2.31 (before / after its move to the main engine).
# 4. 64K context: the GGUF engines again, awake (on 2026-12-14 three of the four ran in Modern Standby), llama.cpp with
#    2 GiB of VRAM left by --fit (its 32K read ran out of VRAM with 1 GiB).
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
. .\scripts\common.ps1
$sb = $PSScriptRoot
$gg = Join-Path $repo 'docs\benchmarks\2026-12-15-gguf-awake'
Ensure-Dir $gg
$log = Join-Path $sb 'queue.log'
$tasks = 'prose,code,struct,edit,game,agent'
function Say([string]$m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
function Matrix([string]$console, [string]$out, [double]$gib, [string[]]$a) {
    Say ("start {0}; RAM available {1:N1} GiB" -f ($a -join ' '), (Get-RamAvailableGiB))
    python -u scripts\matrix.py @a --min-free-ram-gib $gib --max-wait-min 60 --merge --out $out *>&1 | Out-File -Encoding utf8 (Join-Path $out $console)
    Say "exit $LASTEXITCODE"
}
$evals = @('--workloads', $tasks, '--evals', 'math500', '--eval-limit', '50')
$versions = @(
    @{ n = 'strata-v0.2.32'; a = @('--configs', 'strata:long', '--tag', '@v0.2.32', '--runtime', 'strata') },
    @{ n = 'basalt-v0.8.0'; a = @('--configs', 'nvfp4:long', '--tag', '@v0.8.0', '--runtime', 'basalt-v0.8.0') },
    @{ n = 'basalt-v0.7.3'; a = @('--configs', 'nvfp4:long', '--tag', '@v0.7.3') })
Say 'queue-4 start'
foreach ($v in $versions) { Matrix "console-$($v.n).log" $sb 16 ($v.a + $evals) }
foreach ($v in $versions) {
    $t = $v.a.Clone(); $t[3] = $t[3] + '-agent135k'
    Matrix "console-$($v.n)-agent135k.log" $sb 16 ($t + @('--workloads', 'agent', '--agent-context', '135000', '--no-prefill'))
}
Matrix 'console-strata-v0.2.32-64k.log' $sb 15 (@('--configs', 'strata:fast', '--tag', '@v0.2.32', '--runtime', 'strata') + $evals)
Matrix 'console-strata-v0.2.31-64k.log' $sb 15 (@('--configs', 'strata:fast', '--tag', '@v0.2.31', '--runtime', 'strata-v0.2.31') + $evals)
Matrix 'console-betelgeuse.log' $gg 14 (@('--configs', 'betelgeuse:h2h') + $evals)
Matrix 'console-l0xre.log' $gg 14 (@('--configs', 'l0xre:h2h') + $evals)
Matrix 'console-rstrata.log' $gg 14 (@('--configs', 'rstrata:h2h') + $evals)
Matrix 'console-llamacpp.log' $gg 14 (@('--configs', 'llamacpp:h2h', '--engine-args=-fitt 2048') + $evals)
Say 'queue-4 done'
