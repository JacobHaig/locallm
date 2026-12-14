"""Apply the prompt-chunk / pinned-copy defaults to scripts/serve.ps1 (run only when no sweep is using it)."""
p = "scripts/serve.ps1"; s = open(p, encoding="utf-8").read()
a = """        Write-Warn2 "See docs/TUNING.md section 1b; .\\scripts\\doctor.ps1 lists the apps holding RAM."
    }
}
"""
b = """        Write-Warn2 "See docs/TUNING.md section 1b; .\\scripts\\doctor.ps1 lists the apps holding RAM."
    }
    # Prompt chunk and pinned RAM copy (docs/TUNING.md section 1d, measured 2026-12-13 on -Mode long):
    # 16K chunks read 32K-128K prompts ~2x faster than the auto chunk (no SSD re-reads of borrowed cache slots).
    # Basalt sizes its RAM copy of the experts at ~(available - 7.95 GiB) with them and pins it only up to ~12.0 GiB
    # (vision on; ~12.6-13.1 off, with the copy ~0.7 GiB larger); a pageable copy writes 4.5-8.5% slower. Above
    # ~19.6 GiB available, raise --ram-reserve-mib by as much to keep the copy pinned; below it keep the
    # default 2048, since the reserve also raises Basalt's RAM floor (the expert-placement cliff, section 1b).
    $basaltDefaults = @()
    if ($EngineArgs -notmatch '--prefill(\\s|$)') { $basaltDefaults += @('--prefill', '16384') }
    if ($EngineArgs -notmatch '--ram-reserve-mib' -and $avail -gt 19.6) {
        $reserve = 2048 + 256 * [math]::Ceiling(($avail - 19.6) * 4)   # 1 GiB per GiB, in 256 MiB steps
        $basaltDefaults += @('--ram-reserve-mib', "$reserve")
        Write-Host ("  {0} GiB RAM available: --ram-reserve-mib {1} keeps Basalt's RAM copy under the pin limit." -f $avail, $reserve)
    }
}
"""
assert a in s, "anchor 1"; s = s.replace(a, b)
a = """        'max'  { $cmdArgs += @('--kv', 'nvfp4', '--max-context', '1048576') }
    }
}"""
b = """        'max'  { $cmdArgs += @('--kv', 'nvfp4', '--max-context', '1048576') }
    }
    if ($basaltDefaults) { $cmdArgs += $basaltDefaults }   # before -EngineArgs, which Basalt reads last (last wins)
}"""
assert a in s, "anchor 2"; s = s.replace(a, b)
a = """$cmdArgs = @('serve', '--model', $modelFile"""
assert a in s
# $basaltDefaults must exist for the STQ pack too (no RAM block ran)
s = s.replace("""if ($Stack -eq 'basalt' -and $Model -eq 'basalt-nvfp4') {
    $avail = Get-RamAvailableGiB""", """$basaltDefaults = @()
if ($Stack -eq 'basalt' -and $Model -eq 'basalt-nvfp4') {
    $avail = Get-RamAvailableGiB""")
s = s.replace("""    $basaltDefaults = @()
    if ($EngineArgs -notmatch '--prefill""", """    if ($EngineArgs -notmatch '--prefill""")
open(p, "w", encoding="utf-8").write(s)
print("patched")
