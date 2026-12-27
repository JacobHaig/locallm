"""What reaches Inkling's template when a server is started with THINK=off: the effort line of the rendered prompt, for a request that says nothing and
for one that asks for "none"; then how long it thinks, three answers each. With --quiet-request only the first kind (the two were the same on 2026-12-26 15:41).

  python docs/benchmarks/2026-12-26-all-models/effort_check.py "--reasoning off --reasoning-effort none" "--reasoning-effort none" ...
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import common  # noqa: E402

ASK = "Write a Python function that returns the longest palindromic substring of a string in O(n), with a short explanation."


def post(path, **more):
    body = json.dumps({"model": "x", "messages": [{"role": "user", "content": ASK}], **more}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8090" + path, body, {"Content-Type": "application/json"}), timeout=120))


REQUESTS = [("says nothing", {}), ('asks for "none"', {"reasoning_effort": "none"})]
if "--quiet-request" in sys.argv:
    sys.argv.remove("--quiet-request")
    REQUESTS = REQUESTS[:1]

for flags in sys.argv[1:]:
    with open(os.path.join(HERE, "effort-check.log"), "a", encoding="utf-8") as log:
        p = subprocess.Popen([sys.executable, "-u", "scripts/serve.py", "--stack", "llamacpp", "--model", "inkling2-mini-ora-2.6", "--mode", "fast", "--runtime", "llamacpp-b13721",
                              f"--engine-args=-c 65536 -fitt 512 --moe-cache-mib 0 {flags}"], cwd=common.REPO, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(60):
                try:
                    post("/apply-template")
                    break
                except OSError:
                    time.sleep(1)
            for name, more in REQUESTS:
                effort = re.findall(r"effort level: ?([\d.]+)", post("/apply-template", **more)["prompt"])
                n = []
                for _ in range(3):
                    r = post("/v1/chat/completions", max_tokens=4000, **more)
                    message = r["choices"][0]["message"]
                    n.append((r["usage"]["completion_tokens"], len(message.get("content") or "")))
                    with open(os.path.join(HERE, "effort-check-answers.jsonl"), "a", encoding="utf-8") as f:
                        f.write(json.dumps({"flags": flags, "request": name, "tokens": n[-1][0], "finish": r["choices"][0]["finish_reason"],
                                            "thinking": message.get("reasoning_content") or "", "answer": message.get("content") or ""}) + "\n")
                line = f"{flags or '(no flags)':<44} request {name:<16} effort in the prompt {effort}; tokens, answer characters: {n}"
                log.write(line + "\n")
                print(line, flush=True)
        finally:
            common.stop_servers()
            p.wait(30)
    time.sleep(2)
