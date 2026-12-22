"""Make Strata's run config for one mode, so `serve.py --stack strata` can serve it in the foreground. Once per mode.

Strata (Niko1221/Strata, in <LOCALLM_HOME>/runtime/strata) builds its run config inside `strata launch`, which starts a
background server. This script:
  1. hard-links the pinned pack (config/pins.json "strata-balanced-v3" or "strata-compact-v3") into the layout and names
     Strata looks for (<LOCALLM_HOME>/models/strata/models/qwen4-35b-a3b/), so nothing is downloaded or copied;
  2. runs `strata launch` once (vision off, MTP on, one request at a time, no tuning, this computer only, no API key) and
     waits until it serves; it downloads the engine for this card the first time;
  3. copies the run config it wrote to <LOCALLM_HOME>/runtime/strata/run-<build>-<mode>-<version>.json and stops it.
The GPU and ~15 GiB of free RAM are needed while it runs; don't run it during a test.

  python scripts/strata_setup.py --mode long               # 256K context, int8 KV
  python scripts/strata_setup.py --mode fast               # 64K context, int8 KV
  python scripts/strata_setup.py --build compact --mode long
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mode", choices=("fast", "long"), default="long")
    p.add_argument("--build", choices=("balanced", "compact"), default="balanced")
    p.add_argument("--kv", default="int8")
    p.add_argument("--port", type=int, default=8090)
    p.add_argument("--runtime", default="strata", help="a Strata pin: strata (v0.2.32), strata-v0.2.37, strata-v0.2.31")
    a = p.parse_args()

    rt = c.PINS["runtimes"].get(a.runtime, {})
    if not a.runtime.startswith("strata") or "terminal" not in rt:
        c.die(f"no Strata pin '{a.runtime}' in config/pins.json")
    pin_name, title = f"strata-{a.build}-v3", a.build.title()
    data = os.path.join(c.MODELS, "strata")
    dst = os.path.join(data, "models", "qwen4-35b-a3b")
    os.makedirs(dst, exist_ok=True)
    for name, link in {f"Qwen4-35B-A3B-{title}-v3.strata": f"Qwen4-35B-A3B-{title}.strata",
                       "Qwen4-35B-A3B-PLE-Q4.gguf": "Qwen4-35B-A3B-PLE-Q4.gguf",
                       "Qwen4-35B-A3B-MTP-ptq-e45bb9529f2e.strata": "Qwen4-35B-A3B-MTP.strata"}.items():
        if name not in c.PINS["models"][pin_name]["files"]:
            c.die(f"{pin_name} has no pinned file {name}")
        src = os.path.join(c.MODELS, pin_name, name)
        if not os.path.exists(src):
            c.die(f"missing {src}. Run: python scripts/install.py --stack strata --model {pin_name}")
        if not os.path.exists(os.path.join(dst, link)):
            os.link(src, os.path.join(dst, link))
            c.ok(f"linked {link}")

    root = os.path.join(c.RUNTIME, "strata")
    d = os.path.join(root, "terminal", rt["terminal"])
    python = os.path.join(d, "python", *(["python.exe"] if c.WIN else ["bin", "python3"]))
    if not os.path.exists(python):
        c.die(f"{python} is not installed. Run: python scripts/install.py --stack strata")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}  # as bin/strata.cmd does
    env |= {"STRATA_COMPONENTS_DIR": os.path.join(root, rt["components"]), "PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1"}
    strata = [python, os.path.join(d, "strata.py")]
    preset = f"locallm-{a.build}-{a.mode}-{rt['version']}".replace(".", "-")  # Strata turns dots into dashes
    state = os.path.join(os.environ["LOCALAPPDATA"], "Strata") if c.WIN else \
        os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "strata")
    cfg = os.path.join(state, "launch", preset + ".json")  # beside it: <preset>.choices.json, the answers given to launch

    context = "256k" if a.mode == "long" else "64k"
    c.step(f"strata launch: {title}, {context}, {a.kv} KV (preset {preset})")
    t0 = time.time()
    r = subprocess.run([*strata, "launch", "--family", "qwen4-35b-a3b", "--model", a.build, "--data-dir", data, "--context",
                        context, "--kv", a.kv, "--vision", "off", "--mtp", "on", "--parallel", "1", "--tune", "skip",
                        "--access", "local", "--port", str(a.port), "--no-api-key", "--no-tui", "--yes", "--restart",
                        "--save-preset", preset], env=env)
    try:
        if r.returncode:
            c.die(f"strata launch exited {r.returncode}")
        if not os.path.exists(cfg) or os.path.getmtime(cfg) < t0 - 5:
            c.die(f"no new run config {cfg}")
        with open(cfg, encoding="utf-8-sig") as f:
            if not json.load(f).get("args"):
                c.die(f"{cfg} has no engine args: not a run config")
        out = os.path.join(root, f"run-{a.build}-{a.mode}-{rt['version']}.json")
        shutil.copyfile(cfg, out)
        c.ok(f"run config -> {out}")
    finally:
        subprocess.run([*strata, "launch", "--stop", "--preset", preset], env=env)


if __name__ == "__main__":
    main()
