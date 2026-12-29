"""Install an engine and its model, pinned in config/pins.json and hash-checked. Run again any time: finished work is skipped.

  python scripts/install.py --preset daily                 # what `make install` does: everything `make daily` runs
  python scripts/install.py --stack basalt                 # the newest pinned Basalt + the STQ 2.5 v3 pack, 26.5 GB
  python scripts/install.py --stack basalt --version v0.8.0 --skip-model     # another pinned version, engine only
  python scripts/install.py --model basalt-nvfp4           # the stock NVFP4 pack, 34.4 GB: for the *-ssd presets
  python scripts/install.py --stack llamacpp               # llama.cpp + Unsloth UD-IQ4_XS GGUF
  python scripts/install.py --stack betelgeuse --version v0.10.0   # its two GGUF files; the engine: build_betelgeuse.py
  python scripts/install.py --stack betelgeuse             # v0.10.1's release archive (CUDA 12.4, PTX) and the GGUF files
  python scripts/install.py --stack strata                 # the newest Strata + its Balanced pack; then strata_setup.py
  python scripts/install.py --stack rstrata | l0xre | qwen4fast | fermion

Versions are the runtime pins whose "stack" names the engine (`make versions`); scripts/pin.py adds one.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

import serve  # noqa: E402
import start  # noqa: E402

ENGINES = {k: v for k, v in c.PINS["engines"].items() if not k.startswith("_")}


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


def qwen4fast(_pin):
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


def archive(pin):
    """An engine that is one archive: unpacked to runtime/<pin>, which serve.py --runtime <pin> runs."""
    c.step(f"{pin} {c.PINS['runtimes'][pin]['version']}")
    c.install_archive(pin, os.path.join(c.RUNTIME, pin))


def llamacpp(pin):
    archive(pin)
    c.add_cuda13_to_path()
    c.run([os.path.join(c.RUNTIME, pin, c.exe("llama-server")), "--version"])


prism = llamacpp
rstrata = l0xre = archive


def betelgeuse(pin):
    # The default (v0.10.0) runs here only built from source (make build-betelgeuse): its release zips hold sm_86 code and
    # PTX that only driver 620+ compiles. Other pins are release archives whose PTX this driver compiles for sm_120.
    if pin != c.default_pin("betelgeuse"):
        archive(pin)


def flyx(pin):
    archive(pin)
    c.run([c.flyx_exe(os.path.join(c.RUNTIME, pin)), "--version"])


def fermion(name):
    pin, d = c.PINS["runtimes"][name], os.path.join(c.RUNTIME, name)
    c.step(f"Fermion runtime {pin['version']}")
    if c.read_stamp(d) == pin["sha256"]:
        c.ok(f"{d} already there")
        return
    need_uv("Fermion's runtime")
    wheels = [c.download(c.platform_pin(pin, name)), *([c.download(pin["cublas"])] if c.WIN else [])]
    c.run(["uv", "python", "install", pin["python"], "--install-dir", os.path.join(d, "python"), "--no-bin", *(["--no-registry"] if c.WIN else [])])
    c.run(["uv", "pip", "install", "--python", c.own_python(d), "--break-system-packages", "--exclude-newer", pin["deps_before"], *wheels])
    c.write_stamp(d, pin["sha256"])


def strata(name):
    # The control archive carries its own Python; `strata launch` (strata_setup.py) fetches the engine for this card from
    # the release's signed feed.
    pin = c.PINS["runtimes"][name]
    d = os.path.join(c.RUNTIME, "strata", "terminal", pin["terminal"])
    c.step(f"Strata {pin['version']}")
    if os.path.exists(os.path.join(d, "strata.py")):
        c.ok(f"{d} already there")
    else:
        c.install_archive(name, d)


def preset_target(name):
    """(engine, pin) a start.py preset runs."""
    opts = start.PRESETS[name].options
    stack = opts[opts.index("--stack") + 1] if "--stack" in opts else "basalt"
    return stack, opts[opts.index("--runtime") + 1] if "--runtime" in opts else c.PINS["engines"][stack]["default"]


def preset_model(name):
    """The model a start.py preset names (`low-ram-ssd`: the NVFP4 pack), or None for the engine's own."""
    opts = start.PRESETS[name].options
    return opts[opts.index("--model") + 1] if "--model" in opts else None


def next_step(stack, pin, model=None, preset=None):
    """What to run after installing this engine version (and this model, when it isn't the engine's own)."""
    presets = [preset] if preset else [] if model else [n for n in start.PRESETS if preset_target(n) == (stack, pin) and not preset_model(n)]
    run = (f"make {presets[0]}" + (f" (or {', '.join(presets[1:])})" if presets[1:] else "") if presets
           else f"python scripts/serve.py --stack {stack} --runtime {pin}" + (f" --model {model}" if model else ""))
    build = "make build-betelgeuse (once), then " if pin == c.default_pin(stack) else ""
    before = {"betelgeuse": build, "strata": f"python scripts/strata_setup.py --mode long --runtime {pin} (once per context size), then "}
    return before.get(stack, "") + run


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stack", choices=ENGINES, default="basalt", help="the engine")
    p.add_argument("--version", default="latest", help="a pinned version of it (default: the newest pinned)")
    p.add_argument("--preset", choices=start.PRESETS, help="install what this start.py preset runs (engine and model)")
    p.add_argument("--model", help="a model in config/pins.json instead of the engine's own")
    p.add_argument("--skip-model", action="store_true")
    a = p.parse_args()
    if a.model and a.model not in c.PINS["models"]:
        c.die(f"unknown model '{a.model}'. Known: {', '.join(c.PINS['models'])}")
    stack, pin = preset_target(a.preset) if a.preset else (a.stack, c.resolve_pin(a.stack, a.version))
    a.model = a.model or (preset_model(a.preset) if a.preset else None)

    c.step(f"LOCALLM_HOME = {c.HOME}")
    for d in (c.RUNTIME, c.MODELS):
        os.makedirs(d, exist_ok=True)
    if stack != "strata":
        c.step("CUDA 13 runtime libraries")  # a system-wide CUDA toolkit is not used
        c.install_archive("cuda13", c.CUDA13)
    globals()[stack](pin)
    for m in [] if a.skip_model else [a.model, *(serve.GGUF_DRAFTER.get(a.model) or ())[:1]] if a.model else ENGINES[stack]["models"]:
        c.ok(f"model ready: {c.install_model(m)}")
    print(f"\nNext: {next_step(stack, pin, a.model, a.preset)}")


if __name__ == "__main__":
    main()
