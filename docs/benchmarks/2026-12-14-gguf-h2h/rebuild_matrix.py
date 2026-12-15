"""One-off (2026-12-15): matrix.json was emptied when the PC's standby cut matrix.py off mid-write (01:15:02).

Takes the last committed matrix.json (a9b980f: llama.cpp, RustingStrata, Betelgeuse, L0xRE's first run) and adds the two
runs finished after it, L0xRE's rerun and RustingStrata @warm, from their console logs. Those entries hold the medians as
printed (rounded) and no per-run values; "rebuilt_from" marks them. matrix.md survived and was written from the originals.
"""
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
base = subprocess.run(["git", "show", "a9b980f:./matrix.json"], capture_output=True, check=True).stdout
data = json.loads(base.decode("utf-8"))
NUM = r"([\d.,]+|-)"


def num(s):
    return None if s == "-" else float(s.replace(",", ""))


def parse(path, entry):
    mode = None
    for ln in open(path, encoding="utf-8-sig"):
        ln = ln.rstrip()
        if m := re.match(r"=== (\S+)\s+\(VRAM used before load: (\d+) MiB", ln):
            entry["vram_used_before_mib"] = int(m[2])
        elif m := re.match(r"ready in ([\d.]+)s: (\S+)\s+VRAM used (\d+) MiB, RAM free (\d+) MiB", ln):
            entry.update(load_s=float(m[1]), model=m[2], vram_used_after_load_mib=int(m[3]),
                         after_load={"ram_free_mib": int(m[4])})
        elif m := re.match(r"--- (?:reasoning )?(\w+)", ln):
            mode = m[1]
        elif m := re.match(rf"(\w+)\s+{NUM}\s+{NUM}\s+(\d+%|-)?\s+([\d.]+)\s+(\d+)\s+(\d+|-)?\s+(\d+)\s+(\d+)\s+(\d+)\s*(.*)", ln):
            name = m[1]
            med = {"server_tps": num(m[3]), "ttft_s": float(m[5]), "tokens": int(m[6]),
                   "draft_accept": int(m[4][:-1]) / 100 if m[4] and m[4] != "-" else None,
                   "reasoning_tokens": int(m[7]) if m[7] and m[7] != "-" else None,
                   "gpu": {"util_avg": float(m[8]), "power_avg_w": float(m[9]), "mem_max_mib": float(m[10])}}
            if name.startswith("prefill"):
                med.update(prefill_tps=num(m[2]), server_prompt_tps=med.pop("server_tps"), prompt_tokens=med.pop("tokens"))
                entry.setdefault("prefill", {})[name] = {"runs": [], "median": med}
                continue
            med["decode_tps"] = num(m[2])
            if p := re.search(r"(\d)/(\d) parse", m[11]):
                med["parses"] = int(p[1])
            if t := re.search(r"(\d+)s total", m[11]):
                med["total_s"] = float(t[1])
                med["e2e_tps"] = round(med["tokens"] / med["total_s"], 1)
            if r := re.search(r"read ([\d,]+) tok at ([\d,]+) tok/s", m[11]):
                med.update(prompt_tokens=int(num(r[1])), read_tps=num(r[2]))
            entry.setdefault(f"reasoning_{mode}", {})[name] = {"runs": [], "median": med}
        elif m := re.match(rf"math500\s+(\d+)/(\d+) right \([\d.]+%\), write {NUM} tok/s \(median\), ([\d,]+) tokens in (\d+)s "
                           rf"\({NUM} tok/s overall\), (\d+) hit max_tokens, (\d+) failed", ln):
            entry.setdefault(f"evals_{mode}", {})["math500"] = {
                "problems": int(m[2]), "correct": int(m[1]), "accuracy": int(m[1]) / int(m[2]),
                "tokens_total": int(num(m[4])), "wall_s": float(m[5]), "tokens_per_wall_s": num(m[6]),
                "hit_max_tokens": int(m[7]), "failed_requests": int(m[8]), "median": {"decode_tps": num(m[3])}, "items": []}
    return entry


first = data["results"]["l0xre:h2h"]
data["results"]["l0xre:h2h@first-run-stopped"] = first
for key, log in (("l0xre:h2h", "console-l0xre-2.log"), ("rstrata:h2h@warm", "console-rstrata-warm.log")):
    cfg = (first if key.startswith("l0xre") else data["results"]["rstrata:h2h"])["config"]
    data["results"][key] = parse(log, {"rebuilt_from": f"{log} (medians as printed; per-run values lost)", "config": cfg})
data["note"] = "Runs from 2026-12-14 23:26 on (all but llamacpp:h2h) ran while the PC was in Modern Standby."
with open("matrix.json.tmp", "w") as f:
    json.dump(data, f, indent=2)
os.replace("matrix.json.tmp", "matrix.json")
for k, v in data["results"].items():
    print(k, {w: r["median"]["decode_tps"] for w, r in (v.get("reasoning_off") or {}).items()}, list(v.get("prefill") or {}))
