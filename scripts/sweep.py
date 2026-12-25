"""Run one engine-flag variant at a time through matrix.py, against a baseline, into one matrix.

    python scripts/sweep.py config/sweeps/basalt-knobs.json
    python scripts/sweep.py config/sweeps/basalt-knobs.json --only @base,@pool8 --runs 2

A sweep file names the config, the workloads and the variants ({"@tag": "engine flags"}). Each variant is started
fresh, benchmarked with reasoning off (or the sweep's "reasoning": "on" / "off,on"), and stored as "<config><tag>"
in <out>/matrix.json. Put a baseline first and
last ("@base", "@base2"): the spread between them is the noise floor for that session. Optional keys: "prefill"
(prompt sizes to read after the workloads, e.g. [4096, 32768]), "load_only", "min_free_ram_gib" with
"max_wait_min" (wait that long for the RAM; the variant isn't run without it), "out", and "ballast":
{"target_avail_gib": 16.5} (or {"gib": 3}) to hold RAM with scripts/ballast.py while each variant runs, so every
start sees the same free RAM (a busier desktop, without closing anything). "evals": ["gsm8k"] with "eval_limit": N
runs accuracy sets (scripts/evals.py) in each start, e.g. a long run of short requests; "workloads" may be "".
A variant may be a dict instead of a flag string: {"engine_args": "...", "vram_ballast_mib": N, "longctx": [...],
"runtime": "basalt-8a71034"} (a Basalt built from source by scripts/build_basalt.py; default the release).

To stop a sweep cleanly between variants, create "<sweep file>.stop" (e.g. config/sweeps/basalt-knobs.json.stop);
it is checked before each variant and deleted when it takes effect.
"""

import argparse
import datetime
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sweep")
    p.add_argument("--only", default="", help="comma list of variant tags to run")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--min-free-ram-gib", type=float, default=None, help="default: the sweep file's, else 17")
    p.add_argument("--out", default=os.path.join("docs", "benchmarks", datetime.date.today().isoformat() + "-tuning"))
    a = p.parse_args()
    sw = json.load(open(a.sweep))
    only = [t for t in a.only.split(",") if t]
    gate = a.min_free_ram_gib if a.min_free_ram_gib is not None else sw.get("min_free_ram_gib", 17)
    stop = a.sweep + ".stop"
    for tag, flags in sw["variants"].items():
        if only and tag not in only:
            continue
        extra = flags if isinstance(flags, dict) else {}  # {"engine_args": "...", "vram_ballast_mib": N, "longctx": [...], "runtime": "..."}
        flags = extra.get("engine_args", "") if extra else flags
        if os.path.exists(stop):
            os.remove(stop)
            print(f"\n##### stopped before {tag}: {stop} was present", flush=True)
            return
        cmd = [sys.executable, "-u", os.path.join(HERE, "matrix.py"), "--configs", sw["config"], "--tag", tag,
               "--workloads", sw["workloads"], "--reasoning", sw.get("reasoning", "off"), "--merge",
               "--runs", str(a.runs), "--min-free-ram-gib", str(gate), "--out", sw.get("out", a.out)]
        cmd += ["--prefill", ",".join(map(str, sw["prefill"]))] if sw.get("prefill") else ["--no-prefill"]
        if sw.get("max_wait_min") is not None:
            cmd += ["--max-wait-min", str(sw["max_wait_min"])]
        if sw.get("load_only"):
            cmd.append("--load-only")
        if flags:
            cmd.append("--engine-args=" + flags)  # "=" form: the value itself starts with "--"
        if extra.get("vram_ballast_mib"):
            cmd += ["--vram-ballast-mib", str(extra["vram_ballast_mib"])]
        if extra.get("runtime"):  # a Basalt built from source (scripts/build_basalt.py)
            cmd += ["--runtime", extra["runtime"]]
        longctx = extra.get("longctx", sw.get("longctx"))  # long-context sizes, the sweep's or this variant's own
        if longctx:
            cmd += ["--longctx", ",".join(map(str, longctx))]
        if sw.get("prefill_runs"):
            cmd += ["--prefill-runs", str(sw["prefill_runs"])]
        if sw.get("evals"):  # accuracy sets (scripts/evals.py), e.g. a long run of short requests
            cmd += ["--evals", ",".join(sw["evals"]), "--eval-limit", str(sw.get("eval_limit", 0))]
        print(f"\n##### {tag}: {flags or '(defaults)'}"
              + (f", runtime {extra['runtime']}" if extra.get("runtime") else "")
              + (f", {extra['vram_ballast_mib']} MiB VRAM taken after load" if extra.get("vram_ballast_mib") else "")
              + (f", long context {longctx}" if longctx else ""),
              flush=True)
        ballast = start_ballast(sw.get("ballast"))
        try:
            rc = subprocess.run(cmd).returncode
        finally:
            if ballast:
                ballast.terminate()  # through its own handle: never by image name (python.exe runs this too)
                ballast.wait()
        if rc:  # e.g. a misspelled workload: every later variant would fail the same way
            sys.exit(f"{tag}: matrix.py exited with {rc}; the sweep stops here")


def start_ballast(spec):
    """Hold RAM for one variant (see scripts/ballast.py); returns the process, or None without a spec."""
    if not spec:
        return None
    time.sleep(10)  # let the previous server's memory come back first
    arg = (["--target-avail-gib", str(spec["target_avail_gib"])] if "target_avail_gib" in spec
           else ["--gib", str(spec["gib"])])
    proc = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "ballast.py"), *arg], stdout=subprocess.PIPE,
                            text=True)
    print(proc.stdout.readline().rstrip() or "ballast: no output", flush=True)
    return proc


if __name__ == "__main__":
    main()
