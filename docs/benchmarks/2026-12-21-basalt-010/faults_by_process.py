"""Which processes take hard page faults (pages read from the disk: a mapped file or the page file), and how many, over a
window, beside what the whole drive read: per-process read counters don't see paging I/O (BIBLE B-325, B-339). Windows,
no admin.

  python faults_by_process.py [--seconds 30]
"""
import ctypes
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
import common  # noqa: E402


def snapshot():
    """{pid: (image name, hard faults so far)} from NtQuerySystemInformation's process list (x64 offsets: HardFaultCount
    0x10, ImageName UNICODE_STRING 0x38 (length) / 0x40 (buffer), UniqueProcessId 0x50)."""
    size, nt = 1 << 20, ctypes.WinDLL("ntdll")
    while True:
        buf, got = ctypes.create_string_buffer(size), ctypes.c_ulong()
        if nt.NtQuerySystemInformation(5, buf, size, ctypes.byref(got)) & 0xFFFFFFFF != 0xC0000004:
            break
        size *= 2
    raw, base, off, out = buf.raw, ctypes.addressof(buf), 0, {}
    while True:
        pid = int.from_bytes(raw[off + 0x50:off + 0x58], "little")
        n = int.from_bytes(raw[off + 0x38:off + 0x3A], "little")
        ptr = int.from_bytes(raw[off + 0x40:off + 0x48], "little")
        name = raw[ptr - base:ptr - base + n].decode("utf-16-le", "replace") if ptr and n else ("System Idle" if not pid else "?")
        out[pid] = (name, int.from_bytes(raw[off + 0x10:off + 0x14], "little"))
        step = int.from_bytes(raw[off:off + 4], "little")
        if not step:
            return out
        off += step


def main():
    secs = float(sys.argv[sys.argv.index("--seconds") + 1]) if "--seconds" in sys.argv else 30.0
    a, va, t = snapshot(), common.volume_io(), time.time()
    time.sleep(secs)
    b, vb, dt = snapshot(), common.volume_io(), time.time() - t
    rows = sorted(((b[p][1] - a[p][1], p, b[p][0]) for p in b if p in a and b[p][1] > a[p][1]), reverse=True)
    print(f"{dt:.0f} s: the drive read {(vb['read_bytes'] - va['read_bytes']) / 2**20:.0f} MiB "
          f"({(vb['read_bytes'] - va['read_bytes']) / 2**20 / dt:.1f} MiB/s)")
    for d, pid, name in rows[:10]:
        print(f"{d:9,} hard faults ({d * 4 / 1024:7.1f} MiB at 4 KiB)  {name} ({pid})")


if __name__ == "__main__":
    main()
