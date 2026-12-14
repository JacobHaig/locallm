param([string]$Log, [string]$BuildArgs = '')
$repo = '<repo>'
$argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "$repo\scripts\build_basalt.ps1") + @($BuildArgs -split '\s+' | Where-Object { $_ })
$p = Start-Process powershell -ArgumentList $argList -WorkingDirectory $repo -NoNewWindow -PassThru `
     -RedirectStandardOutput $Log -RedirectStandardError ($Log + '.err')
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
exit $p.ExitCode
