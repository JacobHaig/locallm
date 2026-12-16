"""Build Betelgeuse (a llama.cpp fork) from source for this GPU (sm_120). Once; Windows only (see install_cuda13_toolkit in common.py).

Betelgeuse's Windows release zips are built for sm_86 only, so this builds the pinned tag ("betelgeuse-src" in
config/pins.json):
  1. Fetches the pinned CUDA 13.0.2 toolkit into <LOCALLM_HOME>/toolchain (shared with build_basalt.py).
  2. Checks the tag out into <LOCALLM_HOME>/src/betelgeuse and changes the one line that pins the llama target's own CUDA
     files to sm_86 (src/CMakeLists.txt; upstream issue #2) to 120a-real.
  3. Builds bel-server and bel-cli as the release workflow does (.github/workflows/betelgeuse-release.yml), with
     CMAKE_CUDA_ARCHITECTURES=120a-real and Visual Studio 2022 Build Tools.
  4. Copies them plus the toolkit's CUDA 13.0.2 runtime and cuBLAS DLLs to <LOCALLM_HOME>/runtime/betelgeuse-<sha>.

  python scripts/build_betelgeuse.py         (make build-betelgeuse)
  python scripts/serve.py --stack betelgeuse  # uses the newest runtime/betelgeuse-<sha> folder
"""

import argparse
import glob
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

PINNED = "set_target_properties(llama PROPERTIES CUDA_ARCHITECTURES 86)"


def main():
    src = c.PINS["runtimes"]["betelgeuse-src"]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--commit", default=src["commit"])
    p.add_argument("--jobs", type=int, default=12)
    p.add_argument("--reconfigure", action="store_true")
    a = p.parse_args()

    cuda = c.install_cuda13_toolkit()
    env = c.msvc_env(cuda)
    d, build = os.path.join(c.HOME, "src", "betelgeuse"), os.path.join(c.HOME, "build", "betelgeuse")
    head = c.checkout(src, d, a.commit)
    cm = os.path.join(d, "src", "CMakeLists.txt")
    with open(cm, encoding="utf-8", newline="") as f:
        text = f.read()
    if PINNED not in text:
        c.die("src/CMakeLists.txt no longer pins the llama target to sm_86; check the patch")
    with open(cm, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(PINNED, PINNED.replace("86)", "120a-real)")))
    c.ok(f"source at {head} ({src['tag']}), llama target patched to sm_120a")

    c.cmake_build(d, build, [f"-DBETELGEUSE_VERSION={src['tag']}", "-DLLAMA_BUILD_IS_DEV=OFF", "-DGGML_CUDA=ON",
                             "-DGGML_CUDA_FA=ON", "-DGGML_CUDA_GRAPHS=ON", "-DCMAKE_CUDA_ARCHITECTURES=120a-real",
                             "-DLLAMA_BUILD_INKLING2_ENGINE=OFF", "-DLLAMA_BUILD_SERVER=ON", "-DLLAMA_BUILD_TESTS=OFF",
                             "-DLLAMA_BUILD_EXAMPLES=OFF", "-DLLAMA_BUILD_UI=OFF", "-DLLAMA_USE_PREBUILT_UI=OFF"],
                  a.jobs, env, a.reconfigure, targets=["bel-server", "bel-cli"])

    dest = os.path.join(c.RUNTIME, f"betelgeuse-{head[:7]}")
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.makedirs(os.path.join(dest, "bin"))
    files = [f for f in glob.glob(os.path.join(build, "bin", "*")) if f.endswith((".exe", ".dll"))]
    for dll in ("cudart64_13.dll", "cublas64_13.dll", "cublasLt64_13.dll"):
        files += glob.glob(os.path.join(cuda, "bin", "**", dll), recursive=True)[:1] or c.die(f"{dll} not in {cuda}")
    for f in files:
        shutil.copy2(f, os.path.join(dest, "bin"))
    with open(os.path.join(dest, "locallm-build.json"), "w", encoding="ascii") as f:
        json.dump({"repo": src["repo"], "tag": src["tag"], "commit": head,
                   "patch": "src/CMakeLists.txt: llama CUDA_ARCHITECTURES 86 -> 120a-real", "cuda_architectures": "120a-real",
                   "toolkit": c.PINS["runtimes"]["cuda13-toolkit"]["version"],
                   "built": time.strftime("%Y-%m-%dT%H:%M:%S")}, f, indent=2)
    c.ok(f"runtime -> {dest}")
    c.run([os.path.join(dest, "bin", "bel-server.exe"), "--list-devices"])


if __name__ == "__main__":
    main()
