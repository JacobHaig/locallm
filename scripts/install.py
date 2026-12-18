"""Install an engine and its model, pinned in config/pins.json and hash-checked. Run again any time: finished work is skipped.

  python scripts/install.py --runtime-pin basalt-v0.8.0    # what `make install` does: the daily presets' engine + model
  python scripts/install.py                                # Basalt v0.7.3 + stock NVFP4 pack, 34.4 GB
  python scripts/install.py --model basalt-stq-3.0         # STQ 3.0 bpw pack, 28.5 GB: less disk, slower, less accurate
  python scripts/install.py --stack llamacpp               # llama.cpp + Unsloth UD-IQ4_XS GGUF
  python scripts/install.py --stack betelgeuse             # its two GGUF files; the engine comes from build_betelgeuse.py
  python scripts/install.py --stack strata                 # Strata + its Balanced pack; then strata_setup.py
  python scripts/install.py --stack qwen4fast              # chenwainuo/qwen4_fast + IQ3_XXS track
  python scripts/install.py --skip-model                   # engine only (about 1 GB)
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

MODELS = {"basalt": ["basalt-nvfp4"], "llamacpp": ["gguf-iq4xs"], "qwen4fast": ["qwen4fast-iq3xxs"],
          "betelgeuse": ["gguf-iq4xs", "gguf-dflash2-sagittarius"], "strata": ["strata-balanced-v3"],
          "rstrata": ["gguf-iq4xs"], "l0xre": ["gguf-iq4xs", "gguf-dflash2-l0xre"]}


def need_uv(what):
    if not shutil.which("uv"):
        c.die(f"{what} needs uv: https://docs.astral.sh/uv/getting-started/installation/")


def venv_python(d):
    return os.path.join(d, ".venv", *(["Scripts", "python.exe"] if c.WIN else ["bin", "python"]))


def basalt(pin):
    if not pin.startswith("basalt") or "url" not in c.PINS["runtimes"].get(pin, {}):
        c.die(f"no Basalt release pin '{pin}' in config/pins.json")
    d = os.path.join(c.RUNTIME, pin)
    c.step(f"Basalt {c.PINS['runtimes'][pin]['version']}")
    c.install_archive(pin, d)
    # `basalt serve` runs a Python server as a child, from <archive>/.venv when present (its docs/platforms.md).
    need_uv("Basalt")
    c.step("Python 3.12 environment for the Basalt server")
    if os.path.exists(os.path.join(d, "uv.lock")):  # v0.8.0 on
        c.run(["uv", "sync", "--locked", "--python", "3.12"], cwd=d)
    else:
        if not os.path.exists(venv_python(d)):
            c.run(["uv", "venv", "--python", "3.12", ".venv"], cwd=d)
        c.run(["uv", "pip", "install", "--python", venv_python(d), "-r", "requirements.txt"], cwd=d)
    c.add_cuda13_to_path()
    c.step("Smoke test: engine version and GPU detection")
    engine = os.path.join(d, "bin", c.exe("basalt"))
    c.run([engine, "--version"], cwd=d)
    r = subprocess.run([engine, "--gpu-plan"], cwd=d, capture_output=True, text=True)
    try:
        plan = json.loads(r.stdout)
    except ValueError:
        c.die(f"basalt --gpu-plan: {(r.stdout + r.stderr).strip()[:500]}")
    if plan.get("error") or plan.get("visible_count", 0) < 1:
        c.die(f"Basalt cannot see a GPU: {plan.get('error')}")
    c.ok("Basalt sees: " + ", ".join(card["name"] for card in plan["cards"]))


def qwen4fast(_):
    # Engine binaries (CUDA 12 libraries inside) go next to tools/serve.py from the same tag, where serve.py looks for them.
    binaries, d = os.path.join(c.RUNTIME, "qwen4fast-bin"), os.path.join(c.RUNTIME, "qwen4fast")
    c.step(f"qwen4_fast {c.PINS['runtimes']['qwen4fast']['version']}")
    c.install_archive("qwen4fast", binaries)
    c.install_archive("qwen4fast-src", d)
    for f in os.listdir(binaries):
        if f.endswith((".exe", ".dll")):
            shutil.copy2(os.path.join(binaries, f), d)
    need_uv("qwen4_fast's server")
    if not os.path.exists(venv_python(d)):
        c.run(["uv", "venv", "--python", "3.12", ".venv"], cwd=d)
    c.run(["uv", "pip", "install", "--python", venv_python(d), "tokenizers", "jinja2"], cwd=d)
    c.step("Smoke test: GPU detection")
    r = subprocess.run([os.path.join(d, c.exe("qwen4_fast_iq")), "--help"], cwd=d, capture_output=True, text=True)
    print("\n".join(ln for ln in (r.stdout + r.stderr).splitlines() if "GPU:" in ln))  # it prints to stderr


def llamacpp(_):
    d = os.path.join(c.RUNTIME, "llamacpp")
    c.step(f"llama.cpp {c.PINS['runtimes']['llamacpp']['version']} (CUDA 13.5, native sm_120)")
    c.install_archive("llamacpp", d)
    c.add_cuda13_to_path()
    c.run([os.path.join(d, c.exe("llama-server")), "--version"])


def strata(_):
    # The control archive carries its own Python; `strata launch` (strata_setup.py) fetches the engine for this card from
    # the release's signed feed.
    pin = c.PINS["runtimes"]["strata"]
    d = os.path.join(c.RUNTIME, "strata", "terminal", pin["terminal"])
    c.step(f"Strata {pin['version']}")
    if os.path.exists(os.path.join(d, "strata.py")):
        c.ok(f"{d} already there")
    else:
        c.install_archive("strata", d)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stack", choices=MODELS, default="basalt")
    p.add_argument("--model", help="a model in config/pins.json instead of the stack's own")
    p.add_argument("--skip-model", action="store_true")
    p.add_argument("--runtime-pin", default="basalt", help='Basalt only: a "basalt*" release pin -> runtime/<pin>')
    a = p.parse_args()
    if a.model and a.model not in c.PINS["models"]:
        c.die(f"unknown model '{a.model}'. Known: {', '.join(c.PINS['models'])}")

    c.step(f"LOCALLM_HOME = {c.HOME}")
    for d in (c.RUNTIME, c.MODELS):
        os.makedirs(d, exist_ok=True)
    if a.stack != "strata":
        c.step("CUDA 13 runtime libraries")  # a system-wide CUDA toolkit is not used
        c.install_archive("cuda13", c.CUDA13)
    if a.stack in globals():
        globals()[a.stack](a.runtime_pin)
    for m in [] if a.skip_model else [a.model] if a.model else MODELS[a.stack]:
        c.ok(f"model ready: {c.install_model(m)}")
    basalt_next = {"basalt": "make stable", "basalt-v0.8.0": "make daily"}.get(
        a.runtime_pin, f"python scripts/serve.py --runtime {a.runtime_pin}")
    print({"betelgeuse": "\nNext: make build-betelgeuse (once), then make betelgeuse",
           "strata": "\nNext: make strata-setup (once per context size), then make strata",
           "basalt": f"\nNext: {basalt_next}"}.get(a.stack, f"\nNext: python scripts/serve.py --stack {a.stack}"))


if __name__ == "__main__":
    main()
