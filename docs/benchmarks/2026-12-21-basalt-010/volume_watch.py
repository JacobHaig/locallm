"""Log, every few seconds, what the volume holding <LOCALLM_HOME> reads and writes (every program) beside what this
repo's server reads itself, and free RAM: the gap between the two read figures is what the server's own counter misses
(pages of mapped files, the page file; BIBLE B-325). Samples with no server running are the PC's own background.

  python volume_watch.py out.tsv [--every 5]     # until stopped
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
import common  # noqa: E402


def main():
    out, every = sys.argv[1], float(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 5.0
    names = lambda pids: ",".join(sorted({os.path.basename(p) for pid, p in common.processes().items() if pid in pids}))  # noqa: E731
    new = not os.path.exists(out)
    with open(out, "a", encoding="utf-8") as f:
        if new:
            f.write("time\tserver\tvolume_read_mib_s\tvolume_write_mib_s\tserver_read_mib_s\tram_available_gib\tpagefile_used_mib\n")
        prev, t0 = common.server_io(), time.time()
        while True:
            time.sleep(every)
            now, t1 = common.server_io(), time.time()
            dt, v0, v1 = t1 - t0, prev["volume"], now["volume"]
            same = set(prev["pids"]) == set(now["pids"])
            own = (now["read_bytes"] - prev["read_bytes"]) / 2**20 / dt if same else float("nan")
            f.write(f"{time.strftime('%H:%M:%S')}\t{names(now['pids']) or '-'}\t"
                    f"{(v1['read_bytes'] - v0['read_bytes']) / 2**20 / dt:.1f}\t{(v1['write_bytes'] - v0['write_bytes']) / 2**20 / dt:.1f}\t"
                    f"{own:.1f}\t{common.ram_available_gib()}\t{common.pagefile_used_mib()}\n")
            f.flush()
            prev, t0 = now, t1


if __name__ == "__main__":
    main()
