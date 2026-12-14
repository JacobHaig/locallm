param([string]$Out)
$ctr = '\Memory\Committed Bytes','\Memory\Commit Limit','\Memory\Available MBytes','\Memory\Standby Cache Normal Priority Bytes','\Memory\Free & Zero Page List Bytes'
while ($true) {
  $v = (Get-Counter $ctr).CounterSamples | ForEach-Object { [int64]$_.CookedValue }
  $b = @(Get-Process basalt -ErrorAction SilentlyContinue)
  $priv = [int](($b | Measure-Object PagedMemorySize64 -Sum).Sum/1MB)
  $ws = [int](($b | Measure-Object WorkingSet64 -Sum).Sum/1MB)
  $wsp = 0
  if ($b) { try { $wsp = [int](((Get-Counter '\Process(basalt*)\Working Set - Private' -ErrorAction Stop).CounterSamples | Measure-Object CookedValue -Sum).Sum/1MB) } catch {} }
  "{0:HH:mm:ss} committed_mib={1} limit_mib={2} avail_mib={3} standby_mib={4} free_mib={5} basalt_priv_mib={6} basalt_ws_mib={7} basalt_wspriv_mib={8}" -f (Get-Date), [int]($v[0]/1MB), [int]($v[1]/1MB), $v[2], [int]($v[3]/1MB), [int]($v[4]/1MB), $priv, $ws, $wsp | Add-Content $Out
  Start-Sleep 5
}
