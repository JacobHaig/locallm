param([string]$Out)
while ($true) {
  $b = Get-Process basalt -ErrorAction SilentlyContinue | Sort-Object WorkingSet64 -Descending | Select-Object -First 1
  $sh = 0; $de = 0; $av = 0
  try {
    $s = (Get-Counter '\GPU Process Memory(*)\Shared Usage','\GPU Process Memory(*)\Dedicated Usage','\Memory\Available MBytes' -ErrorAction Stop).CounterSamples
    if ($b) {
      $m = $s | Where-Object { $_.InstanceName -match ('pid_' + $b.Id + '_') }
      $sh = [int](($m | Where-Object { $_.Path -match 'shared usage' } | Measure-Object CookedValue -Sum).Sum/1MB)
      $de = [int](($m | Where-Object { $_.Path -match 'dedicated usage' } | Measure-Object CookedValue -Sum).Sum/1MB)
    }
    $av = [int](($s | Where-Object { $_.Path -match 'available mbytes' }).CookedValue)
  } catch {}
  "{0:HH:mm:ss} basalt_gpu_shared_mib={1} basalt_gpu_dedicated_mib={2} avail_mib={3}" -f (Get-Date), $sh, $de, $av | Add-Content $Out
  Start-Sleep 5
}
