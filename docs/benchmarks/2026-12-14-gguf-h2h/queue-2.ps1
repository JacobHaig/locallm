# Queue for the GGUF head-to-head (2026-12-14, replaces queue-1.ps1). After the llama.cpp run (matrix PID given) exits:
# 1. with no test running: resume Strata's Balanced-v3 download (paused at 22:31: the downloader's 2.4 GB working set
#    pushed llama.cpp into paging) and, alongside it, build Betelgeuse for sm_120 (CPU-heavy);
# 2. then RustingStrata, L0xRE and Betelgeuse, each start gated on 14 GiB of available RAM (up to 2 h, then it runs
#    anyway and records that).
param([int]$After)
$repo = Split-Path (Split-Path (Split-Path $PSScriptRoot))
Set-Location $repo
$out = Join-Path $repo 'docs\benchmarks\2026-12-14-gguf-h2h'
if ($After) { Wait-Process -Id $After -ErrorAction SilentlyContinue }
"$(Get-Date -Format s) llama.cpp run done; download + Betelgeuse build" | Out-File -Append -Encoding utf8 "$out\queue.log"
$dl = Start-Process powershell -PassThru -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass',
    '-Command', ". .\scripts\common.ps1; Install-PinnedModel strata-balanced-v3 *>&1 | Out-File -Encoding utf8 '$out\strata-download.log'"
& powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_betelgeuse.ps1 *>&1 | Out-File -Encoding utf8 "$out\betelgeuse-build.log"
"$(Get-Date -Format s) Betelgeuse build exit $LASTEXITCODE; waiting for the download" | Out-File -Append -Encoding utf8 "$out\queue.log"
$dl.WaitForExit()
"$(Get-Date -Format s) download exit $($dl.ExitCode); GGUF engines" | Out-File -Append -Encoding utf8 "$out\queue.log"
python -u scripts\matrix.py --configs rstrata:h2h,l0xre:h2h,betelgeuse:h2h --workloads prose,code,struct,edit,game,agent `
    --evals math500 --eval-limit 50 --min-free-ram-gib 14 --max-wait-min 120 --merge --out $out *>&1 |
    Out-File -Encoding utf8 (Join-Path $out 'console-rstrata-l0xre-betelgeuse.log')
"$(Get-Date -Format s) GGUF engines done" | Out-File -Append -Encoding utf8 "$out\queue.log"
