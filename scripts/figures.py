"""Every stored number, for the dashboard's pages (scripts/dashboard.py): all runs, accuracy sets, recall from long prompts, reading by prompt chunk, engine
versions side by side, the web pages that can start, and the verdict on every model file. Nothing is typed in here: it reads docs/benchmarks/*/matrix.json,
docs/benchmarks/*/page-check*.txt, docs/MODELS.md, config/pins.json and the pairs in config/setups.json ("versions").

  python scripts/figures.py          # what it finds, counted
"""

import glob
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common as c  # noqa: E402
import matrix  # noqa: E402
import setups  # noqa: E402
import start  # noqa: E402

FULL = {"gsm8k": 1319, "humaneval": 164, "math500": 500, "aime25": 30}  # problems in each whole set
BENCH = os.path.join(c.REPO, "docs", "benchmarks")


def every():
    """(run folder, result's name, result, its last session) of every stored result, oldest folder first."""
    for path in sorted(glob.glob(os.path.join(BENCH, "*", "matrix.json"))):
        run = os.path.basename(os.path.dirname(path))
        for key, e in setups.results(run).items():
            yield run, key, e, (e.get("sessions") or [{}])[-1]


def pin_of(key, e):
    """The model file a result was measured with, by its name in config/pins.json."""
    return (e.get("config") or {}).get("model") or matrix.CONFIGS.get(key.split("@")[0], {}).get("model") or {"basalt": "basalt-stq-3.0"}.get(key.split(":")[0])


def ssd(e, s):
    """What the server read from the SSD while it ran: none, lookup table, weights, paging or not measured."""
    return matrix.session_ssd(s, e.get("config") or {}).get("ssd") or "not measured"


def sets(e, mode):
    """{problem set: (right, problems)} of the sets that ran to their end; one that was stopped says nothing about accuracy."""
    return {k: (v["correct"], v["problems"]) for k, v in (e.get(f"evals_{mode}") or {}).items() if not v.get("failed_requests") and v.get("aborted_at") is None}


def recalls(e):
    """(prompt tokens, share that came back exact) of every long-prompt copy. Not the first run ever, graded too strictly and its answers not kept."""
    if (e.get("longctx_note") or "").startswith("recall graded strictly"):
        return []
    return [(r["prompt_tokens"], r["recall"]) for w in (e.get("longctx") or {}).values() if isinstance(w, dict) for r in w.get("runs", []) if r.get("recall") is not None]


def speeds(modes):
    """Write and total tok/s over the six usual tasks (None unless all six ran) and each task's write tok/s."""
    avg = bench.averages(modes or {})
    tasks = {t: round(m["median"]["decode_tps"]) for t, m in (modes or {}).items() if (m.get("median") or {}).get("decode_tps")}
    return {"write": avg["write"] and round(avg["write"]), "total": avg["total"] and round(avg["total"]), "tasks": tasks} if tasks else None


def runs():
    out = []
    for run, key, e, s in every():
        try:
            card, ram, _ = setups.taken(s)
        except (KeyError, TypeError, ValueError):
            card = ram = None
        evals, copied = {f"{k} {mode}": v for mode in ("off", "on") for k, v in sets(e, mode).items()}, recalls(e)
        whole = {m: (lambda a: a and [a["whole"], a["of"]])(setups.code_answers(e.get(f"reasoning_{m}") or {})) for m in ("off", "on")}
        row = {"date": (s.get("at") or run)[:16], "run": run, "key": key, "pin": pin_of(key, e), "engine": s.get("runtime"), "off": speeds(e.get("reasoning_off")), "on": speeds(e.get("reasoning_on")),
               "whole": {m: w for m, w in whole.items() if w}, "reads": setups.reads(e), "card": card and round(card, 1), "ram": ram and round(ram, 1),
               "free": s.get("ram_free_mib") and round(s["ram_free_mib"] / 1024, 1), "ssd": ssd(e, s), "evals": evals, "recall": round(100 * statistics.mean(r for _, r in copied)) if copied else None, "recall_at": round(statistics.median(t for t, _ in copied)) if copied else None,
               "args": s.get("engine_args"), "error": e.get("error") and str(e["error"])[:200]}
        out.append({k: v for k, v in row.items() if v not in (None, {}, [], "")})
    return sorted(out, key=lambda r: r["date"], reverse=True)


def accuracy():
    """One row per result and thinking mode with at least one whole problem set."""
    out = []
    for run, key, e, s in every():
        for mode in ("off", "on"):
            whole = {k: right for k, (right, of) in sets(e, mode).items() if of == FULL.get(k)}
            if whole:
                out.append({"date": (s.get("at") or run)[:10], "pin": pin_of(key, e), "engine": s.get("runtime"), "on": mode == "on", "sets": whole, "key": key, "run": run})
    return sorted(out, key=lambda r: r["date"], reverse=True)


def recall():
    """Copying 60 records out of a long prompt: one row per model file, engine version and prompt length, with every run's share that came back exact."""
    rows = {}
    for run, key, e, s in every():
        for tokens, share in recalls(e):
            row = rows.setdefault((pin_of(key, e), s.get("runtime"), round(tokens / 20000)), {"tokens": [], "runs": [], "date": (s.get("at") or run)[:10]})
            row["tokens"].append(tokens)
            row["runs"].append(round(100 * share))
    return sorted(({"pin": pin, "engine": engine, "tokens": round(statistics.median(r["tokens"])), "runs": r["runs"], "date": r["date"]} for (pin, engine, _), r in rows.items()),
                  key=lambda r: (round(r["tokens"] / 20000), r["date"]))


def chunks(pin):
    """How long `daily` takes to read ~124K to 136K tokens by prompt chunk, and the free RAM from which it picks that chunk (start.CHUNKS). Runs that kept off the SSD only."""
    found, long = {}, lambda e: [r for r in setups.reads(e) if 120000 < r["tokens"] < 140000]
    for path in sorted(glob.glob(os.path.join(BENCH, "2026-12-21-basalt-010", "strict-c*-reads.json"))):  # started by hand on 2026-12-22, beside the matrix
        with open(path, encoding="utf-8") as f:
            found.setdefault(int(re.search(r"strict-c(\d+)", path)[1]), []).extend(long({"prefill": json.load(f)["results"]}))
    for run, key, e, s in every():
        size = (s.get("placed") or {}).get("prefill")
        if pin_of(key, e) == pin and size and str(size).isdigit() and ssd(e, s) in ("none", "not measured") and not e.get("error"):
            found.setdefault(int(size), []).extend(long(e))
    from_ram = {chunk: free or start.PRESETS["daily"].ram_gib for free, chunk, _ in start.CHUNKS}
    return [{"chunk": k, "n": len(v), "tps": round(statistics.median(x["tps"] for x in v)), "s": round(statistics.median(x["s"] for x in v), 1), "free": from_ram.get(k)} for k, v in sorted(found.items()) if v]


def starts():
    """Every start on Basalt with all six tasks, reasoning off or lowest, off the SSD and with the drafter's usual width: how far one version moves between starts."""
    out = []
    for run, key, e, s in every():
        fast = speeds(e.get("reasoning_off"))
        if fast and fast["write"] and (s.get("runtime") or "").startswith("basalt-") and "--spec" not in (s.get("engine_args") or "") and ssd(e, s) == "none" and not e.get("error"):
            out.append({"pin": pin_of(key, e), "engine": s["runtime"], "date": s["at"][:16], "write": fast["write"], "total": fast["total"], "free": round(s["ram_free_mib"] / 1024, 1), "key": key})
    return sorted(out, key=lambda r: r["date"])


def versions(book):
    """The pairs of config/setups.json: an older and a newer engine version on the same day with the same flags; the mean when there are several starts."""
    def side(run, keys):
        es = [setups.results(run)[k] for k in keys]
        mean = lambda get: (lambda v: round(statistics.mean(v)) if v and None not in v else None)([get(e) for e in es])  # noqa: E731
        long = [setups.reads(e)[-1] for e in es if setups.reads(e)]
        return {"engine": es[0]["sessions"][-1]["runtime"], "starts": len(es), **{f"{m}_{k}": mean(lambda e: (speeds(e.get(f"reasoning_{m}")) or {}).get(k)) for m in ("off", "on") for k in ("write", "total")},
                "read": round(statistics.mean(r["tps"] for r in long)) if long else None, "read_at": long[0]["tokens"] if long else None}
    return [{"model": p["model"], "date": setups.results(p["run"])[p["new"][0]]["sessions"][-1]["at"][:10], "old": side(p["run"], p["old"]), "new": side(p["run"], p["new"])} for p in book["versions"]]


def web_pages():
    """{(run, answers' name): [can start, whole, asked for]} from the committed page checks (scripts/pagecheck.py), the newest check last."""
    out = {}
    for path in sorted(glob.glob(os.path.join(BENCH, "*", "page-check*.txt"))):
        with open(path, encoding="utf-8") as f:
            for ok, whole, of, run, name in re.findall(r"^ +(\d+) +(\d+)/(\d+) +(\S+) +(\S+)$", f.read(), re.M):
                out[run, name] = [int(ok), int(whole), int(of)]
    return out


def plain(text):
    return re.sub(r"\*\*|`", "", re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", text)).strip()


def verdicts():
    """Every model file's row in docs/MODELS.md, with the family its table stands under."""
    out, family, heads = [], None, []
    with open(os.path.join(c.REPO, "docs", "MODELS.md"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("## "):
                family = line[3:].strip()
            elif line.startswith("| File |"):
                heads = [x.strip() for x in line.strip().strip("|").split("|")]
            elif m := re.match(r"\| `([^`]+)` \|", line):
                cells = dict(zip(heads, [x.strip() for x in line.strip()[1:-1].split("|")]))
                out.append({"pin": m[1], "family": family, "verdict": plain(cells["Verdict"]), "gb": cells["Size GB"], "off": plain(cells["Off: write / total"]), "on": plain(cells["On: write / total"]),
                            "memory": cells["Card / RAM"], "learned": plain(cells["What we learned"])})
    return out


def commands():
    """What each make command runs: its engine version now and the memory that has to be free."""
    out = []
    for name, p in start.PRESETS.items():
        given = dict(zip(p.options[::2], p.options[1::2]))
        out.append({"name": name, "what": p.what, "engine": given.get("--runtime") or c.PINS["engines"][given.get("--stack", "basalt")]["default"], "ram": p.ram_gib, "vram": p.vram_gib})
    return out


def everything(book):
    return {"runs": runs(), "accuracy": accuracy(), "recall": recall(), "chunks": chunks("basalt-stq-2.5-v3"), "starts": starts(), "versions": versions(book), "models": verdicts(),
            "commands": commands(), "full": FULL}


def main():
    _, book = setups.rows()
    for name, found in everything(book).items():
        print(f"{name:9} {len(found)}")
    print(f"pages     {len(web_pages())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
