"""Does a model get stuck? The game and agent prompts, N times each: reasoning off at temperature 0, and on with sampling (bench.py's: temperature
1.0, top-p 0.95, top-k 20). Stuck = cut off at the cap with most of the end repeating itself, or seconds of tokens that carry no text. No code =
the answer holds no code block, which both prompts ask for. Run it on every new model or pack before trusting it: a 3-bit Inkling scored 49 of 50
on maths and still got stuck in 3 of 24 long answers (BIBLE B-388).

  python scripts/loopcheck.py --config ornith:long --out docs/benchmarks/<run> [--runs 6] [--min-free-ram-gib 5 --min-free-vram-gib 11]

--config is one of matrix.py's. Starts its own server after `make check`, under the SSD and memory guards. Adds a line per answer to
<out>/loop-check.jsonl and keeps the end of every answer that was stuck or held no code. Exit code 5: not enough memory; 3: a guard stopped it.
"""

import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common  # noqa: E402
import matrix  # noqa: E402
import memcheck  # noqa: E402

URL = "http://127.0.0.1:8090/v1"


def repeated(text):
    """The share of the last 3,000 characters that repeats an earlier 60-character passage of them (a loop is near 1)."""
    tail = text[-3000:]
    seen, again = set(), 0
    for i in range(0, max(0, len(tail) - 60)):
        piece = tail[i:i + 60]
        again += piece in seen
        seen.add(piece)
    return again / max(1, len(tail) - 60)


def ready(proc):
    """Wait until the server answers; False if it ended first."""
    while proc.poll() is None:
        try:
            return bool(bench.stream_chat(URL, "x", "Say hi.", 20, False, 60))
        except (OSError, RuntimeError):
            time.sleep(2)
    return False


def main():
    common.full_speed()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", required=True, choices=matrix.CONFIGS)
    p.add_argument("--out", required=True)
    p.add_argument("--runtime", default="")
    p.add_argument("--engine-args", default="")
    p.add_argument("--name", default="", help="what the results are stored under (default: the config)")
    p.add_argument("--runs", type=int, default=6)
    p.add_argument("--modes", default="off,on")
    p.add_argument("--max-tokens", type=int, default=24000)
    p.add_argument("--min-free-ram-gib", type=float, default=18.2)
    p.add_argument("--min-free-vram-gib", type=float, default=None)
    p.add_argument("--max-wait-min", type=float, default=0)
    a = p.parse_args()
    cfg, name = matrix.CONFIGS[a.config], a.name or a.config
    bench.lowest_effort = common.lowest_effort(cfg["model"])
    slug = name.replace(":", "-").replace("@", "-")
    need_vram = memcheck.vram_needed_gib() if a.min_free_vram_gib is None else a.min_free_vram_gib
    if not memcheck.check(a.min_free_ram_gib, need_vram, a.max_wait_min, lambda s: print(s, flush=True)):
        return 5
    args = f"{cfg.get('engine_args', '')} {a.engine_args}".strip()
    cmd = [sys.executable, os.path.join(common.REPO, "scripts", "serve.py"), "--stack", cfg["stack"], "--model", cfg["model"], "--mode", cfg["mode"],
           "--runtime", a.runtime, "--page-limit-mib", "256", f"--engine-args={args}"]
    with open(os.path.join(a.out, f"loop-check-{slug}.log"), "a", encoding="utf-8") as log:  # kept: a run that broke off is explained here, not by its repeat
        log.write(f"\n== {time.strftime('%Y-%m-%d %H:%M:%S')} {a.modes}\n")
        log.flush()
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        watch = None
        try:
            if not ready(proc):
                print(f"NO RESULT: the server ended with {proc.returncode} (loop-check-{slug}.log)")
                return 3
            watch = memcheck.Watch(lambda s: print(s, flush=True))
            for mode in a.modes.split(","):
                for task in ("game", "agent"):
                    stuck = no_code = 0
                    for i in range(a.runs):
                        thoughts = []
                        r, text = bench.stream_chat(URL, "x", bench.WORKLOADS[task] or bench.agent_prompt(24000), a.max_tokens, mode == "on", 1200, thoughts=thoughts)
                        end = "".join(thoughts) + text
                        row = {"at": time.strftime("%Y-%m-%d %H:%M"), "setup": name, "mode": mode, "task": task, "run": i, "tokens": r["tokens"], "finish": r["finish"],
                               "thinking_chars": len("".join(thoughts)), "answer_chars": len(text), "repeated": round(repeated(end), 2),
                               "silent_s": round(r.get("silent_s", 0)), "write_tps": round(r["decode_tps"])}
                        row["stuck"] = (row["finish"] == "length" and row["repeated"] > 0.5) or row["silent_s"] > 5
                        row["no_code"] = "```" not in text
                        stuck += row["stuck"]
                        no_code += row["no_code"]
                        with open(os.path.join(a.out, "loop-check.jsonl"), "a", encoding="utf-8") as f:
                            f.write(json.dumps(row) + "\n")
                        if row["stuck"] or row["no_code"]:
                            with open(os.path.join(a.out, f"loop-check-{slug}-{mode}-{task}-{i}.txt"), "w", encoding="utf-8") as f:
                                f.write(end[-6000:])
                    print(f"{name:<18} {mode:<3} {task:<6} stuck {stuck} of {a.runs}, no code in {no_code}", flush=True)
        except (OSError, RuntimeError) as e:
            print(f"NO RESULT: {type(e).__name__}: {e}")
            return 3 if watch and watch.why else 4
        finally:
            if watch:
                print(f"least memory free: {watch.end()}")
            matrix.kill_servers(proc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
