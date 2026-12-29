"""Build Basalt from source at a pinned commit, to test main between releases. Windows only (see install_cuda13_toolkit in common.py);
not needed to use Basalt: the releases are what `make daily` runs.

  1. Fetches the CUDA 13.0.2 components Basalt's Windows CI builds with (config/pins.json "cuda13-toolkit", SHA-256
     checked) into <LOCALLM_HOME>/toolchain/cuda-13.0.2. Nothing is installed system-wide.
  2. Checks Basalt out at the pinned commit ("basalt-src") into <LOCALLM_HOME>/src/basalt, optionally reverting commits on
     top (an A/B of one change), and builds it with Visual Studio 2022 Build Tools and the release workflow's options, for
     this GPU (sm_120) and Qwen4 only (qwen4exp), or the model families --models names.
  3. Copies the release archive's file list (Basalt's tools/package_release.py) to
     <LOCALLM_HOME>/runtime/basalt-<short sha>[-<suffix>], beside the release runtimes.

  python scripts/build_basalt.py                                   # main at the pinned commit
  python scripts/build_basalt.py --revert 945cafc --suffix no945   # the same with one commit reverted
  python scripts/build_basalt.py --commit <sha> --models "qwen4exp;inkling2;museglimmer"   # main, three model families
  python scripts/build_basalt.py --source nest-src --models "qwen4exp;museglimmer"   # Nest-LLM, a fork -> runtime/nest-<short sha>
  python scripts/serve.py --runtime basalt-<short sha>             # serve it
"""

import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

PACK = """
import sys, shutil, pathlib
root, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.path.insert(0, str(root / 'tools'))
import package_release
if dest.exists():
    shutil.rmtree(dest)
for srcf, rel, _ in package_release.members(root, True):
    out = dest / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(srcf, out)
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", choices=("basalt-src", "nest-src"), default="basalt-src", help="the pinned repository")
    p.add_argument("--commit", help="default: the pinned one")
    p.add_argument("--revert", action="append", default=[], help="a commit to revert on top (may be repeated)")
    p.add_argument("--suffix", default="")
    p.add_argument("--jobs", type=int, default=12)
    p.add_argument("--reconfigure", action="store_true")
    p.add_argument("--models", default="qwen4exp", help='model families, ";"-separated (Basalt\'s cmake/models.cmake), or all')
    a = p.parse_args()
    src, repo = c.PINS["runtimes"][a.source], a.source.removesuffix("-src")

    env = c.msvc_env(c.install_cuda13_toolkit())
    d = os.path.join(c.HOME, "src", repo)
    head = c.checkout(src, d, a.commit or src["commit"], keep=["bin"])
    for r in a.revert:
        c.step(f"Reverting {r}")
        if subprocess.run(["git", "-C", d, "-c", "user.name=locallm", "-c", "user.email=locallm@localhost", "revert",
                           "--no-edit", r]).returncode:
            subprocess.run(["git", "-C", d, "revert", "--abort"])
            c.die(f"git revert {r} failed")
    name = f"{repo}-{head[:7]}" + (f"-{a.suffix}" if a.suffix else "")
    c.ok(f"source at {head}" + (f" with {', '.join(a.revert)} reverted" if a.revert else ""))

    c.cmake_build(d, os.path.join(c.HOME, "build", repo),
                  ["-DBUILD_TESTING=OFF", f"-DBASALT_MODELS={a.models}", "-DBASALT_PYTHON_ENV=OFF", "-DBASALT_CUDA_RUNPATH=OFF",
                   "-DCMAKE_CUDA_ARCHITECTURES=120"], a.jobs, env, a.reconfigure)

    dest = os.path.join(c.RUNTIME, name)
    c.run([sys.executable, "-I", "-c", PACK, d, dest])
    # `basalt serve` runs its Python server from <runtime>/.venv; main pins it with pyproject.toml + uv.lock.
    c.step("Python 3.12 environment for the server (uv sync --locked)")
    c.run(["uv", "sync", "--locked", "--python", "3.12", "--quiet"], cwd=dest)
    with open(os.path.join(dest, "locallm-build.json"), "w", encoding="ascii") as f:
        json.dump({"commit": head, "reverted": a.revert, "toolkit": c.PINS["runtimes"]["cuda13-toolkit"]["version"],
                   "built": time.strftime("%Y-%m-%dT%H:%M:%S")}, f, indent=2)
    if a.revert:
        c.run(["git", "-C", d, "checkout", "--quiet", "--force", "--detach", head])
    c.ok(f"runtime -> {dest}")
    print(f"  Serve it: python scripts/serve.py --runtime {name}")


if __name__ == "__main__":
    main()
