"""Start a preset for real through scripts/start.py, without opening its web page, ask it one thing and read one long prompt, then stop it.

  python docs/benchmarks/2026-12-23-basalt-011/preset_live.py daily                       # as `make daily` runs it
  python docs/benchmarks/2026-12-23-basalt-011/preset_live.py daily --hold 18.3           # with RAM held to 18.3 GiB available first
  python docs/benchmarks/2026-12-23-basalt-011/preset_live.py daily --first-chunk 16384   # a chunk the RAM copy can't cover: it must step down
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import common  # noqa: E402
import start  # noqa: E402

API = "http://127.0.0.1:8090/v1"


def chat(prompt, cap):
    body = json.dumps({"model": "qwen4", "messages": [{"role": "user", "content": prompt}], "max_tokens": cap, "temperature": 0,
                       "reasoning_effort": "none"}).encode()
    t = time.time()
    with urllib.request.urlopen(urllib.request.Request(API + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=600) as r:
        d = json.load(r)
    u = d["usage"]
    return (f"{u['prompt_tokens']} prompt tokens, {u['completion_tokens']} output tokens, {time.time() - t:.1f} s, "
            f"starts {d['choices'][0]['message']['content'][:40]!r}")


def ask(tokens):
    """Waits for an answer (a start the guard stops for its chunk is made again, so a refused connection is not the end)."""
    t0, records = time.time(), "\n".join(f"Record {i}: value {i * 7919 % 100003}." for i in range(tokens // 13))
    try:
        while True:
            try:
                first = chat("Write a Python function that merges two sorted lists.", 300)
                break
            except OSError:
                if time.time() - t0 > 600:
                    raise
                time.sleep(2)
        print(f"TEST first answer {time.time() - t0:.0f} s after the start: {first}; {common.ram_available_gib()} GiB of RAM available", flush=True)
        print("TEST long prompt: " + chat(records + "\nReply with the word done.", 8), flush=True)
    except Exception as e:
        print(f"TEST failed: {e!r}", flush=True)
    finally:
        common.stop_servers()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("preset")
    p.add_argument("--hold", type=float, default=0)
    p.add_argument("--first-chunk", type=int, default=0)
    p.add_argument("--tokens", type=int, default=131072)
    a = p.parse_args()
    start.PRESETS = {k: (what, options, flags.replace(" --open", "")) for k, (what, options, flags) in start.PRESETS.items()}
    if a.first_chunk:
        start.CHUNKS = [(0.0, a.first_chunk, 2048), start.CHUNKS[-1]]
    ballast = subprocess.Popen([sys.executable, "-u", os.path.join(REPO, "scripts", "ballast.py"), "--target-avail-gib", str(a.hold)],
                               stdout=subprocess.PIPE, text=True) if a.hold else None
    try:
        if ballast:
            print(ballast.stdout.readline().rstrip(), flush=True)
        threading.Thread(target=ask, args=(a.tokens,), daemon=True).start()
        sys.argv = [sys.argv[0], a.preset]
        print(f"TEST start.py returned {start.main()}", flush=True)
    finally:
        if ballast:
            ballast.kill()
