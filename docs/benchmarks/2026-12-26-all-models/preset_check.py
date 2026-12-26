"""Starts presets as `make <preset> THINK=...` does and asks one question that says nothing about reasoning: does THINK= hold, and does the answer come?

  python docs/benchmarks/2026-12-26-all-models/preset_check.py "muse-gguf off" "muse 2048"
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import common  # noqa: E402

ASK = "Write a Python function that returns the longest palindromic substring of a string in O(n), with a short explanation."


def ask():
    body = json.dumps({"model": "x", "messages": [{"role": "user", "content": ASK}], "max_tokens": 12000}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8090/v1/chat/completions", body, {"Content-Type": "application/json"}), timeout=300))
    m = r["choices"][0]["message"]
    return len(m.get("reasoning_content") or m.get("reasoning") or ""), len(m.get("content") or ""), r["usage"]["completion_tokens"], r["choices"][0]["finish_reason"], "```" in (m.get("content") or "")


for case in sys.argv[1:]:
    preset, _, think = case.partition(" ")
    extra, _, args = think.partition(" ")
    with open(os.path.join(HERE, "preset-check.log"), "a", encoding="utf-8") as log:
        log.write(f"\n== {case}\n")
        log.flush()
        p = subprocess.Popen([sys.executable, "-u", "scripts/start.py", preset, "--think", extra, f"--engine-args={args}"], cwd=common.REPO, stdout=log, stderr=subprocess.STDOUT)
        t = time.time()
        try:
            while p.poll() is None:
                try:
                    urllib.request.urlopen("http://127.0.0.1:8090/v1/models", timeout=2)
                    break
                except OSError:
                    time.sleep(1)
            ready, t = time.time() - t, time.time()
            for _ in range(20):
                try:
                    thought, text, tokens, end, code = ask()
                    break
                except OSError:
                    time.sleep(2)
            s = time.time() - t
            line = f"{case:<28} ready in {ready:.0f} s; {thought} characters of thought, {text} of answer, {tokens} tokens in {s:.0f} s, {end}, code {code}; {common.gpu_free_mib()} MiB of the card free"
        finally:
            common.stop_servers()
            p.wait(30)
        log.write(line + "\n")
        print(line, flush=True)
    time.sleep(3)
