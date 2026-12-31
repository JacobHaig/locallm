"""The record of what was tested, and the disk it takes. A model is deleted only once its verdict is written down (the user, 2026-12-29: "we're gonna
lose a lot of that context once we delete the models and we can't just rerun").

  python scripts/records.py                 # check: journal, Bible, reports, links, the dashboard, a verdict in docs/MODELS.md for every pinned model
  python scripts/records.py runs            # after a benchmark: rewrite docs/MODEL-RUNS.md (every stored run, by model) and docs/dashboard.html
  python scripts/records.py disk            # what is on the disk: size, the command that uses it, the verdict
  python scripts/records.py delete MODEL    # delete one model's files. Refuses when a command uses it, or its verdict isn't committed
"""

import os
import re
import shutil
import statistics
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common as c  # noqa: E402
import dashboard  # noqa: E402
import figures  # noqa: E402
import matrix  # noqa: E402
import serve  # noqa: E402
import setups  # noqa: E402
import start  # noqa: E402

DOCS = os.path.join(c.REPO, "docs")
VERDICTS = ("in use", "to test", "dropped")  # how a verdict in docs/MODELS.md begins


def read(*path):
    with open(os.path.join(c.REPO, *path), encoding="utf-8") as f:
        return f.read()


def git(*args):
    return subprocess.run(["git", "-C", c.REPO, *args], capture_output=True, text=True, encoding="utf-8").stdout


def used_by():
    """{pin: the presets that run it}, drafters included."""
    out = {}
    for name, p in start.PRESETS.items():
        opts = p.options
        model = opts[opts.index("--model") + 1] if "--model" in opts else serve.MODEL["basalt"]
        for pin in {model, (serve.GGUF_DRAFTER.get(model) or (model,))[0]}:
            out.setdefault(pin, []).append(name)
    return out


# ---- runs ----------------------------------------------------------------------------------------------------------------------------------------------

def speed(modes):
    done = [m for t in bench.ALL if (m := ((modes or {}).get(t) or {}).get("median")) and m.get("decode_tps") and m.get("e2e_tps")]
    if not done:
        return "–"
    write, total = (statistics.mean(m[k] for m in done) for k in ("decode_tps", "e2e_tps"))
    return f"{write:.0f} / {total:.0f}" + ("" if len(done) == len(bench.ALL) else f" ({len(done)} of {len(bench.ALL)} tasks)")


def whole(modes):
    code = setups.code_answers(modes) if modes else None
    return f"{code['whole']} of {code['of']}" if code else "–"


def accuracy(e):
    names = {"gsm8k": "GSM8K", "humaneval": "HumanEval", "math500": "MATH-500", "aime25": "AIME"}
    return "; ".join(f"{names.get(k, k)} {mode} {v['correct']} of {v['problems']}" + (" (stopped early)" if v.get("failed_requests") else "") for mode in ("off", "on") for k, v in (e.get(f"evals_{mode}") or {}).items()) or "–"


def run_row(run, key, e):
    s = (e.get("sessions") or [{}])[-1]
    try:
        card, ram, _ = setups.taken(s)
        memory = f"{card:.1f} / {ram:.1f}"
    except (KeyError, TypeError, ValueError):
        memory = "–"
    read_at = "; ".join(f"{r['tokens'] / 1000:.0f}K: {r['tps']:,}" for r in setups.reads(e)) or "–"
    off, on = e.get("reasoning_off"), e.get("reasoning_on")
    result = f"[{key.replace('|', '/')}](benchmarks/{run}/matrix.json)" + (" **stopped**" if e.get("error") else "")
    return f"| {(s.get('at') or run)[:10]} | {result} | {s.get('runtime') or '–'} | {speed(off)} | {speed(on)} | {whole(off)} | {whole(on)} | {read_at} | {memory} | {accuracy(e)} |"


def engine_of(pin, known):
    """The engine to install a model for: the one it was benchmarked on, else the one its name starts with, else llama.cpp."""
    return known.get(pin) or next((e for e in c.PINS["engines"] if pin.startswith(f"{e}-")), "fermion" if pin.startswith("neutrino") else "llamacpp")


def runs_page():
    stack = {cfg["model"]: cfg["stack"] for cfg in reversed(matrix.CONFIGS.values()) if cfg.get("model")}  # the first one named: llama.cpp for the shared GGUF
    by_model = {pin: [] for pin in c.PINS["models"]}
    for run in sorted(os.listdir(os.path.join(DOCS, "benchmarks"))):
        if os.path.exists(os.path.join(DOCS, "benchmarks", run, "matrix.json")):
            for key, e in setups.results(run).items():
                by_model.setdefault(figures.pin_of(key, e) or "unknown", []).append(((e.get("sessions") or [{}])[-1].get("at") or run, run_row(run, key, e)))
    out = ["# Every benchmark run, by model", "",
           "Written by `python scripts/records.py runs` from the committed results; don't edit it. What to think of each model is in [MODELS.md](MODELS.md).", "",
           "**How to read it.** Write and total tok/s: the mean over the six usual tasks (prose, code, JSON, edit, game, agent), reasoning off and on; higher is better. Write counts from the "
           "first to the last output token, total the whole request. Whole programs: of six prompts that ask for one, two answers each. Read tok/s: prompt tokens to the first output token, by "
           "prompt size. Card / RAM: the most the server took, in GiB. Accuracy: problems solved. \"–\": not measured in that run. **stopped**: a guard or an error ended the run early. A "
           "folder's `games/`, `evals/` and logs hold the answers themselves.", ""]
    for pin, rows in by_model.items():
        m = c.PINS["models"].get(pin)
        out.append(f"## {pin}\n")
        if m:
            out.append(f"{m['bytes'] / 1e9:.1f} GB, [{m['repo']}](https://huggingface.co/{m['repo']}/tree/{m['revision']}) at `{m['revision'][:8]}`: {', '.join(f'`{f}`' for f in m['files'])}. "
                       f"Bring it back: `python scripts/install.py --stack {engine_of(pin, stack)} --model {pin}`\n")
        if rows:
            out.append("| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |\n"
                       "|---|---|---|---:|---:|---:|---:|---|---:|---|")
            out += [r for _, r in sorted(rows, key=lambda x: x[0])]
        else:
            out.append("No run of its own (a drafter, or not tested yet).")
        out.append("")
    return "\n".join(out)


# ---- check ---------------------------------------------------------------------------------------------------------------------------------------------

def ids_in(text):
    """The work items a text names, B-300 to B-303 and B-300–B-303 counted in full."""
    out = {int(x) for x in re.findall(r"B-(\d+)", text)}
    for a, b in re.findall(r"B-(\d+)\s*(?:–|to)\s*B-(\d+)", text):
        out |= set(range(int(a), int(b) + 1))
    return out


def problems():
    days = set(git("log", "--format=%ad", "--date=short").split())
    pages = {f[:10] for f in os.listdir(os.path.join(DOCS, "journal")) if f[0] == "2"}
    yield from (f"journal: commits on {d}, but no docs/journal/{d}.md" for d in sorted(days - pages))
    index = read("docs", "journal", "README.md")
    yield from (f"journal: {d} is not in the index (docs/journal/README.md)" for d in sorted(pages) if f"({d}.md)" not in index)
    index = read("docs", "reports", "README.md")
    yield from (f"reports: {f} is not in the index" for f in sorted(os.listdir(os.path.join(DOCS, "reports"))) if f[0].isdigit() and f not in index)

    bible = read("docs", "BIBLE.md")
    ids = [int(x) for x in re.findall(r"^\| B-(\d+) \|", bible, re.M)]
    yield from (f"Bible: B-{i:03} is missing or there twice" for i in range(1, max(ids) + 1) if ids.count(i) != 1)
    subjects = ids_in(bible[bible.index("## Index by subject"):bible.index("## Open and queued")])
    yield from (f"Bible: B-{i:03} is not in the index by subject" for i in sorted(set(ids) - subjects))

    pins, said = c.PINS["models"], setups.verdicts()
    yield from (f"models: {pin} is pinned, but has no row in docs/MODELS.md" for pin in pins if pin not in said)
    yield from (f"models: docs/MODELS.md names {pin}, which isn't in config/pins.json" for pin in said if pin not in pins)
    yield from (f"models: the verdict on {pin} must begin with one of: {', '.join(VERDICTS)}" for pin, v in said.items() if not v.startswith(VERDICTS))
    yield from (f"models: {pin} is dropped in docs/MODELS.md, but `make {names[0]}` runs it" for pin, names in used_by().items() if said.get(pin, "").startswith("dropped"))
    if not os.path.exists(os.path.join(DOCS, "MODEL-RUNS.md")) or read("docs", "MODEL-RUNS.md") != runs_page():
        yield "runs: docs/MODEL-RUNS.md is not up to date: python scripts/records.py runs"
    if read("docs", "dashboard.html") != dashboard.page(**dashboard.data()):
        yield "dashboard: docs/dashboard.html is not up to date: python scripts/records.py runs"

    tracked = [f for f in git("ls-files", "-z").split("\0") if f and os.path.exists(os.path.join(c.REPO, f))]
    folders = sorted({f.split("/")[2] for f in tracked if f.startswith("docs/benchmarks/") and f.count("/") > 2})
    text = "\n".join(read(f) for f in tracked if f.endswith(".md") and not f.startswith("docs/benchmarks/"))
    yield from (f"benchmarks: nothing links to docs/benchmarks/{run}" for run in folders if run not in text)
    for f in tracked:
        if not f.startswith("docs/benchmarks/") and os.path.getsize(os.path.join(c.REPO, f)) == 0:
            yield f"files: {f} is empty"
        if re.fullmatch(r"docs/(archive/)?[^/]+", f) and os.path.basename(f) not in text:
            yield f"files: nothing mentions {f}"
        if f.endswith(".md"):
            for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", read(f)):
                if not re.match(r"[a-z]+:", link) and not os.path.exists(os.path.join(c.REPO, os.path.dirname(f), link)):
                    yield f"links: {f} points at {link}, which doesn't exist"


def check():
    found = list(problems())
    for p in found:
        c.bad(p)
    if not found:
        c.ok(f"the record is complete: {len(c.PINS['models'])} models with a verdict, every day, work item, report and link in place")
    return 1 if found else 0


# ---- disk ----------------------------------------------------------------------------------------------------------------------------------------------

def size(path):
    """Bytes under a folder; a file that several folders share (hard links) counts once in each."""
    return sum(os.lstat(os.path.join(d, f)).st_size for d, _, files in os.walk(path) for f in files)


def disk():
    said, used = setups.verdicts(), used_by()
    on_disk = sorted(((size(os.path.join(c.MODELS, m)), m) for m in os.listdir(c.MODELS)), reverse=True)
    print(f"{'model':28} {'GB':>6}  {'command':24} verdict (docs/MODELS.md)")
    for b, m in on_disk:
        print(f"{m:28} {b / 1e9:6.1f}  {', '.join(used.get(m, [])) or '-':24} {said.get(m, 'NOT WRITTEN DOWN')[:110]}")
    gone = [(b, m) for b, m in on_disk if said.get(m, "").startswith("dropped") and m not in used]
    waiting = [(b, m) for b, m in on_disk if said.get(m, "").startswith("to test")]
    print(f"\nmodels {sum(b for b, _ in on_disk) / 1e9:.0f} GB" + "".join(f", {k} {size(os.path.join(c.HOME, k)) / 1e9:.1f} GB" for k in ("runtime", "downloads", "src", "build", "toolchain")
                                                                          if os.path.isdir(os.path.join(c.HOME, k))) + f"; free on the drive: {shutil.disk_usage(c.HOME).free / 1e9:.0f} GB")
    print(f"waiting for a test: {sum(b for b, _ in waiting) / 1e9:.0f} GB")
    if gone:
        print(f"dropped and still here, {sum(b for b, _ in gone) / 1e9:.0f} GB: " + ", ".join(m for _, m in gone) + "\n  delete one: python scripts/records.py delete MODEL")
    return 0


def delete(pin):
    folder, said, used = os.path.join(c.MODELS, pin), setups.verdicts().get(pin, ""), used_by().get(pin)
    if pin not in c.PINS["models"]:
        c.die(f"{pin} is not a model in config/pins.json")
    if not os.path.isdir(folder):
        c.die(f"{pin} is not on the disk")
    if used:
        c.die(f"`make {used[0]}` runs {pin}")
    if not said.startswith("dropped"):
        c.die(f"docs/MODELS.md doesn't say that {pin} is dropped, and why (it says: {said or 'nothing'})")
    if git("status", "--porcelain", "--", "docs/MODELS.md", "docs/MODEL-RUNS.md", "config/pins.json").strip():
        c.die("commit docs/MODELS.md, docs/MODEL-RUNS.md and config/pins.json first: the record comes before the deletion")
    if c.server_pids():
        c.die("a server is running: make stop")
    names = {os.path.normpath(f) for f in c.PINS["models"][pin]["files"]}
    here = {os.path.relpath(os.path.join(d, f), folder) for d, _, files in os.walk(folder) for f in files}
    ours = (".cache", ".l0xre-verified.json")  # the downloader's leftovers and L0xRE's note of the hashes it checked
    if other := sorted(f for f in here - names if not f.startswith(ours)):
        c.die(f"{folder} holds files the pin doesn't name: {', '.join(other)}")
    before = shutil.disk_usage(c.HOME).free
    shutil.rmtree(folder)
    c.ok(f"deleted {pin}: {(shutil.disk_usage(c.HOME).free - before) / 1e9:.1f} GB more free. Its results and its pin stay")
    return 0


def runs():
    page = runs_page()
    with open(os.path.join(DOCS, "MODEL-RUNS.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    c.ok("docs/MODEL-RUNS.md written")
    return dashboard.build()


if __name__ == "__main__":
    what = {"check": check, "runs": runs, "disk": disk, "delete": delete}.get((sys.argv[1:] or ["check"])[0])
    if not what or len(sys.argv) != (3 if what is delete else 2 if len(sys.argv) > 1 else 1):
        sys.exit(__doc__)
    sys.exit(what(*sys.argv[2:]))
