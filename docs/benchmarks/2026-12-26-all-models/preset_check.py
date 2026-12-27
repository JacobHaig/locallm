"""Starts a preset as a person would (gmake <preset> IDLE=1), asks it twice around its idle unload, and stops it through its own command.

python docs/benchmarks/2026-12-26-all-models/preset_check.py muse-l0xre [THINK=off]
"""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts"))
import common  # noqa: E402

URL = "http://127.0.0.1:8090"


def get(path, body=None, timeout=300):
    req = urllib.request.Request(URL + path, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def wait(what, test, seconds):
    t = time.time()
    while time.time() - t < seconds:
        try:
            if test():
                print(f"{time.strftime('%H:%M:%S')} {what} after {time.time() - t:.0f} s; {common.gpu_free_mib()} MiB of the card free", flush=True)
                return
        except OSError:
            pass
        time.sleep(1)
    raise SystemExit(f"{what}: not within {seconds} s")


def ask():
    t = time.time()
    r = get("/v1/chat/completions", {"messages": [{"role": "user", "content": "Write a Python function that returns the n-th Fibonacci number. Only the code."}], "max_tokens": 9000})
    m = r["choices"][0]
    print(f"   answer in {time.time() - t:.1f} s: {r['usage']['completion_tokens']} tokens, {m['finish_reason']}, code {'def ' in m['message']['content']}", flush=True)


log = open(Path(__file__).parent / f"preset-check-{sys.argv[1]}.log", "w", encoding="utf-8")
print(f"{common.gpu_free_mib()} MiB of the card free before")
p = subprocess.Popen(["gmake", *sys.argv[1:], "IDLE=1"], cwd=REPO, stdout=log, stderr=subprocess.STDOUT)
try:
    wait("answers its health check", lambda: p.poll() is not None or get("/health", timeout=3).get("status") == "ok", 120)
    ask()
    wait("unloaded itself", lambda: get("/props", timeout=3).get("is_sleeping") is True, 120)
    ask()  # loads the model again
finally:
    subprocess.run(["gmake", "stop"], cwd=REPO)
    print("the preset's command ended with", p.wait(60), "and servers left:", common.server_pids(), flush=True)
