"""Which files a running server has memory-mapped, and how much of each view is in its working set (Windows, read-only):
does llama.cpp or L0xRE map the n-gram table shard (BIBLE B-339)? `--resident` also counts the pages of each mapped file
that sit in the process's working set (QueryWorkingSetEx; a second or two of CPU on a 30 GB mapping).

  python mapped_files.py <pid> [--resident]
"""
import ctypes
import ctypes.wintypes as w
import os
import sys

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", w.DWORD),
                ("PartitionId", w.WORD), ("RegionSize", ctypes.c_size_t), ("State", w.DWORD), ("Protect", w.DWORD),
                ("Type", w.DWORD)]


class WSEX(ctypes.Structure):
    _fields_ = [("VirtualAddress", ctypes.c_void_p), ("VirtualAttributes", ctypes.c_size_t)]


MEM_COMMIT, MEM_MAPPED, MEM_PRIVATE, MEM_IMAGE = 0x1000, 0x40000, 0x20000, 0x1000000
k32.VirtualQueryEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
psapi.GetMappedFileNameW.argtypes = [w.HANDLE, ctypes.c_void_p, w.LPWSTR, w.DWORD]
psapi.QueryWorkingSetEx.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]


def regions(h):
    addr, m = 0, MBI()
    while k32.VirtualQueryEx(h, addr, ctypes.byref(m), ctypes.sizeof(m)):
        yield m.BaseAddress or 0, m.RegionSize, m.State, m.Type
        addr = (m.BaseAddress or 0) + m.RegionSize


def resident_pages(h, base, size, page=4096):
    n = size // page
    arr = (WSEX * n)(*[WSEX(base + i * page, 0) for i in range(n)])
    if not psapi.QueryWorkingSetEx(h, arr, ctypes.sizeof(arr)):
        return None
    return sum(e.VirtualAttributes & 1 for e in arr)


def main():
    pid, resident = int(sys.argv[1]), "--resident" in sys.argv
    h = k32.OpenProcess(0x0400 | 0x0010, False, pid)  # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
    if not h:
        sys.exit(f"OpenProcess({pid}) failed: {ctypes.get_last_error()}")
    files, private, buf = {}, 0, ctypes.create_unicode_buffer(1024)
    for base, size, state, kind in regions(h):
        if state != MEM_COMMIT:
            continue
        if kind == MEM_PRIVATE:
            private += size
        elif kind == MEM_MAPPED and psapi.GetMappedFileNameW(h, base, buf, 1024):
            name = os.path.basename(buf.value)
            f = files.setdefault(name, [0, 0])
            f[0] += size
            if resident:
                f[1] += (resident_pages(h, base, size) or 0) * 4096
    print(f"private committed: {private / 2**30:.2f} GiB")
    for name, (size, res) in sorted(files.items(), key=lambda x: -x[1][0])[:12]:
        print(f"{size / 2**30:8.2f} GiB mapped" + (f", {res / 2**30:6.2f} GiB in the working set" if resident else "") + f"  {name}")


if __name__ == "__main__":
    main()
