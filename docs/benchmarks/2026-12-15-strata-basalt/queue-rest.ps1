# What was left when the queues were stopped on 2026-12-15 20:30, in order of value. Nothing here has run yet.
# Start: python scripts\awake.py powershell -NoProfile -ExecutionPolicy Bypass -File docs\benchmarks\2026-12-15-strata-basalt\queue-rest.ps1
# 1. queue-6: is Basalt v0.8.0 ready to be the default (40 games, more starts against v0.7.3, accuracy sets, mtp)?
# 2. queue-7: does v0.8.0 still need serve.ps1's larger RAM reserve (it made v0.7.3 refuse requests)?
# 3. queue-8: the 137,600-token coding task on v0.7.3 and v0.8.0, two more starts each.
# 4. queue-5: Strata's Compact pack (downloads 15.3 GB).
# 5. The four GGUF engines again on driver 617.24, llama.cpp with 2 GiB of VRAM left by --fit.
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
foreach ($q in 6, 7, 8, 5) { powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "queue-$q.ps1") }
$gg = 'docs\benchmarks\2026-12-15-gguf-rerun'
New-Item -ItemType Directory -Force -Path $gg | Out-Null
$common = @('--workloads', 'prose,code,struct,edit,game,agent', '--evals', 'math500', '--eval-limit', '50',
    '--min-free-ram-gib', '14', '--max-wait-min', '60', '--merge', '--out', $gg)
foreach ($c in 'betelgeuse', 'l0xre', 'rstrata', 'llamacpp') {
    $extra = if ($c -eq 'llamacpp') { @('--engine-args=-fitt 2048') } else { @() }
    python -u scripts\matrix.py --configs "${c}:h2h" @extra @common *>&1 | Out-File -Encoding utf8 (Join-Path $gg "console-$c.log")
}
