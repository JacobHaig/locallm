param([string]$Out)
$ctr = '\Memory\Committed Bytes','\Memory\Available MBytes','\GPU Process Memory(*)\Shared Usage','\GPU Process Memory(*)\Dedicated Usage'
while ($true) {
  $t = Get-Date
  try { $s = (Get-Counter $ctr -ErrorAction Stop).CounterSamples } catch { Start-Sleep 5; continue }
  $b = @(Get-Process basalt -ErrorAction SilentlyContinue)
  $bids = $b | ForEach-Object { 'pid_' + $_.Id + '_' }
  $isB = { param($i) foreach ($x in $bids) { if ($i -like "$x*") { return $true } }; return $false }
  $sh = $s | Where-Object { $_.Path -match 'shared usage' }
  $de = $s | Where-Object { $_.Path -match 'dedicated usage' }
  $bsh = [int](($sh | Where-Object { & $isB $_.InstanceName } | Measure-Object CookedValue -Sum).Sum/1MB)
  $osh = [int](($sh | Where-Object { -not (& $isB $_.InstanceName) } | Measure-Object CookedValue -Sum).Sum/1MB)
  $ode = [int](($de | Where-Object { -not (& $isB $_.InstanceName) } | Measure-Object CookedValue -Sum).Sum/1MB)
  $mc = Get-Process 'Memory Compression' -ErrorAction SilentlyContinue
  $ws = [int]((Get-Process | Measure-Object WorkingSet64 -Sum).Sum/1MB)
  "{0:HH:mm:ss} committed_mib={1} avail_mib={2} basalt_priv_mib={3} basalt_gpu_shared_mib={4} others_gpu_shared_mib={5} others_gpu_dedicated_mib={6} memcompress_ws_mib={7} all_ws_mib={8}" -f $t, [int](($s | Where-Object { $_.Path -match 'committed' }).CookedValue/1MB), [int](($s | Where-Object { $_.Path -match 'available' }).CookedValue), [int](($b | Measure-Object PagedMemorySize64 -Sum).Sum/1MB), $bsh, $osh, $ode, [int]($mc.WorkingSet64/1MB), $ws | Add-Content $Out
  Start-Sleep 5
}
