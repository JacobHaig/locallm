<#
.SYNOPSIS
  Start an OpenAI-compatible server for Qwen4-35B-A3B at http://127.0.0.1:8090/v1

.PARAMETER Mode
  long    256K context, NVFP4 KV (Basalt default). Measured as fast as `fast` with the NVFP4 pack; KV costs +0.006 KLD.
          llama.cpp: q8_0 KV at 128K.
  fast    64K context, int8 KV. Default for llama.cpp and qwen4fast.
  mtp     Basalt only: MTP drafter instead of DFlash2. ~0.5 GiB less VRAM; try when VRAM is tight.
  max     The model's full 1M context: NVFP4 KV (Basalt) / int4 KV (qwen4fast). Experts move to RAM to make room,
          so decode is slower; close other apps first (Basalt stops a request when free RAM drops under 2 GB).
  (qwen4fast: fast = 64K int8 KV, long = 256K int4 KV; DFlash2 + suffix-automaton "hybrid" drafting in both.)
  (GGUF head-to-head stacks, Unsloth UD-IQ4_XS, 2026-12-14: rstrata = RustingStrata, q8 KV, built-in MTP 1;
   l0xre = L0xRE-Runtime's launcher, its qwen4-512k profile (q4_0 KV in host RAM, its DFlash2 drafter);
   betelgeuse = Betelgeuse built for sm_120 (scripts\build_betelgeuse.ps1), q4_0 GPU KV, its DFlash2 drafter;
   fast = 64K, long = 160K / 144K.)
  (strata = Strata v0.2.32 on its own Balanced-v3 pack, int8 KV, MTP sidecar: serves the run config
   scripts\strata_setup.ps1 made for the mode; fast = 64K, long = 256K.)

.EXAMPLE
  .\scripts\serve.ps1                       # Basalt + NVFP4 pack, 256K context
  .\scripts\serve.ps1 -Mode fast
  .\scripts\serve.ps1 -Stack llamacpp
  .\scripts\serve.ps1 -Model basalt-stq-3.0  # smaller STQ pack (28.5 GB)
  .\scripts\serve.ps1 -Stack qwen4fast
  .\scripts\serve.ps1 -Stack rstrata        # RustingStrata on the Unsloth GGUF
  .\scripts\serve.ps1 -Stack l0xre          # L0xRE-Runtime on the Unsloth GGUF
  .\scripts\serve.ps1 -Stack strata -Mode long   # Strata on Balanced-v3 (after scripts\strata_setup.ps1 -Mode long)
  .\scripts\serve.ps1 -DryRun
  .\scripts\serve.ps1 -EngineArgs '--expert-cache 3500'   # extra engine flags, appended verbatim
#>
param(
    [ValidateSet('basalt', 'llamacpp', 'qwen4fast', 'rstrata', 'l0xre', 'betelgeuse', 'strata')] [string]$Stack = 'basalt',
    [string]$Model,
    [ValidateSet('fast', 'long', 'mtp', 'max')] [string]$Mode,
    [int]$Port = 8090,
    [string]$Listen = '127.0.0.1',
    [switch]$DryRun,
    [string]$EngineArgs = '',
    [string]$Runtime = 'basalt'   # Basalt: a runtime folder (basalt-v0.8.0, basalt-8a71034); Strata: a pin (strata-v0.2.31)
)
. "$PSScriptRoot\common.ps1"

if (-not $Model) { $Model = @{ basalt = 'basalt-nvfp4'; llamacpp = 'gguf-iq4xs'; qwen4fast = 'qwen4fast-iq3xxs'; rstrata = 'gguf-iq4xs'; l0xre = 'gguf-iq4xs'; betelgeuse = 'gguf-iq4xs'; strata = 'strata-balanced-v3' }[$Stack] }
if (-not $Mode) { $Mode = if ($Stack -eq 'basalt') { 'long' } else { 'fast' } }
$m = $Pins.models.$Model
if (-not $m) { throw "unknown model '$Model'" }
$modelFile = Join-Path (Join-Path $ModelDir $Model) (@($m.files.PSObject.Properties.Name)[0])
if (-not (Test-Path $modelFile) -and -not $DryRun) { throw "Model not installed: $modelFile`nRun: .\scripts\install.ps1 -Stack $Stack -Model $Model" }

Add-Cuda13ToPath

$free = Get-GpuFreeMiB
if ($free -ge 0 -and $free -lt 14000) {
    Write-Warn2 ("Only {0} MiB VRAM free. Published 16 GB numbers assume ~15.5 GiB. Fewer experts will stay on the GPU." -f $free)
    Write-Warn2 "Close GPU-heavy apps (browsers, games, Electron apps), or drive the display from the iGPU. See docs/TUNING.md."
    if ($Stack -eq 'basalt' -and $free -lt 12000) { Write-Warn2 "Also consider -Mode mtp (the MTP drafter is ~0.5 GiB smaller than DFlash2)." }
}

# Basalt places the NVFP4 pack's RAM-tier experts once, at start, from free RAM. Measured 2026-12-13: every expert in
# RAM from ~16 GiB available (~15 with --vision off); at 13.3 GiB, 5.6 GiB went to the SSD and code ran at 0.4x.
$basaltDefaults = @()
if ($Stack -eq 'basalt' -and $Model -eq 'basalt-nvfp4') {
    $avail = Get-RamAvailableGiB
    $visionOff = $EngineArgs -match '--vision\s+off'
    $line = if ($visionOff) { 15 } else { 16 }
    if ($avail -lt $line) {
        Write-Warn2 ("{0} GiB RAM available. Basalt keeps every expert in RAM from ~{1} GiB; below that it reads some from" -f $avail, $line)
        Write-Warn2 "the SSD while generating (measured: 0.4-0.5x code speed at 13.3 GiB). Close RAM-heavy apps before starting."
        if (-not $visionOff) { Write-Warn2 "Without image input, -EngineArgs '--vision off' lowers the line by ~1 GiB." }
        Write-Warn2 "See docs/TUNING.md section 1b; .\scripts\doctor.ps1 lists the apps holding RAM."
    }
    # A long prompt's KV cache takes the GPU expert cache's last slots; Basalt's RAM copy holds those slots' experts only
    # as far as free RAM at start allowed, and the CPU reads the rest from the SSD while writing (BENCHMARKS 2026-12-14,
    # long context): 556K-token prompts wrote 456-542 tok/s from 19.3 GiB available, 249-373 at 17.75 GiB.
    if ($Mode -eq 'max' -and $avail -lt 19.3) {
        Write-Warn2 ("{0} GiB RAM available: prompts past ~500K tokens will write at about half speed (measured from 19.3 GiB: full speed)." -f $avail)
    }
    # Prompt chunk and pinned RAM copy (docs/TUNING.md section 1d, measured 2026-12-13/14 on -Mode long).
    # A prompt chunk borrows GPU expert-cache slots; those without a copy in Basalt's RAM copy are re-read from the
    # SSD after every chunk. 16K chunks borrow 2,004 slots, and the RAM copy holds that many slot copies from ~19.0
    # GiB available (2,058-2,112 at 18.9-19.0 GiB, 1,148-1,189 at 18.0): below it 8K chunks (1,143 slots) read faster
    # (agent prompt +19% at 18.0 GiB, +13% and 128K prompts 1.4x at 16.5 GiB, writing level); from it 16K reads 3-5%
    # faster (3 starts each at 19.0 and at 19.5 GiB). Either reads 32K-128K prompts ~2x faster than Basalt's own (auto)
    # chunk.
    # Basalt sizes its RAM copy of the experts at ~(available - 7.95 GiB) with them and pins it only up to ~12.0 GiB
    # (vision on; ~12.6-13.1 off, with the copy ~0.7 GiB larger); a pageable copy writes 4.5-8.5% slower. Above
    # ~19.6 GiB available, raise --ram-reserve-mib by as much to keep the copy pinned; below it keep the
    # default 2048, since the reserve also raises Basalt's RAM floor (the expert-placement cliff, section 1b).
    if ($EngineArgs -notmatch '--prefill(\s|$)') {
        $chunk = if ($avail -lt 19.0) { 8192 } else { 16384 }
        $basaltDefaults += @('--prefill', "$chunk")
        Write-Host ("  {0} GiB RAM available: --prefill {1} (prompt chunk, docs/TUNING.md section 1d)." -f $avail, $chunk)
    }
    if ($EngineArgs -notmatch '--ram-reserve-mib' -and $avail -gt 19.6) {
        $reserve = 2048 + 256 * [math]::Ceiling(($avail - 19.6) * 4)   # 1 GiB per GiB, in 256 MiB steps
        $basaltDefaults += @('--ram-reserve-mib', "$reserve")
        Write-Host ("  {0} GiB RAM available: --ram-reserve-mib {1} keeps Basalt's RAM copy under the pin limit." -f $avail, $reserve)
    }
}

if ($Stack -eq 'basalt') {
    $dir = Join-Path $RuntimeDir $Runtime
    $exe = Join-Path $dir 'bin\basalt.exe'
    if (-not (Test-Path $exe) -and -not $DryRun) { throw "No basalt.exe in $dir (install.ps1 -Stack basalt, or build_basalt.ps1)" }
    $built = Join-Path $dir 'locallm-build.json'
    if (Test-Path $built) { Write-Host ("  runtime {0}: built from source, {1}" -f $Runtime, ((Get-Content -Raw $built | ConvertFrom-Json).commit)) }
    # --ple-io direct streams the 10.7 GiB n-gram table from disk: ~12-14 GiB process RAM, safe on 32 GB Windows.
    $cmdArgs = @('serve', '--model', $modelFile, '--gpu', '0', '--host', $Listen, '--port', "$Port", '--ple-io', 'direct', '--vision', 'dynamic')
    switch ($Mode) {
        'fast' { $cmdArgs += @('--kv', 'int8', '--max-context', '65536') }
        'long' { $cmdArgs += @('--kv', 'nvfp4', '--max-context', '262144') }
        'mtp'  { $cmdArgs += @('--kv', 'int8', '--max-context', '65536', '--drafter', 'mtp') }
        'max'  { $cmdArgs += @('--kv', 'nvfp4', '--max-context', '1048576') }
    }
    if ($basaltDefaults) { $cmdArgs += $basaltDefaults }   # before -EngineArgs, which Basalt reads last (last wins)
}
elseif ($Stack -eq 'rstrata') {
    # RustingStrata v1.8.5 (pure Rust, one exe). Pass shard 1 only: shard 2 (n-gram table) opens as part of the split.
    # The context default is 4096, so always set --ctx. MTP is off unless --mtp N (or a calibration file) says
    # otherwise; --mtp 1 is its own best on Qwen4 (docs/BENCHMARKS.md upstream). --pin / --arena do nothing on Windows
    # with 32 GB RAM. NVRTC 13.0.2 from the Basalt build toolchain, so it never picks up the system CUDA 12.9 one.
    if ($Mode -in 'mtp', 'max') { throw "Mode $Mode is not set up for rstrata." }
    $dir = Join-Path $RuntimeDir 'rustingstrata'
    $exe = Join-Path $dir 'rustingstrata.exe'
    foreach ($d in 'cache', 'data') { Ensure-Dir (Join-Path $dir $d) }
    $env:XDG_CACHE_HOME = Join-Path $dir 'cache'   # cubins, calibration, expert routing profile (read at the next start)
    $env:XDG_DATA_HOME = Join-Path $dir 'data'     # usage.json
    $env:STRATA_NO_UPDATE_CHECK = '1'
    $env:STRATA_NVRTC = Join-Path $LocalLmHome 'toolchain\cuda-13.0.2\bin\x64\nvrtc64_130_0.dll'
    $ctx = if ($Mode -eq 'long') { '163840' } else { '65536' }
    $cmdArgs = @('serve', '--model', $modelFile, '--gpu', '--backend', 'cuda', '--addr', "${Listen}:$Port", '--alias', 'qwen4',
        '--no-webui', '--parallel', '1', '--ctx', $ctx, '--kv', 'q8', '--mtp', '1')
}
elseif ($Stack -eq 'strata') {
    # Strata on its own packs (strata-balanced-v3, strata-compact-v3); the version is the pin -Runtime names (default "strata", the newest). `strata
    # launch` builds the run config and serves in the background; scripts\strata_setup.ps1 saved that config per mode and
    # version, and `strata serve --profile` serves it here in the foreground (its Python front end, the engine as a child).
    if ($Mode -in 'mtp', 'max') { throw "Mode $Mode is not set up for strata." }
    if ($Runtime -eq 'basalt') { $Runtime = 'strata' }
    $rt = $Pins.runtimes.$Runtime
    if (-not $rt.terminal) { throw "No Strata pin '$Runtime' in config\pins.json" }
    $root = Join-Path $RuntimeDir 'strata'
    $dir = Join-Path $root "terminal\$($rt.terminal)"
    $exe = Join-Path $dir 'python\python.exe'
    $env:STRATA_COMPONENTS_DIR = Join-Path $root $rt.components
    $env:PYTHONUTF8 = '1'
    $build = $Model -replace '^strata-' -replace '-v\d+$'
    $cfg = Join-Path $root "run-$build-$Mode-$($rt.version).json"
    if (-not (Test-Path $cfg) -and -not $DryRun) { throw "No $cfg. Run: .\scripts\strata_setup.ps1 -Build $build -Mode $Mode -Runtime $Runtime" }
    $cmdArgs = @((Join-Path $dir 'strata.py'), 'serve', '--profile', $cfg, '--host', $Listen, '--port', "$Port")
}
elseif ($Stack -eq 'l0xre') {
    # L0xRE-Runtime v0.1.8.1 (a llama.cpp fork, binaries only) through its own launcher and qwen4-512k profile, with our
    # Unsloth shard 1 (shard 2 beside it) and its pinned DFlash2 drafter. The profile places nothing by itself
    # (--fit off): --n-cpu-moe 20 keeps layers 0-19's experts in RAM. Its 2,048-token thinking cap is lifted.
    # A settings file carries the flags, since PowerShell 5.1 mangles a bare `--` on a native command line.
    # On this desktop (2026-12-14 23:59): the profile's mmap load and host-RAM KV left 1.2 GB of RAM available and wrote
    # prose at 19.9 write tok/s with the GPU 15% busy (BIBLE B-251), so `--load-mode none` (as for llama.cpp, BIBLE B-245) and
    # `-kvo` (KV back on the GPU: q4_0 at 64K fits in the VRAM the profile leaves free) come after the profile's flags.
    if ($Mode -in 'mtp', 'max') { throw "Mode $Mode is not set up for l0xre." }
    $dir = Join-Path $RuntimeDir 'l0xre\L0xRE-v0.1.8.1-windows-sm120'
    $exe = 'python'
    $ctx = if ($Mode -eq 'long') { '147456' } else { '65536' }
    $extra = @('-c', $ctx, '--n-cpu-moe', '20', '--load-mode', 'none', '-kvo', '--reasoning-budget', '-1', '--alias', 'qwen4')
    if ($EngineArgs.Trim()) { $extra += @($EngineArgs.Trim() -split '\s+'); $EngineArgs = '' }
    $settings = [ordered]@{ profile = 'qwen4-512k'; host = $Listen; port = $Port
        models_dir = (Join-Path $ModelDir 'gguf-dflash2-l0xre'); model = $modelFile
        draft = (Join-Path $ModelDir 'gguf-dflash2-l0xre\qwen4-dflash2-q6_k.gguf')
        vision = $false; download = $false; low_vram = 'off'; extra_args = $extra }
    $settingsFile = Join-Path $RuntimeDir 'l0xre\settings-locallm.json'
    if (-not $DryRun) { $settings | ConvertTo-Json | Set-Content -Encoding ASCII $settingsFile }
    $cmdArgs = @('-I', (Join-Path $dir 'launch.py'), '--settings', $settingsFile, '--no-download')
}
elseif ($Stack -eq 'betelgeuse') {
    # Betelgeuse v0.10.0 built here for sm_120 (scripts\build_betelgeuse.ps1; the release zips are sm_86-only). Its
    # documented "legacy" path: Q4_0 KV on the GPU (BasinKV, its host-RAM KV, checks for sm_86 only), CPU-held experts
    # read into RAM (--load-mode none), the n-gram table read on demand (--lazy-mode on), its GPU cache for hot CPU
    # experts, and its DFlash2 drafter "Sagittarius-A" with batched verification. Maintainers' layout was for 12 GB
    # cards (--n-cpu-moe 25); here 20 layers' experts stay in RAM, as for l0xre.
    if ($Mode -in 'mtp', 'max') { throw "Mode $Mode is not set up for betelgeuse." }
    $dir = @(Get-ChildItem -Directory $RuntimeDir -Filter 'betelgeuse-*' | Sort-Object LastWriteTime -Descending)[0].FullName
    if (-not $dir -and -not $DryRun) { throw "No runtime\betelgeuse-<sha>: run scripts\build_betelgeuse.ps1" }
    $exe = Join-Path "$dir" 'bin\bel-server.exe'
    $ple = Join-Path (Split-Path $modelFile) 'Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf'
    $draft = Join-Path $ModelDir 'gguf-dflash2-sagittarius\Qwen4-35B-A3B-DFlash2-MXFP4.gguf'
    $ctx = if ($Mode -eq 'long') { '147456' } else { '65536' }
    $cmdArgs = @('-m', $modelFile, '--ple', $ple, '--host', $Listen, '--port', "$Port", '-a', 'qwen4',
        '-c', $ctx, '-b', '512', '-ub', '512', '-np', '1', '-ngl', '99', '-fa', 'on', '-ctk', 'q4_0', '-ctv', 'q4_0',
        '-t', '8', '-tb', '8', '--load-mode', 'none', '--lazy-mode', 'on', '--cache-ram', '0', '--fit', 'off',
        '--n-cpu-moe', '20', '-ot', 'per_layer_token_embd\.weight=CPU',
        '--moe-cache-mib', '1024', '--moe-cache-cpu-share', '0', '--prefill-ubatch', '2048',
        '--spec-type', 'draft-dflash2', '-md', $draft, '-ngld', '99', '-ctkd', 'bf16', '-ctvd', 'bf16',
        '--spec-draft-n-ubatch', '64', '--spec-draft-n-max', '7', '--spec-draft-n-min', '1', '--spec-draft-p-min', '0',
        '--spec-draft-adaptive', '--spec-verify', 'batched')
}
elseif ($Stack -eq 'qwen4fast') {
    if ($Mode -eq 'mtp') { throw "Mode mtp is Basalt-only." }
    $dir = Join-Path $RuntimeDir 'qwen4fast'
    $exe = Join-Path $dir '.venv\Scripts\python.exe'
    $ctx = switch ($Mode) {
        'long' { @('--max-seq', '262144', '--kv', 'int4') }
        'max'  { @('--max-seq', '1048576', '--kv', 'int4') }
        default { @('--max-seq', '65536', '--kv', 'int8') }
    }
    # Build the engine command here so engine flags reach it (serve.py has no pass-through). --vram-reserve-mb 1280:
    # the default 768 leaves 0 MiB free on a display-attached card, and WDDM then pages VRAM (measured +2-8% tok/s).
    $w = Join-Path (Join-Path $ModelDir $Model) 'iq3_xxs'
    $engine = '"{0}" --model "{1}" --ple-gguf "{2}" --dflash "{3}" {4} --vram-reserve-mb 1280 {5} --serve-stdin' -f `
        (Join-Path $dir 'qwen4_fast_iq.exe'), (Join-Path $w 'qwen4_iq.q4iq'), (Join-Path $w 'Qwen4-35B-A3B-ngram-IQ4_NL.gguf'),
        (Join-Path $w 'dflash2_q4.q4iq'), ($ctx -join ' '), $EngineArgs.Trim()
    $EngineArgs = ''
    # Windows PowerShell 5.1 passes embedded quotes to native programs unescaped; escape them for the C runtime.
    if ($PSVersionTable.PSVersion -lt [version]'7.3') { $engine = $engine -replace '"', '\"' }
    $env:PYTHONUTF8 = '1'
    $cmdArgs = @('tools\serve.py', '--models-dir', (Join-Path $ModelDir $Model), '--track', 'iq3_xxs', '--mode', 'hybrid',
        '--host', $Listen, '--port', "$Port", '--model-id', 'qwen4', '--engine-cmd', $engine)
}
else {
    if ($Mode -in 'mtp', 'max') { throw "Mode $Mode is not set up for llama.cpp (it always uses the built-in MTP head; see docs/STACKS.md for a 1M config)." }
    $dir = Join-Path $RuntimeDir 'llamacpp'
    $exe = Join-Path $dir 'llama-server.exe'
    if ($Mode -eq 'long') { $ctx = '131072' } else { $ctx = '32768' }
    # --fit (default on) sizes GPU layers / CPU experts to free VRAM. Don't add -ot: any tensor override makes
    # --fit abort, and the weights then overflow into WDDM shared memory (measured: 7 tok/s instead of 50-110).
    # MTP is grafted into every Unsloth quant; draft-mtp uses it. Sampling = Qwen's thinking-mode defaults.
    $cmdArgs = @('-m', $modelFile, '--host', $Listen, '--port', "$Port", '-c', $ctx, '-fa', 'on',
        '-ctk', 'q8_0', '-ctv', 'q8_0',
        '--spec-type', 'draft-mtp', '--spec-draft-n-max', '3',
        '--temp', '1.0', '--top-p', '0.95', '--top-k', '20', '--min-p', '0.0', '--alias', 'qwen4')
}
if ($EngineArgs.Trim()) { $cmdArgs += @($EngineArgs.Trim() -split '\s+') }

Write-Step "$Stack / $Model / mode $Mode"
Write-Host "  $exe $($cmdArgs -join ' ')"
if ($DryRun) { return }

Write-Host "  API: http://${Listen}:$Port/v1   (Ctrl+C to stop)" -ForegroundColor Green
Push-Location $dir
try { & $exe @cmdArgs } finally { Pop-Location }
