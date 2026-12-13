"""Measure output speed, prompt-read speed and time-to-first-token against any OpenAI-compatible server.

Stdlib only. Each workload runs N times and the median is reported. Two numbers per run:
  client tok/s   measured here over HTTP (what your tools actually see)
  server tok/s   the engine's own counter (`timings.predicted_per_second`; Basalt and llama.cpp both send it)

    python scripts/bench.py                          # http://127.0.0.1:8090/v1, 3 runs, short workloads
    python scripts/bench.py --workloads game         # one-shot 3D Snake game, saves the code it wrote
    python scripts/bench.py --thinking               # reasoning on (slower, realistic for agents)
    python scripts/bench.py --prefill 4096,16384     # prompt-read speed at these prompt sizes
    python scripts/bench.py --json results.json

Output tok/s = (completion_tokens - 1) / (time of last token - time of first token). With reasoning on,
completion_tokens includes the reasoning tokens: they are generated at the same speed and you wait for them.
The workloads differ on purpose: speculative decoding (DFlash2 / MTP) accepts far more draft tokens on
structured and repetitive output than on free prose, so one number would mislead.
"""

import argparse
import ast
import json
import os
import random
import re
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

FILLER = "\n".join(
    f"def handler_{i}(request):\n    user = load_user(request.user_id)\n    if user is None:\n        return error(404)\n    return ok(user.to_dict())\n"
    for i in range(24)
)

GAME = (
    "Write a complete, playable 3D Snake game in Python as a single file, using the Ursina engine "
    "(pip install ursina). Requirements: the snake moves step by step on a 20x20 grid board seen by a camera "
    "looking down at an angle; arrow keys and WASD steer; a food cube spawns at a random free cell; the snake "
    "grows when it eats; game over when it hits a wall or itself, with R to restart; the score is shown on "
    "screen; the speed increases gradually. Output only the Python code in one ```python block, no explanation."
)

WORKLOADS = {
    "prose": "Write a detailed, original 600-word essay on why lighthouses were built where they were. No headings.",
    "code": "Write a complete Python module implementing an LRU cache with TTL expiry, thread safety, and type hints, followed by pytest tests covering eviction, expiry and concurrency.",
    "struct": 'Return only JSON: an array of 40 objects for fictional employees, each with keys "id" (int), "name", "email", "department", "title", "start_date" (ISO), "salary" (int), "skills" (array of 3 strings).',
    "edit": "Rewrite the following code so every handler logs the request id with the logging module before loading the user. Output the full rewritten code only.\n\n" + FILLER,
    "game": GAME,
}
SHORT = ["prose", "code", "struct", "edit"]

# Qwen's recommended sampling with reasoning on. Reasoning off stays greedy so runs are comparable.
THINK_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20}
TOKENS_PER_RECORD = 24.4  # measured on Qwen4's tokenizer for the prefill record line below


def stream_chat(base_url, model, prompt, max_tokens, thinking, timeout):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if thinking:
        body.update(THINK_SAMPLING)
    else:
        body["temperature"] = 0.0
        body["reasoning_effort"] = "off"
        body["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    t_first = t_last = None
    chunks = 0
    usage = timings = finish = None
    content = []
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            obj = json.loads(data)
            usage = obj.get("usage") or usage
            timings = obj.get("timings") or timings
            for ch in obj.get("choices") or []:
                finish = ch.get("finish_reason") or finish
                delta = ch.get("delta") or {}
                if delta.get("content"):
                    content.append(delta["content"])
                if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                    now = time.perf_counter()
                    if t_first is None:
                        t_first = now
                    t_last = now
                    chunks += 1
    if t_first is None:
        raise RuntimeError("server returned no tokens")
    usage = usage or {}
    n = usage.get("completion_tokens") or chunks
    decode_s = max(t_last - t_first, 1e-9)
    timings = timings or {}
    drafted = timings.get("draft_n")
    r = {
        "ttft_s": t_first - t0,
        "total_s": t_last - t0,
        "tokens": n,
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "decode_tps": (n - 1) / decode_s if n > 1 else 0.0,
        "e2e_tps": n / (t_last - t0),
        "server_tps": timings.get("predicted_per_second"),
        "server_prompt_tps": timings.get("prompt_per_second"),
        "draft_accept": (timings.get("draft_n_accepted") / drafted) if drafted else None,
        "finish": finish,
    }
    return r, "".join(content)


def check_game(text):
    """Pull the Python out of the answer and check that it at least parses. Does not run it."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    code = max(blocks, key=len) if blocks else text
    try:
        ast.parse(code)
        ok = True
    except SyntaxError:
        ok = False
    return code, {"code_lines": code.count("\n") + 1, "parses": ok, "uses_ursina": "ursina" in code}


def prefill_prompt(target_tokens):
    # A random tag first, so no run can reuse another run's prompt cache.
    n = max(1, int(target_tokens / TOKENS_PER_RECORD))
    doc = " ".join(f"Record {i}: the sensor at station {i % 97} read {i * 7 % 1000} units at hour {i % 24}." for i in range(n))
    return f"Session {random.randrange(1 << 48):x}.\n{doc}\n\nHow many records are there? Answer with a number."


def pick_model(base_url, timeout):
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/models", timeout=timeout) as r:
            data = json.load(r).get("data") or []
            return data[0]["id"] if data else "default"
    except (urllib.error.URLError, KeyError, ValueError):
        return "default"


def wait_ready(base_url, model, timeout, thinking=False):
    """Warm-up request; also blocks until a server that is still loading answers."""
    deadline = time.time() + timeout
    while True:
        try:
            return stream_chat(base_url, model, "Say hi.", 16, thinking, timeout)
        except (urllib.error.URLError, ConnectionError, RuntimeError):
            if time.time() > deadline:
                raise
            time.sleep(3)


def med(runs, k):
    vals = [r[k] for r in runs if r.get(k) is not None]
    return statistics.median(vals) if vals else None


def fmt(v, spec=".1f"):
    return "-" if v is None else format(v, spec)


class GpuSampler:
    """Samples nvidia-smi every 250 ms while a workload runs: is the GPU actually busy, and how hard?"""

    FIELDS = ("util", "mem_mib", "power_w", "sm_mhz", "temp_c")

    def __init__(self, gpu=0):
        self.gpu = gpu
        self.rows = []
        self.proc = None

    def __enter__(self):
        try:
            self.proc = subprocess.Popen(
                ["nvidia-smi", "-i", str(self.gpu), "--query-gpu=utilization.gpu,memory.used,power.draw,clocks.sm,temperature.gpu",
                 "--format=csv,noheader,nounits", "-lms", "250"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            threading.Thread(target=self._read, daemon=True).start()
        except OSError:
            self.proc = None
        return self

    def _read(self):
        for line in self.proc.stdout:
            try:
                self.rows.append([float(x) for x in line.split(",")])
            except ValueError:
                pass

    def __exit__(self, *exc):
        if self.proc:
            self.proc.terminate()

    def summary(self):
        if not self.rows:
            return None
        cols = list(zip(*self.rows))
        avg = lambda i: round(statistics.mean(cols[i]), 1)
        return {"samples": len(self.rows), "util_avg": avg(0), "util_p90": sorted(cols[0])[int(0.9 * (len(cols[0]) - 1))],
                "mem_max_mib": max(cols[1]), "power_avg_w": avg(2), "power_max_w": max(cols[2]),
                "sm_mhz_avg": avg(3), "temp_max_c": max(cols[4])}


def run_suite(url, model, workloads, runs, max_tokens, game_max_tokens, thinking, prefill, timeout, save_dir=None, tag="", log=print):
    """Run the workloads (and prefill sizes) and return {name: {"runs": [...], "median": {...}}}."""
    out = {}
    log(f"{'workload':<10} {'client tok/s':>12} {'server tok/s':>12} {'accept':>7} {'TTFT s':>7} {'tokens':>7} {'think':>6}  "
        f"{'GPU%':>4} {'W':>4} {'VRAM':>6}  notes")
    for name in workloads:
        mt = game_max_tokens if name == "game" else max_tokens
        rs = []
        with GpuSampler() as gpu:
            for i in range(runs):
                r, text = stream_chat(url, model, WORKLOADS[name], mt, thinking, timeout)
                if name == "game":
                    code, info = check_game(text)
                    r.update(info)
                    if save_dir:
                        os.makedirs(save_dir, exist_ok=True)
                        path = os.path.join(save_dir, f"snake3d{tag}-run{i + 1}.py")
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(code)
                        r["saved"] = path
                rs.append(r)
        m = {k: med(rs, k) for k in ("decode_tps", "server_tps", "draft_accept", "ttft_s", "tokens", "reasoning_tokens", "total_s", "e2e_tps")}
        m["gpu"] = g = gpu.summary() or {}
        note = ""
        if name == "game":
            m["parses"] = sum(r["parses"] for r in rs)
            m["code_lines"] = med(rs, "code_lines")
            note = f"{m['parses']}/{len(rs)} parse, ~{int(m['code_lines'])} lines, {m['total_s']:.0f}s total"
        stopped = sum(r["finish"] == "length" for r in rs)
        if stopped:
            note += f" {stopped}/{len(rs)} hit max_tokens"
        out[name] = {"runs": rs, "median": m}
        log(f"{name:<10} {fmt(m['decode_tps']):>12} {fmt(m['server_tps']):>12} {fmt(m['draft_accept'], '.0%'):>7} "
            f"{fmt(m['ttft_s'], '.2f'):>7} {int(m['tokens']):>7} {fmt(m['reasoning_tokens'], '.0f'):>6}  "
            f"{fmt(g.get('util_avg'), '.0f'):>4} {fmt(g.get('power_avg_w'), '.0f'):>4} {fmt(g.get('mem_max_mib'), '.0f'):>6}  {note}")

    if prefill:
        # The first long prompt after start-up pays one-off costs (measured: 4K took 17.5 s cold, 0.9 s warm).
        stream_chat(url, model, prefill_prompt(min(prefill)), 2, False, timeout)
    for size in prefill:
        name = f"prefill_{size // 1024}k"
        rs = []
        gpu = GpuSampler()
        try:
            with gpu:
                for _ in range(runs):
                    r, _ = stream_chat(url, model, prefill_prompt(size), 2, False, timeout)
                    r["prefill_tps"] = r["prompt_tokens"] / r["ttft_s"] if r["prompt_tokens"] else None
                    rs.append(r)
        except (RuntimeError, urllib.error.URLError, ConnectionError) as e:
            # e.g. Basalt's low-RAM guard stops a 250K prompt; keep the sizes that worked.
            out[name] = {"runs": rs, "error": f"{type(e).__name__}: {e}"}
            log(f"{name:<10} failed after {len(rs)} run(s): {e}")
            if not rs:
                continue
        m = {k: med(rs, k) for k in ("prefill_tps", "server_prompt_tps", "ttft_s", "prompt_tokens")}
        m["gpu"] = g = gpu.summary() or {}
        out[name] = {**out.get(name, {}), "runs": rs, "median": m}
        log(f"{name:<10} {fmt(m['prefill_tps'], ',.0f'):>12} {fmt(m['server_prompt_tps'], ',.0f'):>12} {'':>7} "
            f"{fmt(m['ttft_s'], '.2f'):>7} {int(m['prompt_tokens'] or 0):>7} {'':>6}  "
            f"{fmt(g.get('util_avg'), '.0f'):>4} {fmt(g.get('power_avg_w'), '.0f'):>4} {fmt(g.get('mem_max_mib'), '.0f'):>6}  prompt tok/s")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8090/v1")
    p.add_argument("--model", help="model id (default: first from /v1/models)")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--max-tokens", type=int, default=768)
    p.add_argument("--game-max-tokens", type=int, default=None, help="default 16384, or 28000 with --thinking")
    p.add_argument("--workloads", default=",".join(SHORT), help="comma list of: " + ",".join(WORKLOADS))
    p.add_argument("--prefill", default="", help="comma list of prompt sizes in tokens, e.g. 4096,16384,32000")
    p.add_argument("--thinking", action="store_true", help="leave reasoning on")
    p.add_argument("--save-dir", default="bench-out", help="where the game's code is written")
    p.add_argument("--timeout", type=float, default=1800)
    p.add_argument("--json", help="write raw results here")
    a = p.parse_args()

    model = a.model or pick_model(a.url, 30)
    gmt = a.game_max_tokens or (28000 if a.thinking else 16384)
    workloads = [w for w in a.workloads.split(",") if w]
    prefill = [int(s) for s in a.prefill.split(",") if s]
    print(f"server {a.url}  model {model}  runs {a.runs}  max_tokens {a.max_tokens} (game {gmt})  thinking {a.thinking}")
    print("warming up...", flush=True)
    try:
        wait_ready(a.url, model, 300)
    except (urllib.error.URLError, ConnectionError) as e:
        sys.exit(f"cannot reach {a.url}: {e}. Is scripts/serve.ps1 running?")
    results = run_suite(a.url, model, workloads, a.runs, a.max_tokens, gmt, a.thinking, prefill, a.timeout,
                        a.save_dir, "-think" if a.thinking else "", lambda s: print(s, flush=True))
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"url": a.url, "model": model, "args": vars(a), "results": results}, f, indent=2)
        print(f"\nwrote {a.json}")


if __name__ == "__main__":
    main()
