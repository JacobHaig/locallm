# Dependencies

**The short answer.** To install and run a model you need an NVIDIA card with its driver, Python 3.12 or newer, `curl`
and `uv`. GNU make is what the `make` commands run, and you can call the scripts directly instead. The scripts use only Python's
standard library, so there is nothing to `pip install`. Everything else (engines, their CUDA libraries, their Python
environments, models) is downloaded by the repo into `%LOCALAPPDATA%\locallm` (Linux: `~/.local/share/locallm`, or
`LOCALLM_HOME`), pinned in [`config/pins.json`](config/pins.json) with its SHA-256 and checked after download. Nothing is
installed system-wide, and no service or startup task is created.

`make check` (`scripts/doctor.py`) reports which of these it finds.

## What you install yourself

| Program | Needed for | Required? | Windows | Linux |
|---|---|---|---|---|
| NVIDIA driver 580 or newer | every engine (CUDA 13) | **yes** | nvidia.com, or Windows Update | the distribution's `nvidia-driver-580` or newer |
| Python 3.12 or newer | every script | **yes** | python.org or `winget install Python.Python.3.14` | the distribution's `python3` (Ubuntu 24.04: 3.12) |
| `curl` | downloading engines and CUDA libraries (resumable) | **yes** | built into Windows 10 and 11 | `apt install curl` |
| `uv` | Basalt's Python server and qwen4_fast's: their own environments, pinned by each engine's `uv.lock`. Also the fallback for `hf` | **yes** for Basalt | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) | same |
| GNU make | the `make` commands (the scripts also run without it) | no | `gmake` from [Strawberry Perl](https://strawberryperl.com/), or `mingw32-make` | `apt install make` |
| `hf` (Hugging Face CLI) | model downloads (resumable) | no: without it the repo runs it through `uvx --from huggingface_hub[cli]` | `uv tool install huggingface_hub[cli]` | same |
| `git` | building Basalt main or Betelgeuse from source | only for source builds | [git-scm.com](https://git-scm.com/) | `apt install git` |
| Visual Studio 2022 Build Tools, C++ x64 | building Basalt main or Betelgeuse from source (cl, CMake, Ninja come with it) | only for source builds, Windows only | [visualstudio.microsoft.com](https://visualstudio.microsoft.com/visual-cpp-build-tools/) | not supported yet |
| Claude Code (`claude`) | `make claude`: Claude Code on the local server | no | [claude.com/claude-code](https://claude.com/claude-code) | same |
| GitHub CLI (`gh`) | `scripts/save_reports.py` only (old PR comments) | no | `winget install GitHub.cli` | `apt install gh` |
| WSL with Ubuntu 24.04 | checking the Linux paths from Windows | no | `wsl --install -d Ubuntu-24.04` | – |

Programs that come with the system and are only read from: `nvidia-smi` (with the driver), `typeperf` (Windows: GPU
memory per process for `make check` and the VRAM-hold check). The disk counters come from the system without a program:
Windows' disk-performance query on the volume (no admin) and, on Linux, `/sys/dev/block`. No system-wide CUDA toolkit is used: the repo downloads the CUDA 13 runtime libraries
it needs, and for source builds the CUDA 13.0.2 compiler as NVIDIA's redistributable archives
(`<LOCALLM_HOME>/toolchain`).

## What the repo downloads for you

| Engine (`make install-<engine>`) | What comes down | Its own dependencies (handled by the repo) | GPU |
|---|---|---|---|
| `basalt` | the release zip (~95 MB) and a pack (STQ 2.5 v3, 26.5 GB; NVFP4, 34.4 GB, for the `-ssd` presets) | a Python 3.12 environment from its `uv.lock` (jinja2, numpy, pillow, psutil, pypdf, pyyaml, regex, tqdm and their dependencies); CUDA 13 runtime libraries | RTX 50 series (Blackwell) only |
| `strata` | its control program (with its own Python) and Balanced pack (34 GB); `strata launch` fetches its engine from Strata's signed feed | none beyond that | RTX 20 series and newer |
| `llamacpp` | the CUDA 13.5 build and the UD-IQ4_XS GGUF (32 GB) | CUDA 13 runtime libraries | any CUDA 13 card |
| `betelgeuse` | the GGUF files; its engine is built from source at the v0.10.0-era commit c4a4d2f (`make build-betelgeuse`). The v0.10.1 release is pinned but crashes on an RTX 5080 | git, Visual Studio 2022 Build Tools, CUDA 13.0.2 redistributables | source build: RTX 50; the release zip holds RTX 30 code that the driver compiles for newer cards at the first start |
| `rstrata` (RustingStrata), `l0xre` (L0xRE-Runtime) | one program (RustingStrata) or archive (L0xRE: the build for the card's generation, RTX 30 / 40 / 50), plus the GGUF | NVRTC from the CUDA 13.0.2 redistributables (RustingStrata) | as their releases say |
| `flyx` (FLYX) | one zip (66 MB, `bin/flyx.exe` with the CUDA runtime linked in), plus the GGUF | none | RTX 30 / 40 / 50 (sm_80, sm_89, sm_120) |
| `qwen4fast` | its binaries and the tag's source (for its server), plus its IQ3_XXS track | a Python 3.12 environment (tokenizers, jinja2) via uv | RTX 30 series and newer |

`make versions` shows every engine's pinned versions against its newest release; `make pin-<engine> VERSION=latest` pins a
new one and `make pin-model ARGS="--hf REPO --files FILE --name NAME"` a model, both with the SHA-256 their hosts publish.

## Hardware

An NVIDIA card is required; no engine here runs on AMD, Intel or Apple GPUs yet. How much VRAM and RAM a model needs, and
which model fits which machine without reading weights from the SSD, is in [docs/GUIDE.md](docs/GUIDE.md) and
[docs/BENCHMARKS.md](docs/BENCHMARKS.md). Disk: 40 GB free for one engine and its model; models live outside the repo
(which may sit in a synced folder such as OneDrive).

## Operating systems

Windows 11 is what this repo is built and measured on. Linux (Ubuntu 24.04) runs the scripts, installs and dry runs, and
has pinned Linux builds of Basalt, llama.cpp and Strata; serving a model on Linux hasn't been measured yet. macOS is not
supported: the engines here are CUDA-only.
