param([string]$Out)
while ($true) {
  $c = Get-Counter '\Memory\Committed Bytes','\Memory\Commit Limit','\Memory\Available MBytes'
  $v = $c.CounterSamples | ForEach-Object { [int64]$_.CookedValue }
  $pf = (Get-CimInstance Win32_PageFileUsage).AllocatedBaseSize
  $b = @(Get-Process basalt -ErrorAction SilentlyContinue)
  $bp = [int](($b | Measure-Object PagedMemorySize64 -Sum).Sum/1MB)
  "{0:HH:mm:ss} committed_mib={1} limit_mib={2} avail_mib={3} pagefile_mb={4} basalt_priv_mib={5}" -f (Get-Date), [int]($v[0]/1MB), [int]($v[1]/1MB), $v[2], $pf, $bp | Add-Content $Out
  Start-Sleep 5
}
