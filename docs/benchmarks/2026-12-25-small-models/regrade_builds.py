"""Re-check the saved coding answers of this run with bench.py's current check and put the result into matrix.json. An answer that was all thinking left an
empty file, which counted as a program that parses until 2026-12-25 02:46 (the game: until 05:36). Run it only while no benchmark writes here.

  python docs/benchmarks/2026-12-25-small-models/regrade_builds.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import bench  # noqa: E402
import common  # noqa: E402
import matrix  # noqa: E402

if common.server_pids():
    common.die("a server of this repo is running: a benchmark may be writing matrix.json")
path = os.path.join(HERE, "matrix.json")
with open(path, encoding="utf-8") as f:
    data = json.load(f)
for config, result in data["results"].items():
    for mode in ("off", "on"):
        for task, r in (result.get(f"reasoning_{mode}") or {}).items():
            if task not in (*bench.BUILDS, "game") or not isinstance(r, dict):
                continue
            for i, one in enumerate(r["runs"], 1):
                kind = "py" if task == "game" else bench.BUILDS[task][0]
                name = f"{'snake3d' if task == 'game' else task}-{config.replace(':', '-').replace('@', '_')}-reason-{mode}-run{i}.{kind}"
                with open(os.path.join(HERE, "games", name), encoding="utf-8") as f:
                    code = f.read()
                new = (bench.check_game(code) if task == "game" else bench.check_build(task, code))[1]["parses"]
                if new != one["parses"]:
                    print(f"{config} reasoning {mode} {task} run {i}: {one['parses']} -> {new} ({len(code)} characters, {one['tokens']} tokens)")
                    one["parses"] = new
            r["median"]["parses"] = sum(one["parses"] for one in r["runs"])
matrix.save_json(data, path)
matrix.write_md(data, os.path.join(HERE, "matrix.md"))
