"""Accuracy checks against the OpenAI-compatible server: does a mode, knob or engine change the answers?

    python scripts/evals.py                               # GSM8K (all 1,319) and HumanEval (164), reasoning off
    python scripts/evals.py --evals gsm8k --limit 250 --thinking
    python scripts/matrix.py --configs nvfp4:long,nvfp4:fast --evals gsm8k,humaneval --workloads "" --no-prefill

GSM8K: grade-school word problems, graded on the final number ("Answer: <number>", else the last number written).
HumanEval: 164 Python functions, graded by running the dataset's own tests on the function the model wrote, each in a
separate `python -I` process in a temporary folder with a time limit and the file and process calls disabled. The code
is the local model's; nothing is downloaded or run from elsewhere.

Both sets are old and almost certainly in Qwen4's training data, and OpenAI marked HumanEval deprecated (2026-10). Read
the scores as a regression check between this repo's modes, knobs and engines (same weights), not as the model's skill.
The datasets are pinned in config/pins.json ("evals") and cached in %LOCALAPPDATA%\\locallm\\evals (LOCALLM_HOME).
Reasoning off is greedy, so a rerun gives the same answers; reasoning on samples (Qwen's settings), so it varies.
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = os.path.join(HERE, "..", "config", "pins.json")
EVALS = ("gsm8k", "humaneval")
MAX_TOKENS = {"gsm8k": (1024, 16384), "humaneval": (2048, 16384)}  # (reasoning off, on)
GIVE_UP = 5  # consecutive failed requests (e.g. Basalt's RAM guard refusing every one) end the set early
TRACE_EVERY = 25  # problems between samples of free RAM

GSM8K_PROMPT = ("Solve this math word problem. Work it out briefly, then write the final answer on the last line as "
                "\"Answer: <number>\" with no units.\n\n{q}")
HUMANEVAL_PROMPT = ("Complete this Python function. Reply with the whole function (and any imports or helpers it "
                    "needs) in one ```python block, no explanation, no tests.\n\n```python\n{p}```")

# Runs before the model's code in every HumanEval check: no deleting, no processes, no network (after human-eval's own
# reliability_guard). The dataset's tests need none of these.
GUARD = """import builtins, os, shutil, subprocess, socket
for _m, _names in ((os, "kill system putenv remove removedirs rmdir fchdir setuid fork forkpty killpg rename renames "
                       "truncate replace unlink fchmod fchown chmod chown chroot lchown chdir startfile spawnl spawnv "
                       "execv execve popen"),
                   (shutil, "rmtree move chown copy copyfile copytree"),
                   (subprocess, "Popen run call check_call check_output getoutput getstatusoutput"),
                   (socket, "socket create_connection")):
    for _n in _names.split():
        if hasattr(_m, _n):
            setattr(_m, _n, None)
builtins.exit = builtins.quit = None
"""


def home():
    return os.environ.get("LOCALLM_HOME") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "locallm")


def dataset(name):
    """The pinned dataset's rows, downloaded once into LOCALLM_HOME/evals and checked against its SHA-256."""
    pin = json.load(open(PINS, encoding="utf-8"))["evals"][name]
    path = os.path.join(home(), "evals", pin["file"])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with urllib.request.urlopen(pin["url"], timeout=120) as r, open(path + ".part", "wb") as f:
            f.write(r.read())
        os.replace(path + ".part", path)
    blob = open(path, "rb").read()
    got = hashlib.sha256(blob).hexdigest()
    if got != pin["sha256"]:
        raise SystemExit(f"{path}: SHA-256 {got} is not the pinned {pin['sha256']}; delete it to download again")
    if path.endswith(".gz"):
        blob = gzip.decompress(blob)
    return [json.loads(line) for line in blob.decode("utf-8").splitlines() if line.strip()]


def _number(s):
    s = s.replace(",", "").replace("$", "").strip().rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None


def gsm8k_grade(text, gold):
    """True when the answer's final number equals the dataset's (after '####')."""
    want = _number(gold.split("####")[-1])
    tail = re.findall(r"Answer:\s*\**\s*\$?\s*(-?[\d,]*\.?\d+)", text)
    nums = tail or re.findall(r"-?[\d,]*\.?\d+", text)
    got = _number(nums[-1]) if nums else None
    return got is not None and want is not None and abs(got - want) < 1e-6, got


def humaneval_code(text, entry_point):
    """The model's function: the code block that defines entry_point, else the first block, else the whole reply."""
    blocks = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", text, re.S)
    for b in blocks:
        if re.search(rf"def\s+{re.escape(entry_point)}\s*\(", b):
            return b
    return blocks[0] if blocks else text


def humaneval_check(problem, code, timeout=15):
    """Run the dataset's tests on the model's function in a fresh `python -I`. Returns (passed, last error line)."""
    # The prompt first (its imports and helpers; `pass` closes the stub), then the model's function replaces the stub.
    program = (GUARD + "\n" + problem["prompt"] + "    pass\n\n" + code + "\n\n" + problem["test"] +
               f"\n\ncheck({problem['entry_point']})\n")
    with tempfile.TemporaryDirectory(prefix="locallm-he-") as d:
        path = os.path.join(d, "check.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(program)
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH", "TEMP", "TMP") if k in os.environ}
        try:
            p = subprocess.run([sys.executable, "-I", path], cwd=d, env=env, capture_output=True, text=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            return False, f"timed out after {timeout}s"
    err = (p.stderr.strip().splitlines() or [""])[-1][:200]
    return p.returncode == 0, err


def run_eval(name, url, model, thinking, limit=0, timeout=1800, save_dir=None, tag="", log=print):
    """Ask every problem once; return accuracy, speeds and per-problem results."""
    rows = dataset(name)
    if limit:
        rows = rows[:limit]
    mt = MAX_TOKENS[name][thinking]
    items, rs, answers, trace = [], [], [], []
    t0 = time.time()
    fails = 0
    aborted = None
    for i, row in enumerate(rows):
        if i % TRACE_EVERY == 0:
            trace.append([i, round(time.time() - t0, 1), bench.ram_free_mib()["ram_free_mib"]])
        prompt = GSM8K_PROMPT.format(q=row["question"]) if name == "gsm8k" else HUMANEVAL_PROMPT.format(p=row["prompt"])
        try:
            r, text = bench.stream_chat(url, model, prompt, mt, thinking, timeout)
        except Exception as e:  # e.g. the RAM guard: count it wrong, keep going until GIVE_UP in a row
            items.append({"i": i, "ok": False, "error": f"{type(e).__name__}: {e}"[:200]})
            log(f"  {name} {i}: {items[-1]['error']}")
            fails += 1
            if fails >= GIVE_UP:
                aborted = i + 1 - GIVE_UP
                log(f"  {name}: {GIVE_UP} requests in a row failed from problem {aborted}: the set ends here")
                break
            continue
        fails = 0
        if name == "gsm8k":
            ok, got = gsm8k_grade(text, row["answer"])
            item = {"i": i, "ok": ok, "got": got}
        else:
            ok, err = humaneval_check(row, humaneval_code(text, row["entry_point"]))
            item = {"i": i, "id": row["task_id"], "ok": ok, **({"err": err} if not ok else {})}
        item.update({"tokens": r["tokens"], "think": r["reasoning_tokens"], "finish": r["finish"]})
        items.append(item)
        rs.append(r)
        answers.append({"i": i, "ok": ok, "answer": text})
        if (i + 1) % 50 == 0:
            done = sum(x["ok"] for x in items)
            log(f"  {name} {i + 1}/{len(rows)}: {done}/{len(items)} right, {time.time() - t0:.0f}s")
    wall = time.time() - t0
    trace.append([len(items), round(wall, 1), bench.ram_free_mib()["ram_free_mib"]])
    correct = sum(x["ok"] for x in items)
    m = {k: bench.med(rs, k) for k in ("decode_tps", "server_tps", "draft_accept", "ttft_s", "tokens",
                                       "reasoning_tokens", "total_s", "read_tps", "prompt_tokens")}
    out = {"problems": len(rows), "correct": correct, "accuracy": correct / len(rows) if rows else None,
           "hit_max_tokens": sum(x.get("finish") == "length" for x in items),
           "failed_requests": sum("error" in x for x in items),
           "tokens_total": sum(r["tokens"] for r in rs), "wall_s": round(wall, 1),
           "tokens_per_wall_s": sum(r["tokens"] for r in rs) / wall if wall else None,
           "max_tokens": mt, "limit": limit, "aborted_at": aborted, "ram_trace": trace, "median": m, "items": items}
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        with open(os.path.join(save_dir, f"{name}{tag}.jsonl"), "w", encoding="utf-8") as f:
            for a in answers:
                f.write(json.dumps(a, ensure_ascii=False) + "\n")
    log(f"{name:<10} {correct}/{len(rows)} right ({out['accuracy']:.1%}), write {bench.fmt(m['decode_tps'], '.0f')} tok/s "
        f"(median), {out['tokens_total']:,} tokens in {wall:.0f}s ({bench.fmt(out['tokens_per_wall_s'], '.0f')} tok/s "
        f"overall), {out['hit_max_tokens']} hit max_tokens, {out['failed_requests']} failed"
        + (f", ended at problem {aborted}" if aborted is not None else ""))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8090/v1")
    p.add_argument("--model", help="model id (default: first from /v1/models)")
    p.add_argument("--evals", default=",".join(EVALS), help="comma list of: " + ",".join(EVALS))
    p.add_argument("--limit", type=int, default=0, help="first N problems of each set (0: all)")
    p.add_argument("--thinking", action="store_true", help="leave reasoning on")
    p.add_argument("--save-dir", default="bench-out", help="where each answer is written (one .jsonl per set)")
    p.add_argument("--timeout", type=float, default=1800)
    p.add_argument("--json", help="write the results here")
    a = p.parse_args()
    model = a.model or bench.pick_model(a.url, 30)
    bench.wait_ready(a.url, model, 300, a.thinking)
    res = {}
    for name in [e for e in a.evals.split(",") if e]:
        res[name] = run_eval(name, a.url, model, a.thinking, a.limit, a.timeout, a.save_dir,
                             "-think" if a.thinking else "", lambda s: print(s, flush=True))
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"url": a.url, "model": model, "args": vars(a), "results": res}, f, indent=2)
        print(f"wrote {a.json}")


if __name__ == "__main__":
    main()
