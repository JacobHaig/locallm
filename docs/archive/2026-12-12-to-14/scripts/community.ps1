param([switch]$PrintOnly)
. "<repo>\scripts\common.ps1"
Add-Cuda13ToPath
$bin = "<LOCALLM_HOME>\runtime\basalt\bin\basalt-bench.exe"
$model = "<LOCALLM_HOME>\models\basalt-nvfp4\Qwen4-35B-A3B-NVFP4.basalt"
$dir = "<scratch>\community"
New-Item -ItemType Directory -Force $dir | Out-Null
$a = @('--community', '--model', $model, '--submitter', 'locallm', '--community-dir', $dir, '--logs', "$dir\logs")
if ($PrintOnly) { $a += '--print-command' }
& $bin @a
