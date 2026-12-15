# Start llama.cpp like matrix's llamacpp:h2h, sample paging counters while one prose + one code request run.
param([string]$Extra = '')
. "<repo>\scripts\common.ps1"
Add-Cuda13ToPath
$dir = Join-Path $RuntimeDir 'llamacpp'
$m = Join-Path $ModelDir 'gguf-iq4xs\UD-IQ4_XS\Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf'
$a = @('-m', $m, '--host', '127.0.0.1', '--port', '8090', '-c', '65536', '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
  '--spec-type', 'draft-mtp', '--spec-draft-n-max', '3', '--alias', 'qwen4')
if ($Extra) { $a += $Extra -split '\s+' }
$p = Start-Process -FilePath (Join-Path $dir 'llama-server.exe') -ArgumentList $a -WorkingDirectory $dir -PassThru -WindowStyle Hidden -RedirectStandardError "$PSScriptRoot\probe-server.log"
for ($i = 0; $i -lt 120; $i++) { Start-Sleep 2; try { $r = Invoke-RestMethod http://127.0.0.1:8090/health -TimeoutSec 2; if ($r.status -eq 'ok') { break } } catch {} }
$o = Get-CimInstance Win32_OperatingSystem; "ready; available {0:N1} GB" -f ($o.FreePhysicalMemory/1MB)
$job = Start-Job { typeperf '\Memory\Page Reads/sec' '\Memory\Pages Input/sec' '\PhysicalDisk(_Total)\Disk Read Bytes/sec' '\Processor(_Total)\% Processor Time' -si 2 -sc 25 }
python -I -u "<repo>\scripts\bench.py" --url http://127.0.0.1:8090/v1 --workloads prose,code --runs 1 2>&1 | Select-Object -Last 6
$o = Get-CimInstance Win32_OperatingSystem; "after; available {0:N1} GB" -f ($o.FreePhysicalMemory/1MB)
Get-Process -Id $p.Id | Select-Object @{n='WS_GB';e={[math]::Round($_.WorkingSet64/1GB,1)}},@{n='Priv_GB';e={[math]::Round($_.PrivateMemorySize64/1GB,1)}}
Wait-Job $job -Timeout 60 | Out-Null; Receive-Job $job | Select-Object -Last 26
Stop-Process -Id $p.Id -Force
