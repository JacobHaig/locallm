<#
.SYNOPSIS
  Build Betelgeuse (a llama.cpp fork) from source for this GPU (sm_120).

.DESCRIPTION
  Betelgeuse's Windows release zips are built for sm_86 only, and its CUDA 13 zip needs driver 620+ (this PC: 610.60),
  so the head-to-head builds the pinned tag ("betelgeuse-src" in config/pins.json) here:
  1. Fetches the pinned CUDA 13.0.2 toolkit into <LOCALLM_HOME>\toolchain (Install-Cuda13Toolkit in common.ps1, shared
     with build_basalt.ps1), including the NVML headers ggml-cuda.cu includes.
  2. Checks the tag out into <LOCALLM_HOME>\src\betelgeuse (the commit hash is the integrity check) and changes the one
     line that pins the llama target's own CUDA files to sm_86 (src/CMakeLists.txt; upstream issue #2) to 120a-real.
  3. Configures as the release workflow does (.github/workflows/betelgeuse-release.yml), with
     CMAKE_CUDA_ARCHITECTURES=120a-real, no tests and no compiler caches, and builds bel-server and bel-cli with
     Visual Studio 2022 Build Tools.
  4. Copies build\bin plus the toolkit's CUDA 13.0.2 runtime and cuBLAS DLLs to <LOCALLM_HOME>\runtime\betelgeuse-<sha>.

  Serve it with: .\scripts\serve.ps1 -Stack betelgeuse   (uses the newest runtime\betelgeuse-<sha> folder)

.EXAMPLE
  .\scripts\build_betelgeuse.ps1
#>
param(
    [string]$Commit,
    [int]$Jobs = 12,
    [switch]$Reconfigure
)
. "$PSScriptRoot\common.ps1"

$src = $Pins.runtimes.'betelgeuse-src'
if (-not $Commit) { $Commit = $src.commit }
$tk = $Pins.runtimes.'cuda13-toolkit'
$cuda = Install-Cuda13Toolkit   # common.ps1: the pinned CUDA 13.0.2 zips, with the NVML and profiler-API headers
$nvcc = Join-Path $cuda 'bin\nvcc.exe'
$srcDir = Join-Path $LocalLmHome 'src\betelgeuse'
$buildDir = Join-Path $LocalLmHome 'build\betelgeuse'

# --- 1. Source at the pinned commit -----------------------------------------------------------------------------------
if (-not (Test-Path (Join-Path $srcDir '.git'))) {
    Write-Step "Cloning $($src.repo)"
    Ensure-Dir (Split-Path $srcDir)
    git clone --filter=blob:none --no-checkout $src.repo $srcDir
    if ($LASTEXITCODE -ne 0) { throw 'git clone failed' }
}
git -C $srcDir fetch --quiet --tags origin
if ($LASTEXITCODE -ne 0) { throw 'git fetch failed' }
git -C $srcDir checkout --quiet --force --detach $Commit
if ($LASTEXITCODE -ne 0) { throw "git checkout $Commit failed" }
git -C $srcDir clean -fdxq
$head = (git -C $srcDir rev-parse HEAD).Trim()
$cm = Join-Path $srcDir 'src\CMakeLists.txt'
$text = Get-Content -Raw $cm
$pinned = 'set_target_properties(llama PROPERTIES CUDA_ARCHITECTURES 86)'
if (-not $text.Contains($pinned)) { throw "src/CMakeLists.txt no longer pins the llama target to sm_86; check the patch" }
[System.IO.File]::WriteAllText($cm, $text.Replace($pinned, 'set_target_properties(llama PROPERTIES CUDA_ARCHITECTURES 120a-real)'))
$name = 'betelgeuse-' + $head.Substring(0, 7)
Write-Ok "source at $head ($($src.tag)), llama target patched to sm_120a"

# --- 2. MSVC 2022 environment ------------------------------------------------------------------------------------------
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -version '[17.0,18.0)' -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (-not $vs) { throw 'Visual Studio 2022 Build Tools with the C++ x64 tools not found' }
$envCmd = Join-Path $env:TEMP 'locallm-vcvars.cmd'
Set-Content -Path $envCmd -Value ('@call "' + (Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat') + '" >nul' + "`r`n@set") -Encoding ASCII
& cmd.exe /c $envCmd | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path ("env:" + $matches[1]) -Value $matches[2] } }
Remove-Item $envCmd
$env:CUDA_PATH = $cuda
$env:PATH = (Join-Path $cuda 'bin') + ';' + $env:PATH

# --- 3. Configure and build --------------------------------------------------------------------------------------------
if ($Reconfigure -and (Test-Path $buildDir)) { Remove-Item -Recurse -Force $buildDir }
$cudaFwd = $cuda -replace '\\', '/'
$cfg = @('-S', $srcDir, '-B', $buildDir, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
    "-DBETELGEUSE_VERSION=$($src.tag)", '-DLLAMA_BUILD_IS_DEV=OFF',
    '-DGGML_CUDA=ON', '-DGGML_CUDA_FA=ON', '-DGGML_CUDA_GRAPHS=ON', '-DCMAKE_CUDA_ARCHITECTURES=120a-real',
    '-DLLAMA_BUILD_INKLING2_ENGINE=OFF', '-DLLAMA_BUILD_SERVER=ON', '-DLLAMA_BUILD_TESTS=OFF',
    '-DLLAMA_BUILD_EXAMPLES=OFF', '-DLLAMA_BUILD_UI=OFF', '-DLLAMA_USE_PREBUILT_UI=OFF',
    '-DCMAKE_C_COMPILER=cl', '-DCMAKE_CXX_COMPILER=cl',
    ('-DCMAKE_CUDA_COMPILER=' + $cudaFwd + '/bin/nvcc.exe'), ('-DCUDAToolkit_ROOT=' + $cudaFwd))
Write-Step "Configuring ($name)"
& cmake @cfg
if ($LASTEXITCODE -ne 0) { throw 'cmake configure failed' }
Write-Step "Building bel-server and bel-cli with $Jobs jobs"
$t0 = Get-Date
& cmake --build $buildDir -j $Jobs --target bel-server bel-cli
if ($LASTEXITCODE -ne 0) { throw 'build failed' }
Write-Ok ("built in {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes)

# --- 4. Runtime folder -------------------------------------------------------------------------------------------------
$dest = Join-Path $RuntimeDir $name
if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
Ensure-Dir (Join-Path $dest 'bin')
Get-ChildItem (Join-Path $buildDir 'bin') -File | Where-Object { $_.Extension -in '.exe', '.dll' } |
    ForEach-Object { Copy-Item $_.FullName (Join-Path $dest 'bin') }
foreach ($dll in 'cudart64_13.dll', 'cublas64_13.dll', 'cublasLt64_13.dll') {
    $from = @(Get-ChildItem -Recurse -File (Join-Path $cuda 'bin') -Filter $dll)[0]
    if (-not $from) { throw "$dll not in $cuda" }
    Copy-Item $from.FullName (Join-Path $dest 'bin')
}
$info = [ordered]@{ repo = $src.repo; tag = $src.tag; commit = $head; patch = 'src/CMakeLists.txt: llama CUDA_ARCHITECTURES 86 -> 120a-real'
    cuda_architectures = '120a-real'; toolkit = $tk.version; built = (Get-Date).ToString('s') }
$info | ConvertTo-Json | Set-Content -Path (Join-Path $dest 'locallm-build.json') -Encoding ASCII
Write-Ok "runtime -> $dest"
& (Join-Path $dest 'bin\bel-server.exe') --list-devices
