"""Hold VRAM on the GPU, to measure what happens when another program takes video memory after the server has loaded
(a browser tab playing video, a game launcher), without opening anything.

    python scripts/vram_ballast.py --mib 600          # hold 600 MiB of VRAM

It allocates through the CUDA 13 runtime the Basalt stack installs (%LOCALAPPDATA%\\locallm\\runtime\\cuda13, or
LOCALLM_HOME) and writes the whole block every 2 s, so it stays in use the way an app's VRAM does and the driver
can't park it in system memory as idle. Prints one line "vram ballast: holding X MiB, free Y -> Z MiB" once it holds
the memory, then waits until it is stopped or --minutes pass (default 90). Stop it through its own process handle
(matrix.py does), never by image name: python.exe is also the benchmark and other tools.

On Windows (WDDM) the driver may still move memory between VRAM and system RAM when the card is over-full: which
program's memory moves is the driver's choice, and that is what a run with this ballast measures.
"""

import argparse
import ctypes
import os
import sys
import time


def cudart():
    home = os.environ.get("LOCALLM_HOME") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "locallm")
    path = os.path.join(home, "runtime", "cuda13", "cudart64_13.dll")
    if not os.path.exists(path):
        sys.exit(f"vram ballast: {path} not found (run scripts/install.ps1 -Stack basalt)")
    return ctypes.WinDLL(path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mib", type=int, required=True, help="VRAM to hold")
    p.add_argument("--device", type=int, default=0)
    p.add_argument("--minutes", type=float, default=90)
    a = p.parse_args()

    rt = cudart()
    rt.cudaSetDevice.argtypes = [ctypes.c_int]
    rt.cudaMalloc.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_size_t]
    rt.cudaMemset.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t]
    rt.cudaFree.argtypes = [ctypes.c_void_p]
    rt.cudaMemGetInfo.argtypes = [ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
    for f in (rt.cudaSetDevice, rt.cudaMalloc, rt.cudaMemset, rt.cudaFree, rt.cudaMemGetInfo, rt.cudaDeviceSynchronize):
        f.restype = ctypes.c_int

    def free_mib():
        fr, tot = ctypes.c_size_t(), ctypes.c_size_t()
        return fr.value >> 20 if rt.cudaMemGetInfo(ctypes.byref(fr), ctypes.byref(tot)) == 0 else -1

    if rt.cudaSetDevice(a.device) != 0:
        sys.exit("vram ballast: cudaSetDevice failed")
    before = free_mib()
    size = max(0, a.mib) << 20
    ptr = ctypes.c_void_p()
    if size:
        err = rt.cudaMalloc(ctypes.byref(ptr), size)
        if err != 0:
            sys.exit(f"vram ballast: cudaMalloc of {a.mib} MiB failed (CUDA error {err}); {before} MiB was free")
        rt.cudaMemset(ptr, 1, size)
        rt.cudaDeviceSynchronize()
    print(f"vram ballast: holding {a.mib} MiB, free {before} -> {free_mib()} MiB", flush=True)
    end = time.time() + a.minutes * 60
    try:
        while time.time() < end:
            time.sleep(2)
            if size:
                rt.cudaMemset(ptr, 1, size)  # in use, like an app's frame buffers
                rt.cudaDeviceSynchronize()
    except KeyboardInterrupt:
        pass
    finally:
        if size:
            rt.cudaFree(ptr)


if __name__ == "__main__":
    main()
