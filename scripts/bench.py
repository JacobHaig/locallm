"""Measure output speed, prompt-read speed and time-to-first-token against any OpenAI-compatible server.

Stdlib only. Each workload runs N times and the median is reported. Two numbers per run:
  client tok/s   measured here over HTTP (what your tools actually see)
  server tok/s   the engine's own counter (`timings.predicted_per_second`; Basalt and llama.cpp both send it)

    python scripts/bench.py                          # http://127.0.0.1:8090/v1, 3 runs, short workloads
    python scripts/bench.py --workloads game         # one-shot 3D Snake game, saves the code it wrote
    python scripts/bench.py --thinking               # reasoning on (slower, realistic for agents)
    python scripts/bench.py --prefill 4096,16384     # prompt-read speed at these prompt sizes
    python scripts/bench.py --longctx 131072         # read a long prompt, then copy out 60 records from it
    python scripts/bench.py --json results.json

Output tok/s = (completion_tokens - 1) / (time of last token - time of first token). With reasoning on,
completion_tokens includes the reasoning tokens: they are generated at the same speed and you wait for them.
The workloads differ on purpose: speculative decoding (DFlash2 / MTP) accepts far more draft tokens on
structured and repetitive output than on free prose, so one number would mislead.
"""

import argparse
import ast
import hashlib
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

import common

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
    "agent": None,  # built per run by agent_prompt(): a ~24K-token codebase, then a feature to write
}
# Whole programs to write, the same prompt for every model (the user, 2026-12-25). "bugfix" gives a file with faults to repair.
SHOP = '''import json


class Cart:
    def __init__(self, items=[]):
        self.items = items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal - discount_percent / 100
        return round(discounted * tax_rate, 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"], reverse=True)[:n - 1]

    def save(self, path):
        f = open(path, "w")
        f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            return cls(json.load(open(path)))
        except:
            return cls()


def merge(a, b):
    merged = a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged
'''
BUILDS = {  # name: (file type of the answer, prompt)
    "tetris": ("html", "Write a complete, playable Tetris game as a single HTML file with inline CSS and JavaScript and no libraries. Requirements: a 10x20 board on a "
               "canvas; all seven pieces from a shuffled bag; left, right, soft drop, hard drop and rotation both ways with wall kicks; a ghost piece; hold; a preview of "
               "the next three pieces; line clears, levels that speed up, and a score; pause with P and restart with R. Output only the file in one ```html block, no explanation."),
    "kanban": ("html", "Write a complete kanban board as a single HTML file with inline CSS and JavaScript and no libraries. Requirements: columns To do, Doing and Done; add, edit "
               "and delete cards with a title, a description, a priority and a due date; drag and drop between columns and within one; a text filter and a priority filter; a card "
               "count per column; overdue cards marked; everything kept in localStorage; usable with the keyboard. Output only the file in one ```html block, no explanation."),
    "api": ("py", "Write a complete REST API for a library in Python as a single file, using only the standard library (http.server and sqlite3). Requirements: books, members and loans; "
            "create, read, update, delete and list with paging and a search on title and author; borrow and return with a limit of three open loans a member and a due date; input checks "
            "with JSON error answers and correct status codes; type hints; and unittest tests in the same file that start the server on a free port and cover every endpoint. Output only the "
            "Python code in one ```python block, no explanation."),
    "bugfix": ("py", "This Python module has several bugs. Find and fix all of them without changing its public interface, then add unittest tests that would have caught each one. List the bugs in one "
               "line each, then output the full corrected module with the tests in one ```python block.\n\n" + SHOP),
}
WORKLOADS.update({name: prompt for name, (_, prompt) in BUILDS.items()})
SHORT = ["prose", "code", "struct", "edit"]
ALL = SHORT + ["game", "agent"]

# Qwen's recommended sampling with reasoning on. Reasoning off stays greedy so runs are comparable.
THINK_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20}
TOKENS_PER_RECORD = 24.4  # measured on Qwen4's tokenizer for the prefill record line below
TOKENS_PER_MODULE = 668  # measured on Qwen4's tokenizer: 46 modules + task = 30,904 tokens
MAX_TOKENS = {"game": (16384, 28000), "agent": (6144, 24000), **dict.fromkeys(BUILDS, (16384, 28000))}  # (reasoning off, on); other workloads use --max-tokens
thinking_fields = {}  # sent with every request that thinks: a server whose thinking limit comes with the request (Fermion); matrix.py --thinking-fields
lowest_effort = "none"  # what "reasoning off" asks for; matrix.py sets it for a model whose template has no "none"
LONGCTX_PICKS = (0.1, 0.5, 0.9)  # where in the document the records to copy out start
LONGCTX_RUN = 20  # records copied from each place: 60 lines, ~1,500 tokens
LONGCTX_MAX_TOKENS = 3072

ENTITIES = ["Customer", "Order", "Invoice", "Product", "Supplier", "Shipment", "Warehouse", "Payment", "Refund",
            "Coupon", "Review", "Category", "Employee", "Ticket", "Subscription", "Address", "Cart", "Return",
            "Batch", "Carrier", "Region", "PriceList", "Discount", "Contract", "Vendor", "Budget", "Account", "Lead"]
FIELDS = [("name", "str", '""'), ("status", "str", '"active"'), ("amount_cents", "int", "0"), ("region", "str", '"eu"'),
          ("created_at", "float", "0.0"), ("priority", "int", "3"), ("owner_id", "int", "0"), ("notes", "str", '""'),
          ("currency", "str", '"EUR"'), ("quantity", "int", "1"), ("archived", "bool", "False"), ("score", "float", "0.0")]


# Output tokens a prompt-read test asks for: read tok/s is prompt tokens / time to the first streamed token, so a few more
# change nothing, but Muse Glimmer spent 2 on tokens the server doesn't stream (2026-12-21: "tg=2 ... end=length", no
# content), leaving no first token to time.
PREFILL_MAX_TOKENS = 8


def cpu_pct(cpu_s, wall_s):
    """CPU seconds over a stretch of time as % of all cores; None when it was too short for Windows' 16 ms steps."""
    return round(100 * cpu_s / (wall_s * os.cpu_count()), 1) if wall_s > 0.5 else None


def stream_chat(base_url, model, prompt, max_tokens, thinking, timeout, thoughts=None):
    """One request: its timings, the CPU this repo's server used while it read and while it wrote (% of all cores), and the answer.
    `thoughts`, a list, collects the thinking text."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if thinking:
        body.update(THINK_SAMPLING, **thinking_fields)
    else:
        body["temperature"] = 0.0
        # "none", not "off": llama.cpp hands a template only the levels it lists, and Inkling's lists "none" (effort 0; it still
        # thinks a little, by its card). "off" left it at its default effort of 0.9 (BIBLE B-388). Muse's GGUF lists nothing below "low".
        body["reasoning_effort"] = lowest_effort
        body["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    pids = common.server_pids()
    cpu0 = cpu_first = common.process_use(pids)[1]
    t0 = time.perf_counter()
    t_first = t_last = None
    chunks = 0
    usage = timings = finish = None
    content, last = [], ""
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:  # keep the server's reason (a RAM guard's 503, a context overflow's 400)
        raise RuntimeError(f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}") from None
    with resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            obj, last = json.loads(data), data
            if obj.get("error"):  # an error sent inside the stream (FLYX, llama.cpp): keep the server's own words
                raise RuntimeError(f"server error: {str(obj['error'])[:300]}")
            usage = obj.get("usage") or usage
            timings = obj.get("timings") or timings
            for ch in obj.get("choices") or []:
                finish = ch.get("finish_reason") or finish
                delta = ch.get("delta") or {}
                if delta.get("content"):
                    content.append(delta["content"])
                thought = delta.get("reasoning_content") or delta.get("reasoning")
                if thought and thoughts is not None:
                    thoughts.append(thought)
                if delta.get("content") or thought:
                    now = time.perf_counter()
                    if t_first is None:
                        t_first, cpu_first = now, common.process_use(pids)[1]
                    t_last = now
                    chunks += 1
    t_end, cpu_end = time.perf_counter(), common.process_use(pids)[1]
    if t_first is None:
        raise RuntimeError(f"server returned no tokens (finish {finish}; last event {last[:200]})")
    usage = usage or {}
    n = usage.get("completion_tokens") or chunks
    # A server can go on generating tokens that carry no text (llama.cpp with Inkling, 2026-12-23: ~700 s of them up to the cap).
    # They count in `tokens`, so their time counts too.
    silent_s = t_end - t_last
    if silent_s > max(1.0, 0.1 * (t_last - t0)):
        t_last = t_end
    else:
        silent_s = 0.0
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
        "read_tps": (usage.get("prompt_tokens") or 0) / (t_first - t0) if usage.get("prompt_tokens") else None,
        "answer_tps": (n - ((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)) / (t_last - t0),
        "server_tps": timings.get("predicted_per_second"),
        "server_prompt_tps": timings.get("prompt_per_second"),
        "draft_accept": (timings.get("draft_n_accepted") / drafted) if drafted else None,
        "finish": finish,
        "cpu_read_pct": cpu_pct(cpu_first - cpu0, t_first - t0) if pids else None,
        "cpu_write_pct": cpu_pct(cpu_end - cpu_first, t_end - t_first) if pids else None,
    }
    if silent_s:
        r["silent_s"] = silent_s
    return r, "".join(content)


def count_thinking(base_url, r, thoughts):
    """The thinking tokens of an answer whose server doesn't report them (llama.cpp): its own tokenizer counts the thinking text."""
    if not thoughts or r["reasoning_tokens"] is not None:
        return
    req = urllib.request.Request(base_url.rstrip("/").removesuffix("/v1") + "/tokenize", data=json.dumps({"content": "".join(thoughts)}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            r["reasoning_tokens"] = len(json.load(resp)["tokens"])
    except (OSError, ValueError, KeyError, TypeError):  # an engine without that route: the number stays unknown
        return
    r["answer_tps"] = max(0, r["tokens"] - r["reasoning_tokens"]) / r["total_s"]


def _module(i):
    """One module of a fake but realistic service codebase: a dataclass, a repository, a service."""
    e = ENTITIES[i % len(ENTITIES)] + ("" if i < len(ENTITIES) else str(i // len(ENTITIES)))
    low = e.lower()
    fs = [FIELDS[(i * 5 + k * 7) % len(FIELDS)] for k in range(4)]
    fs = list(dict.fromkeys(fs))
    fields = "\n".join(f"    {n}: {t} = {d}" for n, t, d in fs)
    checks = "\n".join(f'        if not isinstance(item.{n}, {t}):\n            raise ValidationError("{low}.{n} must be {t}")' for n, t, _ in fs)
    return f'''
# ---- file: app/{low}s.py ----
from dataclasses import dataclass, field, asdict
from app.core import Repository, ValidationError, NotFound, EventBus, clock


@dataclass
class {e}:
    id: int
{fields}
    tags: list[str] = field(default_factory=list)


class {e}Repository(Repository):
    table = "{low}s"

    def get(self, item_id: int) -> {e}:
        row = self.db.fetch_one(f"SELECT * FROM {{self.table}} WHERE id = ?", (item_id,))
        if row is None:
            raise NotFound(f"{low} {{item_id}}")
        return {e}(**row)

    def list(self, limit: int = 100, offset: int = 0) -> list[{e}]:
        rows = self.db.fetch_all(f"SELECT * FROM {{self.table}} ORDER BY id LIMIT ? OFFSET ?", (limit, offset))
        return [{e}(**r) for r in rows]

    def save(self, item: {e}) -> {e}:
        self.db.upsert(self.table, asdict(item))
        return item

    def delete(self, item_id: int) -> None:
        self.db.execute(f"DELETE FROM {{self.table}} WHERE id = ?", (item_id,))


class {e}Service:
    def __init__(self, repo: {e}Repository, bus: EventBus):
        self.repo = repo
        self.bus = bus

    def validate(self, item: {e}) -> None:
{checks}

    def create(self, item: {e}) -> {e}:
        self.validate(item)
        saved = self.repo.save(item)
        self.bus.publish("{low}.created", {{"id": saved.id, "at": clock()}})
        return saved

    def update(self, item_id: int, **changes) -> {e}:
        item = self.repo.get(item_id)
        for key, value in changes.items():
            if not hasattr(item, key):
                raise ValidationError(f"unknown field {{key}}")
            setattr(item, key, value)
        self.validate(item)
        self.bus.publish("{low}.updated", {{"id": item_id, "fields": sorted(changes), "at": clock()}})
        return self.repo.save(item)

    def remove(self, item_id: int) -> None:
        self.repo.get(item_id)
        self.repo.delete(item_id)
        self.bus.publish("{low}.deleted", {{"id": item_id, "at": clock()}})
'''


def agent_prompt(target_tokens=24000):
    """A coding-agent request: read a codebase, then write a new feature against it. Measures read and write in one go."""
    n = max(2, int(target_tokens / TOKENS_PER_MODULE))
    code = "".join(_module(i) for i in range(n))
    a, b, c = (ENTITIES[i % len(ENTITIES)] for i in (1, 2, 4))
    return (f"Session {random.randrange(1 << 48):x}. You are working in this repository:\n{code}\n\n"
            f"Task: add a new module app/audit.py. It defines an AuditEntry dataclass (id, entity, entity_id, action, "
            f"fields, at), an AuditRepository in the same style as the repositories above, and an AuditService that "
            f"subscribes to the EventBus events of {a}Service, {b}Service and {c}Service and records an AuditEntry for "
            f"every created/updated/deleted event, with a query method history(entity, entity_id). Then write pytest "
            f"tests for it using in-memory fakes for the database and the bus. Output only the code: app/audit.py "
            f"first, then tests/test_audit.py, each in its own ```python block.")


def check_game(text):
    """Pull the Python out of the answer and check that it at least parses. Does not run it."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    code = max(blocks, key=len) if blocks else text
    return code, {"code_lines": code.count("\n") + 1, "parses": _parses(code), "uses_ursina": "ursina" in code}


def check_build(name, text):
    """The file a BUILDS answer holds and whether it is whole: Python that parses, or HTML with a script that reaches </html>. Runs nothing."""
    kind = BUILDS[name][0]
    blocks = re.findall(r"```(?:html|python|py)?\s*\n(.*?)```", text, re.S)
    code = max(blocks, key=len) if blocks else text
    whole = _parses(code) if kind == "py" else "<script" in code and "</html>" in code.lower()
    return code, {"code_lines": code.count("\n") + 1, "parses": whole}


def prefill_prompt(target_tokens):
    # A random tag first, so no run can reuse another run's prompt cache.
    n = max(1, int(target_tokens / TOKENS_PER_RECORD))
    doc = " ".join(f"Record {i}: the sensor at station {i % 97} read {i * 7 % 1000} units at hour {i % 24}." for i in range(n))
    return f"Session {random.randrange(1 << 48):x}.\n{doc}\n\nHow many records are there? Answer with a number."


def longctx_record(seed, i):
    """Record i of the long-context document for a seed (the prompt's first line, "Session <seed in hex>.")."""
    h = int.from_bytes(hashlib.blake2b(f"{seed}:{i}".encode(), digest_size=8).digest(), "little")
    return f"Record {i}: the sensor at station {h % 97} read {h // 97 % 1000} units at hour {h // 97000 % 24}."


def longctx_prompt(target_tokens):
    """Writing with a long context, and recall from it. The prefill document's record lines, but the values come from
    a hash with a fresh seed, so the model can't work them out: it has to copy them. Then it is asked to copy out 20
    records from 10%, 50% and 90% of the way through. Returns (prompt, the 60 lines it should write)."""
    seed = random.randrange(1 << 48)
    n = max(10 * LONGCTX_RUN, int(target_tokens / TOKENS_PER_RECORD))
    rec = lambda i: longctx_record(seed, i)
    doc = " ".join(rec(i) for i in range(n))
    starts = [int(n * f) for f in LONGCTX_PICKS]
    spans = ", ".join(f"{a} to {a + LONGCTX_RUN - 1}" for a in starts)
    ask = (f"Copy out records {spans} exactly as they appear above, one record per line, in that order. "
           "Write nothing else.")
    return f"Session {seed:x}.\n{doc}\n\n{ask}", [rec(i) for a in starts for i in range(a, a + LONGCTX_RUN)]


def longctx_recall(text, want):
    """Share of the wanted records that appear word for word in the answer: overall, and for each place in the
    document (10%, 50%, 90%). The answer is split at each "Record N:", so records run together on one line count."""
    norm = lambda ln: ln.strip().rstrip(".").strip()  # a copy that drops the full stop still counts
    got = {norm(r) for r in re.findall(r"Record \d+:.*?(?=\s*Record \d+:|$)", text, re.M)}
    hits = [norm(w) in got for w in want]
    places = [sum(hits[i:i + LONGCTX_RUN]) / LONGCTX_RUN for i in range(0, len(hits), LONGCTX_RUN)]
    return sum(hits) / len(hits), places


def pick_model(base_url, timeout):
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/models", timeout=timeout) as r:
            data = json.load(r).get("data") or []
            return data[0]["id"] if data else "default"
    except (urllib.error.URLError, KeyError, ValueError):
        return "default"


def wait_ready(base_url, model, timeout, thinking=False, alive=None):
    """Warm-up request; also blocks until a server that is still loading answers (or `alive()` says it has exited)."""
    deadline = time.time() + timeout
    while True:
        try:
            return stream_chat(base_url, model, "Say hi.", 16, thinking, timeout)
        except (urllib.error.URLError, ConnectionError, RuntimeError):
            if alive and not alive():
                raise RuntimeError("the server exited before it answered")
            if time.time() > deadline:
                raise
            time.sleep(3)


def med(runs, k):
    vals = [r[k] for r in runs if r.get(k) is not None]
    return statistics.median(vals) if vals else None


def fmt(v, spec=".1f"):
    return "-" if v is None else format(v, spec)


def averages(results):
    """The overall speed of one config and reasoning mode: the plain mean, over the six tasks (prose, code, JSON, edit,
    game, agent), of each task's median write tok/s and total tok/s (output tokens / the whole request, reading
    included). None when a task is missing or failed, so averages over different task sets never sit side by side."""
    meds = [(results.get(w) or {}).get("median") or {} for w in ALL]
    write, total = [m.get("decode_tps") for m in meds], [m.get("e2e_tps") for m in meds]
    return {"write": statistics.mean(write) if None not in write else None,
            "total": statistics.mean(total) if None not in total else None,
            "tasks": sum(v is not None for v in write)}


def ram_free_mib():
    """Available RAM and free commit."""
    m = common.memory_gib()
    return {"ram_free_mib": int(m["avail"] * 1024), "commit_free_mib": int(m["commit_free"] * 1024), **kernel_pools_mib(),
            "pagefile_used_mib": common.pagefile_used_mib()}


def kernel_pools_mib():
    """Windows' kernel paged and nonpaged pools (GetPerformanceInfo). They count against available RAM; on
    2026-12-14 they had grown to 5.4 and 1.8 GB over a night of server starts, so every session records them."""
    try:
        import ctypes

        class PERFINFO(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in (
                "commit_total", "commit_limit", "commit_peak", "phys_total", "phys_avail", "system_cache",
                "kernel_total", "kernel_paged", "kernel_nonpaged", "page_size")] + [
                (n, ctypes.c_ulong) for n in ("handles", "processes", "threads")]
        pi = PERFINFO()
        pi.cb = ctypes.sizeof(pi)
        if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(pi), pi.cb):
            return {}
        return {"kernel_paged_mib": pi.kernel_paged * pi.page_size // 2**20,
                "kernel_nonpaged_mib": pi.kernel_nonpaged * pi.page_size // 2**20}
    except (AttributeError, OSError):
        return {}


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


def _parses(code):
    """Whether this is a Python program: it parses and holds a statement. An answer that was all thinking leaves no code, which parses too."""
    try:
        return bool(ast.parse(code).body)
    except SyntaxError:
        return False


def run_suite(url, model, workloads, runs, max_tokens, game_max_tokens, thinking, prefill, timeout, save_dir=None, tag="",
              log=print, agent_context=24000, longctx=()):
    """Run the workloads (and prefill sizes) and return {name: {"runs": [...], "median": {...}}}."""
    out = {}
    log(f"{'workload':<10} {'client tok/s':>12} {'server tok/s':>12} {'accept':>7} {'TTFT s':>7} {'tokens':>7} {'think':>6}  "
        f"{'GPU%':>4} {'W':>4} {'VRAM':>6}  notes")
    for name in workloads:
        mt = game_max_tokens if name == "game" else MAX_TOKENS[name][thinking] if name in MAX_TOKENS else max_tokens
        rs, errors = [], []
        ram0 = ram_free_mib()["ram_free_mib"]
        with GpuSampler() as gpu:
            for i in range(runs):
                prompt = agent_prompt(agent_context) if name == "agent" else WORKLOADS[name]
                try:
                    thoughts = []
                    r, text = stream_chat(url, model, prompt, mt, thinking, timeout, thoughts)
                    count_thinking(url, r, thoughts)
                except Exception as e:  # e.g. Basalt's RAM guard stopped it: keep the runs done and the other workloads
                    errors.append(f"run {i + 1}: {type(e).__name__}: {e}")
                    log(f"{name:<10} {errors[-1]}")
                    break
                if name == "agent":
                    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
                    r["code_blocks"] = len(blocks)
                    r["parses"] = bool(blocks) and all(_parses(b) for b in blocks)
                if name == "game":
                    code, info = check_game(text)
                    r.update(info)
                    if save_dir:
                        os.makedirs(save_dir, exist_ok=True)
                        path = os.path.join(save_dir, f"snake3d{tag}-run{i + 1}.py")
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(code)
                        r["saved"] = path
                        if thoughts:  # to read why some games think up to the limit (BIBLE B-362)
                            with open(path[:-3] + "-thinking.txt", "w", encoding="utf-8") as f:
                                f.write("".join(thoughts))
                if name in BUILDS:
                    code, info = check_build(name, text)
                    r.update(info)
                    if save_dir:
                        os.makedirs(save_dir, exist_ok=True)
                        with open(os.path.join(save_dir, f"{name}{tag}-run{i + 1}.{BUILDS[name][0]}"), "w", encoding="utf-8") as f:
                            f.write(code)
                if name == "game" or name in BUILDS:  # a model cut off by a thinking limit may think on in its answer (MiniCPM5, 2026-12-26)
                    r["beside_code_chars"] = len(text) - len(code)
                    if save_dir and r["beside_code_chars"] > 2000:
                        with open(os.path.join(save_dir, f"{name}{tag}-run{i + 1}-answer.txt"), "w", encoding="utf-8") as f:
                            f.write(text)
                rs.append(r)
        if not rs:
            log(f"{name:<10} no run finished: left out")
            continue
        m = {k: med(rs, k) for k in ("decode_tps", "server_tps", "draft_accept", "ttft_s", "tokens", "reasoning_tokens",
                                     "total_s", "e2e_tps", "answer_tps", "read_tps", "prompt_tokens", "server_prompt_tps",
                                     "cpu_read_pct", "cpu_write_pct")}
        m["gpu"] = g = gpu.summary() or {}
        m["ram_free_mib"] = [ram0, ram_free_mib()["ram_free_mib"]]  # at start and end: other programs move it
        note = ""
        if name == "game" or name in BUILDS:
            m["parses"] = sum(r["parses"] for r in rs)
            m["code_lines"] = med(rs, "code_lines")
            note = f"{m['parses']}/{len(rs)} parse, ~{int(m['code_lines'])} lines, {m['total_s']:.0f}s total"
        if name == "agent":
            m["parses"] = sum(r["parses"] for r in rs)
            note = (f"read {int(m['prompt_tokens'] or 0):,} tok at {fmt(m['read_tps'], ',.0f')} tok/s, "
                    f"{m['parses']}/{len(rs)} parse, {m['total_s']:.0f}s total")
        stopped = sum(r["finish"] == "length" for r in rs)
        if stopped:
            note += f" {stopped}/{len(rs)} hit max_tokens"
        out[name] = {"runs": rs, "median": m}
        if errors:
            out[name]["errors"] = errors
            note += f" ({len(errors)} failed, {len(rs)} kept)"
        log(f"{name:<10} {fmt(m['decode_tps']):>12} {fmt(m['server_tps']):>12} {fmt(m['draft_accept'], '.0%'):>7} "
            f"{fmt(m['ttft_s'], '.2f'):>7} {int(m['tokens']):>7} {fmt(m['reasoning_tokens'], '.0f'):>6}  "
            f"{fmt(g.get('util_avg'), '.0f'):>4} {fmt(g.get('power_avg_w'), '.0f'):>4} {fmt(g.get('mem_max_mib'), '.0f'):>6}  {note}")

    if prefill:
        # The first long prompt after start-up pays one-off costs (measured: 4K took 17.5 s cold, 0.9 s warm).
        stream_chat(url, model, prefill_prompt(min(prefill)), PREFILL_MAX_TOKENS, False, timeout)
    for size in prefill:
        name = f"prefill_{size // 1024}k"
        rs = []
        gpu = GpuSampler()
        try:
            with gpu:
                for _ in range(runs):
                    r, _ = stream_chat(url, model, prefill_prompt(size), PREFILL_MAX_TOKENS, False, timeout)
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

    if longctx and not prefill:
        stream_chat(url, model, prefill_prompt(4096), PREFILL_MAX_TOKENS, False, timeout)  # the same one-off warm-up as above
    for size in longctx:
        # Reasoning off: one long prompt read, then ~1,500 tokens copied out of it (write speed with the context full,
        # and how much of it the model recalls word for word).
        name = f"longctx_{size // 1024}k"
        rs = []
        gpu = GpuSampler()
        try:
            with gpu:
                for i in range(runs):
                    prompt, want = longctx_prompt(size)
                    r, text = stream_chat(url, model, prompt, LONGCTX_MAX_TOKENS, False, timeout)
                    r["recall"], r["recall_places"] = longctx_recall(text, want)
                    rs.append(r)
                    if save_dir:  # the answer beside what it should have been, to see how a miss went wrong
                        os.makedirs(save_dir, exist_ok=True)
                        with open(os.path.join(save_dir, f"{name}{tag}-run{i + 1}.txt"), "w", encoding="utf-8") as f:
                            f.write(f"# {prompt.split(chr(10), 1)[0]} {r['prompt_tokens']} prompt tokens, recall {r['recall']:.0%} "
                                    f"(10% / 50% / 90%: {' / '.join(f'{x:.0%}' for x in r['recall_places'])})\n"
                                    "# expected\n" + "\n".join(want) + "\n# answer\n" + text + "\n")
        except (RuntimeError, urllib.error.URLError, ConnectionError) as e:
            out[name] = {"runs": rs, "error": f"{type(e).__name__}: {e}"}
            log(f"{name:<10} failed after {len(rs)} run(s): {e}")
            if not rs:
                continue
        m = {k: med(rs, k) for k in ("decode_tps", "server_tps", "draft_accept", "ttft_s", "read_tps",
                                     "server_prompt_tps", "prompt_tokens", "tokens", "recall")}
        m["gpu"] = g = gpu.summary() or {}
        out[name] = {**out.get(name, {}), "runs": rs, "median": m}
        log(f"{name:<10} {fmt(m['decode_tps']):>12} {fmt(m['server_tps']):>12} {fmt(m['draft_accept'], '.0%'):>7} "
            f"{fmt(m['ttft_s'], '.2f'):>7} {int(m['tokens'] or 0):>7} {'':>6}  "
            f"{fmt(g.get('util_avg'), '.0f'):>4} {fmt(g.get('power_avg_w'), '.0f'):>4} {fmt(g.get('mem_max_mib'), '.0f'):>6}  "
            f"read {int(m['prompt_tokens'] or 0):,} tok at {fmt(m['read_tps'], ',.0f')} tok/s, recall {fmt(m['recall'], '.0%')}")
    return out


def main():
    common.full_speed()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8090/v1")
    p.add_argument("--model", help="model id (default: first from /v1/models)")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--max-tokens", type=int, default=768)
    p.add_argument("--game-max-tokens", type=int, default=None, help="default 16384, or 28000 with --thinking")
    p.add_argument("--workloads", default=",".join(SHORT), help="comma list of: " + ",".join(WORKLOADS) + " (or 'all')")
    p.add_argument("--agent-context", type=int, default=24000, help="prompt size of the agent workload, in tokens")
    p.add_argument("--prefill", default="", help="comma list of prompt sizes in tokens, e.g. 4096,16384,32000")
    p.add_argument("--longctx", default="", help="comma list of prompt sizes: read, then copy out 60 records (recall)")
    p.add_argument("--thinking", action="store_true", help="leave reasoning on")
    p.add_argument("--save-dir", default="bench-out", help="where the game's code is written")
    p.add_argument("--timeout", type=float, default=1800)
    p.add_argument("--json", help="write raw results here")
    a = p.parse_args()

    model = a.model or pick_model(a.url, 30)
    gmt = a.game_max_tokens or (28000 if a.thinking else 16384)
    workloads = ALL if a.workloads == "all" else [w for w in a.workloads.split(",") if w]
    prefill = [int(s) for s in a.prefill.split(",") if s]
    longctx = [int(s) for s in a.longctx.split(",") if s]
    print(f"server {a.url}  model {model}  runs {a.runs}  max_tokens {a.max_tokens} (game {gmt})  thinking {a.thinking}")
    print("warming up...", flush=True)
    try:
        wait_ready(a.url, model, 300)
    except (urllib.error.URLError, ConnectionError) as e:
        sys.exit(f"cannot reach {a.url}: {e}. Start a server first (make daily)")
    results = run_suite(a.url, model, workloads, a.runs, a.max_tokens, gmt, a.thinking, prefill, a.timeout,
                        a.save_dir, "-think" if a.thinking else "", lambda s: print(s, flush=True), a.agent_context,
                        longctx)
    av = averages(results)
    if av["tasks"] == len(ALL):
        print(f"\naverage over the six tasks: {fmt(av['write'], '.0f')} write tok/s, {fmt(av['total'], '.0f')} total tok/s")
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"url": a.url, "model": model, "args": vars(a), "results": results}, f, indent=2)
        print(f"\nwrote {a.json}")


if __name__ == "__main__":
    main()
