"""Run one engine-flag variant at a time through matrix.py, against a baseline, into one matrix.

    python scripts/sweep.py config/sweeps/basalt-knobs.json
    python scripts/sweep.py config/sweeps/basalt-knobs.json --only @base,@pool8 --runs 2

A sweep file names the config, the workloads and the variants ({"@tag": "engine flags"}). Each variant is started
fresh, benchmarked with reasoning off, and stored as "<config><tag>" in <out>/matrix.json. Put a baseline first and
last ("@base", "@base2"): the spread between them is the noise floor for that session.
"""

import argparse
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sweep")
    p.add_argument("--only", default="", help="comma list of variant tags to run")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--min-free-ram-gib", type=float, default=17)
    p.add_argument("--out", default=os.path.join("docs", "benchmarks", datetime.date.today().isoformat() + "-tuning"))
    a = p.parse_args()
    sw = json.load(open(a.sweep))
    only = [t for t in a.only.split(",") if t]
    for tag, flags in sw["variants"].items():
        if only and tag not in only:
            continue
        cmd = [sys.executable, "-u", os.path.join(HERE, "matrix.py"), "--configs", sw["config"], "--tag", tag,
               "--workloads", sw["workloads"], "--reasoning", "off", "--no-prefill", "--merge", "--runs", str(a.runs),
               "--min-free-ram-gib", str(a.min_free_ram_gib), "--out", a.out]
        if flags:
            cmd.append("--engine-args=" + flags)  # "=" form: the value itself starts with "--"
        print(f"\n##### {tag}: {flags or '(defaults)'}", flush=True)
        subprocess.run(cmd)


if __name__ == "__main__":
    main()
