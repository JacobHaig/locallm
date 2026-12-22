"""How much of a file sits in Windows' file cache, without admin rights: time single 4 KiB buffered reads at random
offsets. A cached page comes back in microseconds; one that has to come from the SSD takes ~50 us or more. Checks whether
`queue.py`'s eviction (reading files bigger than RAM) really pushed the GGUF out before a "cold" run (BIBLE B-339). Each
uncached probe reads one page cluster from the drive and leaves it cached, so a second look at the same file takes
another `--seed` (the same seed re-reads the pages the first probe cached).

  python cache_probe.py <file> [--samples 2000] [--threshold-us 30] [--seed 1]
"""
import os
import random
import sys
import time


def main():
    path = sys.argv[1]
    n = int(sys.argv[sys.argv.index("--samples") + 1]) if "--samples" in sys.argv else 2000
    cut = float(sys.argv[sys.argv.index("--threshold-us") + 1]) if "--threshold-us" in sys.argv else 30.0
    pages = os.path.getsize(path) // 4096
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    rng = random.Random(seed)
    times = []
    with open(path, "rb", buffering=0) as f:
        for p in rng.sample(range(pages), n):
            f.seek(p * 4096)
            t = time.perf_counter()
            f.read(4096)
            times.append((time.perf_counter() - t) * 1e6)
    times.sort()
    cached = sum(t < cut for t in times)
    print(f"{os.path.basename(path)}: {cached}/{n} probes under {cut:.0f} us ({100 * cached / n:.0f}% cached); "
          f"median {times[n // 2]:.1f} us, p10 {times[n // 10]:.1f}, p90 {times[9 * n // 10]:.1f}; seed {seed}")


if __name__ == "__main__":
    main()
