<#
.SYNOPSIS
  Build Basalt from source at a pinned commit, to test main between releases.

.DESCRIPTION
  1. Fetches the CUDA 13.0.2 components Basalt's Windows CI builds with (config/pins.json "cuda13-toolkit":
     NVIDIA's redistributable zips, SHA-256 checked) into <LOCALLM_HOME>\toolchain\cuda-13.0.2. Nothing is installed
     system-wide; CUDA_PATH and PATH change only inside this process.
  2. Checks Basalt out at the pinned commit ("basalt-src") into <LOCALLM_HOME>\src\basalt, optionally reverting
     commits on top (an A/B of one change), and builds it with Visual Studio 2022 Build Tools and the release
     workflow's options, for this model only (qwen4exp) and this GPU (sm_120).
  3. Copies the release archive's file list (Basalt's tools/package_release.py) to
     <LOCALLM_HOME>\runtime\basalt-<short sha>[-<suffix>], beside the release runtime, which stays the default.

  Serve it with: .\scripts\serve.ps1 -Runtime basalt-<short sha>   (matrix.py --runtime, sweep variants "runtime").
  The CUDA 13 DLLs come from the existing runtime\cuda13 folder (install.ps1 -Stack basalt), as for the release.

.EXAMPLE
  .\scripts\build_basalt.ps1                                  # main at the pinned commit -> runtime\basalt-8a71034
  .\scripts\build_basalt.ps1 -Revert 945cafc -Suffix no945    # the same with one commit reverted
#>
param(
    [string]$Commit,
    [string[]]$Revert = @(),
    [string]$Suffix = '',
    [int]$Jobs = 12,
    [switch]$Reconfigure
)
. "$PSScriptRoot\common.ps1"

$src = $Pins.runtimes.'basalt-src'
if (-not $Commit) { $Commit = $src.commit }
$tk = $Pins.runtimes.'cuda13-toolkit'
$cuda = Join-Path $LocalLmHome ("toolchain\cuda-" + $tk.version)
$srcDir = Join-Path $LocalLmHome 'src\basalt'
$buildDir = Join-Path $LocalLmHome 'build\basalt'

# --- 1. CUDA toolkit components, merged into one tree (nvcc finds nvvm, crt and the headers relative to bin\) ------
$stampValue = (@($tk.components.PSObject.Properties | ForEach-Object { $_.Value.sha256 }) -join ',')
$stamp = Join-Path $cuda '.locallm-sha256'
if ((Test-Path $stamp) -and ((Get-Content $stamp -Raw).Trim() -eq $stampValue)) {
    Write-Ok "$cuda already at $($tk.version)"
} else {
    $cache = Join-Path $LocalLmHome 'downloads'
    Ensure-Dir $cache
    if (Test-Path $cuda) { Remove-Item -Recurse -Force $cuda }
    Ensure-Dir $cuda
    foreach ($c in $tk.components.PSObject.Properties) {
        $pin = $c.Value
        $zip = Join-Path $cache ([System.IO.Path]::GetFileName($pin.url))
        if (-not ((Test-Path $zip) -and ((Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower() -eq $pin.sha256))) {
            Write-Step "Downloading $($c.Name) $($pin.version)"
            & "$env:SystemRoot\System32\curl.exe" -sS -L --fail --retry 3 -o $zip $pin.url
            if ($LASTEXITCODE -ne 0) { throw "download failed: $($pin.url)" }
        }
        Assert-Sha256 $zip $pin.sha256
        $tmp = Join-Path $cache ("unpack-" + $c.Name)
        if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
        Expand-Archive -Path $zip -DestinationPath $tmp -Force
        $top = @(Get-ChildItem $tmp)
        $from = if ($top.Count -eq 1 -and $top[0].PSIsContainer) { $top[0].FullName } else { $tmp }
        Get-ChildItem -Force $from | ForEach-Object { Copy-Item -Recurse -Force $_.FullName $cuda }
        Remove-Item -Recurse -Force $tmp
        Write-Ok "$($c.Name) $($pin.version)"
    }
    Set-Content -Path $stamp -Value $stampValue -NoNewline
}
$nvcc = Join-Path $cuda 'bin\nvcc.exe'
if (-not (Test-Path $nvcc)) { throw "nvcc missing in $cuda" }

# --- 2. Source at the pinned commit (the commit hash is the integrity check) ----------------------------------------
if (-not (Test-Path (Join-Path $srcDir '.git'))) {
    Write-Step "Cloning $($src.repo)"
    Ensure-Dir (Split-Path $srcDir)
    git clone --filter=blob:none --no-checkout $src.repo $srcDir
    if ($LASTEXITCODE -ne 0) { throw 'git clone failed' }
}
git -C $srcDir fetch --quiet origin
if ($LASTEXITCODE -ne 0) { throw 'git fetch failed' }
git -C $srcDir checkout --quiet --force --detach $Commit
if ($LASTEXITCODE -ne 0) { throw "git checkout $Commit failed" }
git -C $srcDir clean -fdxq -e bin
$head = (git -C $srcDir rev-parse HEAD).Trim()
foreach ($r in $Revert) {
    Write-Step "Reverting $r"
    git -C $srcDir -c user.name=locallm -c user.email=locallm@localhost revert --no-edit $r
    if ($LASTEXITCODE -ne 0) { git -C $srcDir revert --abort; throw "git revert $r failed" }
}
$short = $head.Substring(0, 7)
$name = 'basalt-' + $short + $(if ($Suffix) { '-' + $Suffix } else { '' })
Write-Ok "source at $head$(if ($Revert) { ' with ' + ($Revert -join ', ') + ' reverted' })"

# --- 3. MSVC 2022 environment (what Basalt's windows-2022 CI job uses) -----------------------------------------------
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -version '[17.0,18.0)' -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1
if (-not $vs) { throw 'Visual Studio 2022 Build Tools with the C++ x64 tools not found' }
$envCmd = Join-Path $env:TEMP 'locallm-vcvars.cmd'
Set-Content -Path $envCmd -Value ('@call "' + (Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat') + '" >nul' + "`r`n@set") -Encoding ASCII
& cmd.exe /c $envCmd | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { Set-Item -Path ("env:" + $matches[1]) -Value $matches[2] } }
Remove-Item $envCmd
$env:CUDA_PATH = $cuda
$env:PATH = (Join-Path $cuda 'bin') + ';' + $env:PATH

# --- 4. Configure and build ---------------------------------------------------------------------------------------
if ($Reconfigure -and (Test-Path $buildDir)) { Remove-Item -Recurse -Force $buildDir }
$cudaFwd = $cuda -replace '\\', '/'
$cfg = @('-S', $srcDir, '-B', $buildDir, '-G', 'Ninja',
    '-DCMAKE_BUILD_TYPE=Release', '-DBUILD_TESTING=OFF', '-DBASALT_MODELS=qwen4exp',
    '-DBASALT_PYTHON_ENV=OFF', '-DBASALT_CUDA_RUNPATH=OFF', '-DCMAKE_CUDA_ARCHITECTURES=120',
    '-DCMAKE_C_COMPILER=cl', '-DCMAKE_CXX_COMPILER=cl',
    ('-DCMAKE_CUDA_COMPILER=' + $cudaFwd + '/bin/nvcc.exe'), ('-DCUDAToolkit_ROOT=' + $cudaFwd))
Write-Step "Configuring ($name)"
& cmake @cfg
if ($LASTEXITCODE -ne 0) { throw 'cmake configure failed' }
Write-Step "Building with $Jobs jobs"
$t0 = Get-Date
& cmake --build $buildDir -j $Jobs
if ($LASTEXITCODE -ne 0) { throw 'build failed' }
Write-Ok ("built in {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes)

# --- 5. The release archive's layout, into its own runtime folder ---------------------------------------------------
$dest = Join-Path $RuntimeDir $name
$py = @"
import sys, shutil, pathlib
root, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.path.insert(0, str(root / 'tools'))
import package_release
if dest.exists():
    shutil.rmtree(dest)
for srcf, rel, _ in package_release.members(root, True):
    out = dest / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(srcf, out)
print(dest)
"@
$pyFile = Join-Path $env:TEMP 'locallm-pack-basalt.py'
Set-Content -Path $pyFile -Value $py -Encoding ASCII
python -I $pyFile $srcDir $dest
$packed = $LASTEXITCODE
Remove-Item $pyFile
if ($packed -ne 0) { throw 'packing the runtime failed' }
# basalt serve runs its Python server from <runtime>\.venv; main pins it with pyproject.toml + uv.lock (the release
# shipped requirements.txt, see install.ps1).
Write-Step "Python 3.12 environment for the server (uv sync --locked)"
Push-Location $dest
try {
    & uv sync --locked --python 3.12 --quiet
    if ($LASTEXITCODE -ne 0) { throw 'uv sync failed' }
} finally { Pop-Location }
$info = [ordered]@{ commit = $head; reverted = @($Revert); toolkit = $tk.version; built = (Get-Date).ToString('s') }
$info | ConvertTo-Json | Set-Content -Path (Join-Path $dest 'locallm-build.json') -Encoding ASCII
if ($Revert) { git -C $srcDir checkout --quiet --force --detach $head }
Write-Ok "runtime -> $dest"
Write-Host "  Serve it: .\scripts\serve.ps1 -Runtime $name"
