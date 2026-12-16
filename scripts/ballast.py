"""Hold RAM, to measure a busier desktop without closing anything, or to start every variant of a sweep with the
same free RAM.

    python scripts/ballast.py --gib 3                 # hold 3 GiB
    python scripts/ballast.py --target-avail-gib 16.5 # hold whatever brings Windows' available RAM down to 16.5 GiB

The pages are written and locked in this process's working set (VirtualLock), so Windows can't trim them to the page
file and hand the RAM back; if locking fails they are re-touched every 2 s instead. Prints one line
"ballast: holding X MiB, available now Y MiB" once it holds the memory, then waits until it is stopped or --minutes
pass (default 90, so a forgotten ballast lets go by itself). Stop it through its own process handle
(sweep.py does), never by image name: python.exe is also the benchmark and other tools.
"""

import argparse
import ctypes
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench import ram_free_mib  # noqa: E402

MEM_COMMIT_RESERVE, MEM_RELEASE, PAGE_READWRITE, PAGE = 0x3000, 0x8000, 0x04, 4096


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--gib", type=float, help="hold this much")
    g.add_argument("--target-avail-gib", type=float, help="hold what brings available RAM down to this")
    p.add_argument("--minutes", type=float, default=90)
    a = p.parse_args()
    if os.name != "nt":
        sys.exit("ballast: Windows only (VirtualLock)")

    avail = ram_free_mib()["ram_free_mib"]
    want = a.gib * 1024 if a.gib is not None else avail - a.target_avail_gib * 1024
    size = max(0, int(want)) // 4 * 4 * 2**20  # whole 4 MiB steps
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.VirtualAlloc.restype = ctypes.c_void_p
    k32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.c_ulong]
    k32.VirtualLock.argtypes = k32.VirtualFree.argtypes = None
    addr, locked = None, False
    if size:
        addr = k32.VirtualAlloc(None, size, MEM_COMMIT_RESERVE, PAGE_READWRITE)
        if not addr:
            sys.exit(f"ballast: VirtualAlloc of {size >> 20} MiB failed (error {ctypes.get_last_error()})")
        ctypes.memset(addr, 1, size)
        proc = k32.GetCurrentProcess()
        slack = 256 * 2**20
        if k32.SetProcessWorkingSetSize(ctypes.c_void_p(proc), ctypes.c_size_t(size + slack),
                                        ctypes.c_size_t(size + 2 * slack)):
            locked = bool(k32.VirtualLock(ctypes.c_void_p(addr), ctypes.c_size_t(size)))
    now = ram_free_mib()["ram_free_mib"]
    print(f"ballast: holding {size >> 20} MiB ({'locked' if locked else 'touched every 2 s'}), "
          f"available {avail} -> {now} MiB", flush=True)
    end = time.time() + a.minutes * 60
    buf = (ctypes.c_char * size).from_address(addr) if size and not locked else None
    try:
        while time.time() < end:
            if buf is not None:
                for off in range(0, size, PAGE):
                    buf[off] = b"\x01"
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        if addr:
            k32.VirtualFree(ctypes.c_void_p(addr), ctypes.c_size_t(0), MEM_RELEASE)


if __name__ == "__main__":
    main()
