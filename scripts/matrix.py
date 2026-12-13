"""Benchmark every stack x mode x reasoning setting in one go.

For each config: start scripts/serve.ps1, run the short workloads, the one-shot 3D Snake game and the agent task
(read a ~24K-token codebase, write a feature) with reasoning off and then on, measure prompt-read speed at several
sizes, stop the server, move on.

    python scripts/matrix.py --configs nvfp4:fast,nvfp4:long     # about 20 minutes per config
    python scripts/matrix.py --configs nvfp4:long --workloads agent --no-prefill --merge   # add one workload
    python scripts/matrix.py --configs nvfp4:long --engine-args "--vram-reserve-mib 512" --tag @r512

--merge adds to the configs already in matrix.json instead of replacing them, and records each session's
conditions (free VRAM/RAM, time) under "sessions". --tag stores the run under "<config><tag>".

Writes <out>/matrix.json, <out>/matrix.md, the game code each run wrote (<out>/games/) and server logs.
Close GPU-heavy apps and stop training jobs first: the numbers depend on free VRAM.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://127.0.0.1:8090/v1"

# Prompt sizes stay under each mode's context window.
CONFIGS = {
    "basalt:fast": {"stack": "basalt", "model": "basalt-stq-3.0", "mode": "fast", "prefill": [4096, 16384, 32768, 60000]},
    "basalt:mtp": {"stack": "basalt", "model": "basalt-stq-3.0", "mode": "mtp", "prefill": [4096, 16384, 32768, 60000]},
    "basalt:long": {"stack": "basalt", "model": "basalt-stq-3.0", "mode": "long", "prefill": [4096, 32768, 131072, 250000]},
    "nvfp4:fast": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "fast", "prefill": [4096, 16384, 32768, 60000]},
    "nvfp4:mtp": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "mtp", "prefill": [4096, 16384, 32768, 60000]},
    "nvfp4:long": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "long", "prefill": [4096, 32768, 131072]},
    "nvfp4:max": {"stack": "basalt", "model": "basalt-nvfp4", "mode": "max", "prefill": [4096, 131072, 524288, 950000]},  # the record generator overshoots ~7% at 1M
    "qwen4fast:fast": {"stack": "qwen4fast", "model": "qwen4fast-iq3xxs", "mode": "fast", "prefill": [4096, 16384, 32768, 60000]},
    "qwen4fast:long": {"stack": "qwen4fast", "model": "qwen4fast-iq3xxs", "mode": "long", "prefill": [4096, 32768, 131072, 250000]},
    "llamacpp:fast": {"stack": "llamacpp", "model": "gguf-iq4xs", "mode": "fast", "prefill": [4096, 16384, 30000]},
    "llamacpp:long": {"stack": "llamacpp", "model": "gguf-iq4xs", "mode": "long", "prefill": [4096, 32768, 120000]},
}
GAME_MAX = (16384, 28000)  # max_tokens for the game, reasoning (off, on)


def gpu_used_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=30).stdout
        return int(out.split()[0])
    except Exception:
        return -1


ram_free_mib = bench.ram_free_mib


def wait_for_ram(min_gib, max_wait_min, log):
    """Hold the next config until enough RAM is free: below ~9 GiB Basalt puts experts on the SSD (3-4x slower)."""
    if not min_gib:
        return True
    deadline = time.time() + max_wait_min * 60
    said = False
    while True:
        free = ram_free_mib()["ram_free_mib"] / 1024
        if free >= min_gib:
            if said:
                log(f"RAM free {free:.1f} GiB: starting")
            return True
        if time.time() > deadline:
            log(f"RAM free {free:.1f} GiB after {max_wait_min} min, below {min_gib} GiB: running anyway (recorded)")
            return False
        if not said:
            log(f"waiting for {min_gib} GiB free RAM (now {free:.1f} GiB; other programs hold it)...")
            said = True
        time.sleep(30)


PLACEMENT = re.compile(r"expert|cuda0|VRAM|resident|offload|model buffer|fit", re.I)


def placement_lines(log_path, limit=12):
    """What the engine says about where the weights went (GPU vs RAM): the key fact on a 16 GB card."""
    with open(log_path, encoding="utf-8", errors="replace") as fh:
        hits = [ln.strip() for ln in fh if PLACEMENT.search(ln) and len(ln) < 400]
    return hits[:limit]


def kill_servers(proc=None):
    if proc and proc.poll() is None:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    for im in ("basalt.exe", "llama-server.exe", "qwen4_fast_iq.exe", "qwen4_fast.exe"):
        subprocess.run(["taskkill", "/F", "/T", "/IM", im], capture_output=True)
    # Basalt's Python front end runs from the runtime's .venv.
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'locallm\\\\runtime\\\\(basalt|llamacpp|qwen4fast)' } | "
                    "% { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"], capture_output=True)
    time.sleep(5)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--configs", default="nvfp4:fast,nvfp4:mtp,nvfp4:long,nvfp4:max", help="comma list of: " + ",".join(CONFIGS))
    p.add_argument("--workloads", default=",".join(bench.ALL), help="comma list of: " + ",".join(bench.ALL))
    p.add_argument("--no-prefill", action="store_true")
    p.add_argument("--merge", action="store_true", help="add to existing results for these configs")
    p.add_argument("--engine-args", default="", help="extra engine flags for every config in this run")
    p.add_argument("--tag", default="", help="suffix for the stored config name, e.g. @r512")
    p.add_argument("--agent-context", type=int, default=24000)
    p.add_argument("--min-free-ram-gib", type=float, default=0, help="wait before each config until this much RAM is free")
    p.add_argument("--max-wait-min", type=float, default=180)
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--prefill-runs", type=int, default=2)
    p.add_argument("--reasoning", default="off,on", help="off, on, or off,on")
    p.add_argument("--out", default=os.path.join("docs", "benchmarks", datetime.date.today().isoformat() + "-matrix"))
    a = p.parse_args()
    os.makedirs(os.path.join(a.out, "games"), exist_ok=True)
    jpath = os.path.join(a.out, "matrix.json")
    data = json.load(open(jpath)) if os.path.exists(jpath) else {"started": time.strftime("%Y-%m-%d %H:%M"), "results": {}}

    def log(s):
        print(s, flush=True)

    kill_servers()
    workloads = [w for w in a.workloads.split(",") if w]
    for base in a.configs.split(","):
        cfg = dict(CONFIGS[base])
        ram_ok = wait_for_ram(a.min_free_ram_gib, a.max_wait_min, log)
        if a.engine_args:
            cfg["engine_args"] = (cfg.get("engine_args", "") + " " + a.engine_args).strip()
        key = base + a.tag
        slug = key.replace(":", "-").replace("@", "_")
        logf = open(os.path.join(a.out, f"server-{slug}.log"), "a" if a.merge else "w", encoding="utf-8", errors="replace")
        used0 = gpu_used_mib()
        log(f"\n=== {key}  (VRAM used before load: {used0} MiB) ===")
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               os.path.join(HERE, "serve.ps1"), "-Stack", cfg["stack"], "-Model", cfg["model"], "-Mode", cfg["mode"]]
        if cfg.get("engine_args"):
            cmd += ["-EngineArgs", cfg["engine_args"]]
        proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT)
        session = {"at": time.strftime("%Y-%m-%d %H:%M"), "workloads": workloads, "vram_used_before_mib": used0, **ram_free_mib(),
                   "ram_gate_met": ram_ok, "engine_args": cfg.get("engine_args", "")}
        old = data["results"].get(key) if a.merge else None
        entry = data["results"][key] = old or {"vram_used_before_mib": used0, **{k: session[k] for k in ("ram_free_mib", "commit_free_mib")}}
        entry["config"] = cfg
        entry.setdefault("sessions", []).append(session)
        try:
            t = time.time()
            bench.wait_ready(URL, "default", 600)
            model = bench.pick_model(URL, 30)
            entry["model"] = model
            entry["load_s"] = round(time.time() - t, 1)
            entry["vram_used_after_load_mib"] = gpu_used_mib()
            entry["after_load"] = ram_free_mib()
            logf.flush()
            entry["placement"] = session["placement"] = placement_lines(logf.name)
            session["vram_used_after_load_mib"] = entry["vram_used_after_load_mib"]
            log(f"ready in {entry['load_s']}s: {model}  VRAM used {entry['vram_used_after_load_mib']} MiB, "
                f"RAM free {entry['after_load']['ram_free_mib']} MiB")
            for ln in entry["placement"]:
                log("  | " + ln)
            for rmode in a.reasoning.split(","):
                think = rmode == "on"
                log(f"--- reasoning {rmode}")
                bench.wait_ready(URL, model, 60, think)
                res = bench.run_suite(URL, model, workloads, a.runs, 768, GAME_MAX[think], think, [], 3600,
                                      os.path.join(a.out, "games"), f"-{slug}-reason-{rmode}", log, a.agent_context)
                for w in res.values():
                    w["session"] = session["at"]
                entry.setdefault(f"reasoning_{rmode}", {}).update(res)
                json.dump(data, open(jpath, "w"), indent=2)
            if not a.no_prefill:
                log("--- prefill")
                res = bench.run_suite(URL, model, [], a.prefill_runs, 0, 0, False, cfg["prefill"], 3600, log=log)
                for w in res.values():
                    w["session"] = session["at"]
                entry.setdefault("prefill", {}).update(res)
            entry.pop("error", None)
        except Exception as e:
            entry["error"] = f"{type(e).__name__}: {e}"
            log("ERROR " + entry["error"])
            traceback.print_exc()
        finally:
            json.dump(data, open(jpath, "w"), indent=2)
            kill_servers(proc)
            logf.close()
    data["finished"] = time.strftime("%Y-%m-%d %H:%M")
    json.dump(data, open(jpath, "w"), indent=2)
    write_md(data, os.path.join(a.out, "matrix.md"))
    log(f"\nwrote {jpath} and matrix.md")


def write_md(data, path):
    f = bench.fmt
    lines = ["| Config | Reasoning | " + " | ".join(bench.SHORT) + " | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |",
             "|---|---|" + "---:|" * (len(bench.SHORT) + 5)]
    for key, e in data["results"].items():
        for rmode in ("off", "on"):
            r = e.get(f"reasoning_{rmode}")
            if not r or "game" not in r or not all(w in r for w in bench.SHORT):
                continue
            g = r["game"]["median"]
            cells = [f(r[w]["median"]["decode_tps"], ".0f") for w in bench.SHORT]
            lines.append(f"| {key} | {rmode} | " + " | ".join(cells) +
                         f" | {f(g['decode_tps'], '.0f')} | {int(g['tokens'])} ({f(g['reasoning_tokens'], '.0f')}) | {g['total_s']:.0f}s | {g['parses']}/{len(r['game']['runs'])} |"
                         f" {f((g.get('gpu') or {}).get('util_avg'), '.0f')} / {f((g.get('gpu') or {}).get('power_avg_w'), '.0f')} |")
    lines += ["", "Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output "
              "tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.", "",
              "| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for key, e in data["results"].items():
        for rmode in ("off", "on"):
            ag = (e.get(f"reasoning_{rmode}") or {}).get("agent")
            if not ag:
                continue
            m = ag["median"]
            lines.append(f"| {key} | {rmode} | {int(m['prompt_tokens'] or 0):,} | {f(m['read_tps'], ',.0f')} | {f(m['decode_tps'], '.0f')} | "
                         f"{f(m['e2e_tps'], '.0f')} | {f(m['answer_tps'], '.0f')} | {f(m['ttft_s'], '.1f')}s | {f(m['total_s'], '.0f')}s | "
                         f"{int(m['tokens'])} ({f(m['reasoning_tokens'], '.0f')}) | {m.get('parses', '-')}/{len(ag['runs'])} |")
    lines += ["", "| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |", "|---|---:|---:|---:|---:|"]
    for key, e in data["results"].items():
        for name, v in (e.get("prefill") or {}).items():
            if "median" not in v:
                lines.append(f"| {key} | {name} | failed: {v.get('error', '?')} | | |")
                continue
            m = v["median"]
            lines.append(f"| {key} | {int(m['prompt_tokens'] or 0):,} | {f(m['prefill_tps'], ',.0f')} | {f(m['server_prompt_tps'], ',.0f')} | {f(m['ttft_s'], '.1f')}s |")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
