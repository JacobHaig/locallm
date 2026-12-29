"""The setups to choose from, one row per setup and thinking mode: what each takes, how fast it is, what the leaderboards say, how to start it.
config/setups.json names them; every measured number is read here from docs/benchmarks/<run>/matrix.json. scripts/dashboard.py shows the rows
(`make dashboard`) and scripts/fit.py picks from them (`make fit`).

  python scripts/setups.py            # the rows as a table, and the full results that no setup uses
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
import start  # noqa: E402

PROGRAMS = ("game", "agent", *bench.BUILDS)  # the answers that are a whole program
DRIVER_MIB = 326  # of the card, held by the driver (BIBLE B-392)
CARD_MIB = 16303  # sessions before 2026-12-21 didn't record the card's size: all ran on this RTX 5080
ENGINES = {"basalt": "Basalt", "llamacpp": "llama.cpp", "prism": "PrismML llama.cpp", "l0xre": "L0xRE", "fermion": "Fermion"}


def verdicts():
    """{pin: verdict} from the tables of docs/MODELS.md: rows that begin with the pin's name in backticks, the verdict in the second column."""
    with open(os.path.join(c.REPO, "docs", "MODELS.md"), encoding="utf-8") as f:
        rows = re.findall(r"^\| `([^`]+)` \| ([^|]+) \|", f.read(), re.M)
    return {pin: text.strip().replace("**", "") for pin, text in rows}


def results(run, cache={}):  # noqa: B006
    if run not in cache:
        with open(os.path.join(c.REPO, "docs", "benchmarks", run, "matrix.json"), encoding="utf-8") as f:
            cache[run] = json.load(f)["results"]
    return cache[run]


def taken(s):
    """(GiB of the card, GiB of RAM, whether that is the peak of the whole run) one session's server took. Before 2026-12-25 only what was free
    before and after loading, and at the end, was recorded."""
    before = s["vram_used_before_mib"]
    if peak := s.get("peak"):
        card = peak["vram_mib"]
        if not s.get("pc_in_use") and (peak.get("others_cpu_pct") or 0) < 25 and s.get("lowest", {}).get("vram_mib") is not None:  # what filled up was the server
            card = max(card, s.get("vram_total_mib", CARD_MIB) - DRIVER_MIB - s["lowest"]["vram_mib"] - before)
        return card / 1024, peak["ram_mib"] / 1024, True
    low = min(x["ram_free_mib"] for x in (s["after_load"], s.get("at_end")) if x)
    return (s["vram_used_after_load_mib"] - before) / 1024, (s["ram_free_mib"] - low) / 1024, False


def mean(tasks, key):
    return statistics.mean(t["median"][key] for t in tasks)


def code_answers(modes):
    """Of the six prompts that ask for a whole program, two answers each: how many came out whole, and seconds an answer. None when they weren't all run."""
    if any(t not in modes for t in PROGRAMS):
        return None
    runs = [r for t in PROGRAMS for r in modes[t]["runs"]]
    return {"whole": sum(bool(r["parses"]) for r in runs), "of": len(runs), "s": round(statistics.median(r["total_s"] for r in runs), 1),
            "longest_s": round(max(r["total_s"] for r in runs)), "write": round(mean([modes[t] for t in bench.BUILDS], "decode_tps")),
            "thinking": round(statistics.median(r.get("reasoning_tokens") or 0 for r in runs))}


def reads(e):
    """[{prompt tokens, read tok/s, seconds until the answer starts}], shortest prompt first."""
    out = [{"tokens": round(m["prompt_tokens"]), "tps": round(m["prompt_tokens"] / m["ttft_s"]), "s": round(m["ttft_s"], 1)}
           for k, m in ((k, v.get("median")) for k, v in (e.get("prefill") or {}).items()) if m and m.get("prompt_tokens") and k != "prefill_4k"]
    return sorted(out, key=lambda r: r["tokens"])


def command(setup, think, cfg):
    """What starts it: the preset's make target, else serve.py with the flags it was measured with."""
    lowest = think == "lowest" and cfg["model"].startswith("inkling")  # it still thinks there, and off means none at all (start.think_flags)
    think = "off" if think == "lowest" else think
    if setup.get("preset") and not lowest:
        own = re.search(r"--reasoning-budget (\d+)", start.PRESETS[setup["preset"]].flags)
        return f"make {setup['preset']}" + ("" if think == (own[1] if own else "free") else f" THINK={think}")
    flags = cfg.get("engine_args", "")
    for given in (*c.NO_SSD_FLAGS.get(cfg["stack"], ()), r"--reasoning-budget \d+"):  # serve.py adds the first ones itself
        flags = re.sub(given, "", flags)
    flags = " ".join([*flags.split(), *([] if think == "free" else ["--reasoning-effort none"] if lowest else [start.think_flags(cfg["stack"], think, cfg["model"])])])
    return f"python scripts/serve.py --stack {cfg['stack']} --model {cfg['model']} --mode {cfg['mode']}" + (f' --engine-args="{flags}"' if flags else "")


def cpu_use(setup):
    """(% of all cores while it writes, mean over the tasks; the same while it reads the agent task's prompt of ~24K tokens), from the first run that
    recorded them for every answer (from 2026-12-26 on), or (None, None). The mean over a whole test says little: it depends on how much of it was reading."""
    for run, key in [setup["cpu"]] if setup.get("cpu") else setup["runs"].values():
        e = results(run).get(key, {})
        tasks = {t: m["median"] for t, m in (e.get("reasoning_off") or e.get("reasoning_on") or {}).items() if m.get("median")}
        writes = [m["cpu_write_pct"] for m in tasks.values() if m.get("cpu_write_pct") is not None]
        if writes:
            return round(statistics.mean(writes), 1), tasks.get("agent", {}).get("cpu_read_pct")
    return None, None


def rows():
    with open(os.path.join(c.REPO, "config", "setups.json"), encoding="utf-8") as f:
        book = json.load(f)
    out, said = [], verdicts()
    for setup in book["setups"]:
        model = book["models"][setup["model"]]
        card, ram, peak = (max(x) for x in zip(*(taken(results(run)[key]["sessions"][-1]) for run, key in setup["runs"].values())))  # thinking takes no memory of its own
        read = max((reads(results(run)[key]) for run, key in setup["runs"].values()), key=len)
        for think, (run, key) in setup["runs"].items():
            e = results(run)[key]
            s, cfg, on = e["sessions"][-1], e["config"], think not in ("off", "lowest")
            modes = e["reasoning_on" if on else "reasoning_off"]
            ssd = matrix.session_ssd(s, cfg)["ssd"]
            if ssd != "none":
                raise SystemExit(f"config/setups.json: {setup['id']} ({think}) reads the SSD ({ssd}) in {run} {key}; no such setup is offered here")
            avg = bench.averages(modes)
            preset = start.PRESETS.get(setup.get("preset"))
            pin = c.PINS["models"][cfg["model"]]
            kept = None if not said.get(cfg["model"], "").startswith("dropped") else (
                f"Its file is not kept here any more (docs/MODELS.md); first download it: python scripts/install.py --stack {cfg['stack']} --model {cfg['model']}")
            out.append({
                "id": f"{setup['id']}-{think}", "model": model["name"], "maker": model["maker"], "file": setup["file"], "engine": ENGINES[cfg["stack"]],
                "version": s["runtime"].split("-", 1)[-1], "rtx50": c.PINS["engines"][cfg["stack"]].get("min_sm", 0) >= 120, "on": on, "think": think,
                "card": round(card, 1), "ram": round(ram, 1), "peak": peak, "cpu": cpu_use(setup)[0], "cpu_read": cpu_use(setup)[1], "context": setup["context"],
                "needs": setup.get("needs") or ([preset.vram_gib, preset.ram_gib] if preset else None), "download_gb": round(pin["bytes"] / 1e9, 1),
                "write": round(avg["write"]), "total": round(avg["total"]), "tasks": {t: round(modes[t]["median"]["decode_tps"]) for t in bench.ALL},
                "code": code_answers(modes), "reads": read, "scores": model.get("scores", {}).get("on" if on else "off", {}),
                "full_scores": model.get("scores", {}).get("on", {}), "source": model.get("source"), "model_note": model.get("note"), "note": " ".join(filter(None, (setup.get("note"), kept))) or None,
                "kept": pin.get("quality", {}).get("top1"), "command": command(setup, think, cfg), "preset": setup.get("preset"),
                "date": s["at"][:10], "evidence": f"docs/benchmarks/{run}/matrix.json", "result": key})
    return out, book


def this_pc():
    """(GiB of video memory free, GiB of RAM available, which cards this one counts with: rtx50, older or amd) right now."""
    cc = c.nvidia_smi("compute_cap")
    if not cc:
        return 0, c.ram_available_gib(), "amd"
    return round(c.gpu_free_mib() / 1024, 1), c.ram_available_gib(), "rtx50" if float(cc[0]) >= 12 else "older"


def unused(book):
    """Results with all six tasks that keep off the SSD, measured with their peak memory, that no setup points at."""
    used = {tuple(x) for s in book["setups"] for x in [*s["runs"].values(), *([s["cpu"]] if s.get("cpu") else [])]}
    for path in sorted(glob.glob(os.path.join(c.REPO, "docs", "benchmarks", "*", "matrix.json"))):
        run = os.path.basename(os.path.dirname(path))
        for key, e in results(run).items():
            s = (e.get("sessions") or [{}])[-1]
            full = any(all(t in (e.get(m) or {}) for t in bench.ALL) for m in ("reasoning_off", "reasoning_on"))
            if s.get("peak") and full and not e.get("error") and (run, key) not in used:
                yield run, key


def main():
    out, book = rows()
    print("| Setup | Thinking | Card GiB | RAM GiB | CPU % | Write / total tok/s | Whole programs | s an answer | Score | Start |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in out:
        code = r["code"] or {"whole": "-", "of": "-", "s": "-"}
        print(f"| {r['model']} {r['file']} ({r['engine']}) | {r['think']} | {r['card']} | {r['ram']} | {r['cpu'] if r['cpu'] is not None else '-'} | {r['write']} / {r['total']} | "
              f"{code['whole']} of {code['of']} | {code['s']} | {r['scores'].get('aa', '-')} | `{r['command']}` |")
    if left := list(unused(book)):
        print("\nFull results that no setup in config/setups.json uses:\n" + "\n".join(f"  {run}  {key}" for run, key in left))
    return 0


if __name__ == "__main__":
    sys.exit(main())
