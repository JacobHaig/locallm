"""Keep Windows awake while benchmarks run.

This PC turns its display off after 15 minutes without input and sleeps after 30. Until 2026-12-15 nothing here asked it
not to, and a run was cut off in the middle of a write at night. A power request is what media players use: it belongs to
this process, changes no setting, and ends with the process. The display still turns off; Windows logs that as "entering
Modern Standby" (event 506), and the clocks don't drop (BIBLE B-260).

  python scripts/awake.py python queue.py     # hold the request while a command runs (Linux: just runs it)
"""
import contextlib
import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

SYSTEM_REQUIRED, EXECUTION_REQUIRED = 1, 3  # POWER_REQUEST_TYPE


class _ReasonContext(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("Flags", wintypes.DWORD), ("Reason", wintypes.LPCWSTR),
                ("_rest", ctypes.c_byte * 16)]  # the union's larger member, unused


@contextlib.contextmanager
def keep_awake(reason="locallm benchmark"):
    """Hold a power request (no idle sleep; this process isn't suspended). Yields True if Windows granted it. Does nothing
    on Linux (a desktop that sleeps when idle: run under `systemd-inhibit`)."""
    if os.name != "nt":
        yield True
        return
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.PowerCreateRequest.restype = wintypes.HANDLE
    k.PowerCreateRequest.argtypes = [ctypes.POINTER(_ReasonContext)]
    k.PowerSetRequest.argtypes = k.PowerClearRequest.argtypes = [wintypes.HANDLE, ctypes.c_int]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    h = k.PowerCreateRequest(ctypes.byref(_ReasonContext(0, 1, reason)))
    ok = bool(h) and h != wintypes.HANDLE(-1).value
    if ok:
        ok = all([k.PowerSetRequest(h, t) for t in (SYSTEM_REQUIRED, EXECUTION_REQUIRED)])
    try:
        yield ok
    finally:
        if h and h != wintypes.HANDLE(-1).value:
            k.CloseHandle(h)


def standby_events(since):
    """How often Windows entered or left Modern Standby since a time.time(); None if the event log can't be read (Linux)."""
    ms = int((time.time() - since) * 1000) + 1000
    q = ("*[System[Provider[@Name='Microsoft-Windows-Kernel-Power'] and (EventID=506 or EventID=507) and "
         f"TimeCreated[timediff(@SystemTime) <= {ms}]]]")
    try:
        r = subprocess.run(["wevtutil", "qe", "System", f"/q:{q}", "/f:xml"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.count("<EventID>") if r.returncode == 0 else None


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with keep_awake("locallm benchmark queue") as granted:
        if not granted:
            print("awake: Windows refused the power request; the PC may sleep", flush=True)
        sys.exit(subprocess.call(sys.argv[1:]))
