"""How often does Inkling 2 Mini get stuck, per setup? The game and agent prompts, N times each: lowest effort at temperature 0 ("off") and full
effort with sampling ("on", bench.py's: temperature 1.0, top-p 0.95, top-k 20). Stuck = cut off at the cap with most of the end repeating itself, or
seconds of tokens that carry no text. No code = the answer holds no code block, which both prompts ask for. One server start per setup, whole
card unless its name says 10gb. Results are appended to loop-check.jsonl.

  python docs/benchmarks/2026-12-23-basalt-011/loop_check.py [--runs 6] [--only "iq3,basalt"]
"""

import argparse
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import bench  # noqa: E402
import common  # noqa: E402

GGUF = ["--stack", "llamacpp", "--runtime", "llamacpp-b13649"]
IQ3, IQ4 = GGUF + ["--model", "inkling2-mini-gguf-iq3s"], GGUF + ["--model", "inkling2-mini-gguf-iq4xs"]
CTX = "-c 65536 -fitt 1536"
SETUPS = {
    "iq3": IQ3 + [f"--engine-args={CTX}"],  # whole on the card: no expert cache
    "iq4": IQ4 + [f"--engine-args={CTX}"],
    "iq3-10gb": IQ3 + ["--engine-args=-c 65536 -fitt 7270"],  # 8 GiB of the card, with the expert cache
    # llama.cpp #32778 / #32710: wrong output on long Inkling prompts when experts sit in RAM; "--no-op-offload fixes it"
    "iq3-10gb-noop": IQ3 + ["--engine-args=-c 65536 -fitt 7270 --no-op-offload"],
    "iq4-10gb": IQ4 + ["--engine-args=-c 65536 -fitt 7270"],
    "iq4-10gb-noop": IQ4 + ["--engine-args=-c 65536 -fitt 7270 --no-op-offload"],
    "basalt": ["--model", "inkling2-mini-nvfp4"],
}


def repeated(text):
    """The share of the last 3,000 characters that repeats an earlier 60-character passage of them (a loop is near 1)."""
    tail = text[-3000:]
    seen, again = set(), 0
    for i in range(0, max(0, len(tail) - 60)):
        piece = tail[i:i + 60]
        again += piece in seen
        seen.add(piece)
    return again / max(1, len(tail) - 60)


def ready():
    for _ in range(300):
        try:
            return bench.stream_chat("http://127.0.0.1:8090/v1", "x", "Say hi.", 20, False, 60)
        except (OSError, RuntimeError):
            time.sleep(2)
    raise SystemExit("no server")


HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--runs", type=int, default=6)
ap.add_argument("--only", default=",".join(SETUPS))
ap.add_argument("--modes", default="off,on")
a = ap.parse_args()
for name in a.only.split(","):
    with open(os.path.join(HERE, f"loop-check-{name}.log"), "w", encoding="utf-8") as log:
        p = subprocess.Popen([sys.executable, os.path.join(REPO, "scripts", "serve.py"), *SETUPS[name]], stdout=log, stderr=subprocess.STDOUT)
        ready()
        for mode in a.modes.split(","):
            for task in ("game", "agent"):
                stuck = no_code = 0
                for i in range(a.runs):
                    thoughts = []
                    r, text = bench.stream_chat("http://127.0.0.1:8090/v1", "x", bench.WORKLOADS[task] or bench.agent_prompt(24000), 24000, mode == "on",
                                                1200, thoughts=thoughts)
                    end = "".join(thoughts) + text
                    row = {"setup": name, "mode": mode, "task": task, "run": i, "tokens": r["tokens"], "finish": r["finish"], "thinking_chars":
                           len("".join(thoughts)), "answer_chars": len(text), "repeated": round(repeated(end), 2), "silent_s":
                           round(r.get("silent_s", 0)), "write_tps": round(r["decode_tps"])}
                    row["stuck"] = (row["finish"] == "length" and row["repeated"] > 0.5) or row["silent_s"] > 5
                    row["no_code"] = "```" not in text
                    stuck += row["stuck"]
                    no_code += row["no_code"]
                    with open(os.path.join(HERE, "loop-check.jsonl"), "a", encoding="utf-8") as f:
                        f.write(json.dumps(row) + "\n")
                    if row["stuck"] or row["no_code"]:
                        with open(os.path.join(HERE, f"loop-check-{name}-{mode}-{task}-{i}.txt"), "w", encoding="utf-8") as f:
                            f.write(end[-6000:])
                print(f"{name:<9} {mode:<3} {task:<6} stuck {stuck} of {a.runs}, no code in {no_code}", flush=True)
        common.stop_servers()
        p.wait(60)
        time.sleep(5)
