"""Shared helpers for the scripts here: paths, pins, pinned downloads, free memory, processes. Standard library only;
Windows and Linux (the Linux side has only been dry-run: no Linux PC with this card here yet).
"""

import csv
import ctypes
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

WIN = os.name == "nt"
if WIN:
    from ctypes import wintypes

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(REPO, "config", "pins.json"), encoding="utf-8") as _f:
    PINS = json.load(_f)

# Engines and models live OUTSIDE the repo: it sits in OneDrive, and syncing or evicting a 28 GB memory-mapped model file
# breaks serving. Override with LOCALLM_HOME (e.g. D:\locallm).
HOME = os.environ.get("LOCALLM_HOME") or os.path.join(
    os.environ.get("LOCALAPPDATA") if WIN else
    os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share"), "locallm")
RUNTIME = os.path.join(HOME, "runtime")
MODELS = os.path.join(HOME, "models")
DOWNLOADS = os.path.join(HOME, "downloads")
CUDA13 = os.path.join(RUNTIME, "cuda13")
API_KEY = os.path.join(HOME, "api-key.txt")  # made by start.py when a server listens beyond this PC

_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
if WIN and _COLOR:
    os.system("")  # turns on ANSI colours in the Windows console
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)


def _say(code, text):
    print(f"\033[{code}m{text}\033[0m" if _COLOR else text, flush=True)


def step(msg):
    _say(36, f"==> {msg}")


def ok(msg):
    _say(32, f"  ok   {msg}")


def warn(msg):
    _say(33, f"  warn {msg}")


def bad(msg):
    _say(31, f"  FAIL {msg}")


def die(msg):
    sys.exit(f"error: {msg}")


def exe(name):
    return name + ".exe" if WIN else name


def run(cmd, **kw):
    """Run a command, stop with its name if it fails."""
    r = subprocess.run(cmd, **kw)
    if r.returncode:
        die(f"{os.path.basename(cmd[0])} {' '.join(map(str, cmd[1:3]))} ... failed (exit {r.returncode})")
    return r


# --- pinned downloads ---------------------------------------------------------------------------------------------------

def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_sha256(path, expected):
    actual = sha256(path)
    if actual != expected.lower():
        die(f"SHA-256 mismatch for {path}\n  expected {expected}\n  actual   {actual}")


def platform_pin(pin, name, sm=None):
    """The pin's download for this system: its own url / sha256 on Windows, the ones under "linux" on Linux. A pin with
    builds per GPU generation ("sm": {"86": {"url", "sha256"}, ...}; the top-level one is for the RTX 50's sm_120) gives
    the newest build of the card's generation at or below it (`sm`, or this PC's card)."""
    if not WIN and "linux" not in pin:
        die(f"{name}: no Linux build pinned in config/pins.json (add \"linux\": {{\"url\", \"sha256\"}})")
    pin = pin if WIN else {**pin, **pin["linux"]}
    if "sm" not in pin:
        return pin
    if sm is None:
        cc = nvidia_smi("compute_cap")
        sm = int(float(cc[0]) * 10) if cc else 120
    same = [int(k) for k in pin["sm"] if int(k) <= sm and int(k) // 10 == sm // 10]
    return {**pin, **pin["sm"][str(max(same))]} if same else pin


def version_key(version):
    """v0.8.0 -> (0, 8, 0), b12977 -> (12977,): the numbers in a version, for "latest"."""
    return tuple(int(n) for n in re.findall(r"\d+", version))


def engine_pins(stack):
    """{pin name: pin} of the runtime pins whose "stack" is this engine, oldest version first."""
    pins = {k: v for k, v in PINS["runtimes"].items() if v.get("stack") == stack}
    return dict(sorted(pins.items(), key=lambda kv: version_key(kv[1]["version"])))


def default_pin(stack):
    """What serve.py runs for an engine when no --runtime is given (pins.json "engines"): the source build under "build" where it has been made, else the release."""
    engine = PINS["engines"][stack]
    built = engine.get("build")
    return built if built and os.path.exists(os.path.join(RUNTIME, built, "locallm-build.json")) else engine["default"]


def flyx_exe(d):
    """FLYX's bin/flyx.exe, at the top of its archive or one folder down."""
    hits = glob.glob(os.path.join(d, "bin", exe("flyx"))) + glob.glob(os.path.join(d, "*", "bin", exe("flyx")))
    return hits[0] if hits else os.path.join(d, "bin", exe("flyx"))


def own_python(d):
    """The Python that `uv python install --install-dir <d>/python` put into a runtime folder. A virtual environment won't do on Windows: its python.exe
    starts the real one from the user's profile, where server_pids() doesn't look."""
    hits = glob.glob(os.path.join(d, "python", "cpython-*", *(["python.exe"] if WIN else ["bin", "python3"])))
    return hits[0] if hits else os.path.join(d, "python", exe("python"))


def resolve_pin(stack, version="latest"):
    """The pin name for an engine's version ("latest": the newest pinned), or stop with the versions there are."""
    pins = engine_pins(stack)
    if not pins:
        die(f"no pinned versions of {stack}. Engines: {', '.join(k for k in PINS['engines'] if not k.startswith('_'))}")
    if version in ("", "latest"):
        return list(pins)[-1]
    for name, pin in pins.items():
        if pin["version"].lstrip("v") == version.lstrip("v"):
            return name
    die(f"{stack} {version} is not pinned. Pinned: {', '.join(p['version'] for p in pins.values())}. "
        f"Add it with: make pin-{stack} VERSION={version}")


def download(pin):
    """Fetch a pinned archive into the download cache (curl resumes), check its hash, return its path. Each hash has its
    own folder: two versions with one file name (RustingStrata's rustingstrata-windows-x86_64.exe) would otherwise share a
    path, and curl would resume one version onto the other."""
    name = pin["url"].rsplit("/", 1)[-1]
    path = os.path.join(DOWNLOADS, pin["sha256"][:16], name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = os.path.join(DOWNLOADS, name)  # the cache before 2026-12-22: keep a file that is this version
    if os.path.isfile(old) and not os.path.exists(path) and sha256(old) == pin["sha256"]:
        os.replace(old, path)
    if not (os.path.exists(path) and sha256(path) == pin["sha256"]):
        step(f"Downloading {pin['url']}")
        run(["curl", "-L", "--fail", "--retry", "3", "-C", "-", "-o", path, pin["url"]])
    check_sha256(path, pin["sha256"])
    return path


def unpack(archive, dest):
    """Unpack into an emptied folder; a single top-level folder in the archive is flattened."""
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    if not re.search(r"\.(zip|tar|tgz|gz|xz|bz2|zst)$", archive):  # a release that is one program: named without its platform
        prog = os.path.join(dest, re.sub(r"[-_](windows|linux|macos|darwin)[-_][^.]*", "", os.path.basename(archive)))
        shutil.copy2(archive, prog)
        os.chmod(prog, 0o755)
        return
    if archive.endswith(".zip"):
        shutil.unpack_archive(archive, dest)
    else:
        shutil.unpack_archive(archive, dest, filter="data")
    top = os.listdir(dest)
    if len(top) == 1 and os.path.isdir(os.path.join(dest, top[0])):
        inner = os.path.join(dest, top[0] + ".unpack")  # a name nothing inside it has
        os.rename(os.path.join(dest, top[0]), inner)
        for n in os.listdir(inner):
            shutil.move(os.path.join(inner, n), os.path.join(dest, n))
        os.rmdir(inner)


def read_stamp(dest):
    p = os.path.join(dest, ".locallm-sha256")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8-sig") as f:
        return f.read().strip()


def write_stamp(dest, value):
    with open(os.path.join(dest, ".locallm-sha256"), "w", encoding="ascii") as f:
        f.write(value)


def install_archive(name, dest):
    pin = platform_pin(PINS["runtimes"][name], name)
    if read_stamp(dest) == pin["sha256"]:
        ok(f"{dest} already at {pin['version']}")
        return
    unpack(download(pin), dest)
    write_stamp(dest, pin["sha256"])
    ok(f"installed {pin['version']} -> {dest}")


def has_ngram_table(name):
    """Whether a pinned model is Qwen4-35B-A3B, the one model here with an n-gram (PLE) table beside its weights. Engines
    refuse their table flags (Basalt's --ple-io) on the others."""
    m = PINS["models"].get(name)
    return m is None or any("qwen4" in f.rsplit("/", 1)[-1].lower() for f in m["files"])


def last_flag(args, flag):
    """The value of the last `flag value` or `flag=value` in an engine's arguments (the engines here take the last), or
    None: last_flag("--ple-io ram --ple-io direct", "--ple-io") is "direct"."""
    found = re.findall(rf"(?<!\S){re.escape(flag)}(?:\s+|=)(\S+)", args)
    return found[-1] if found else None


def table_on_ssd(stack, args, model=None):
    """Where the engine keeps Qwen4's n-gram table as started here: True (read from the SSD per token), False (in RAM, or
    a model with no table), or None (not known for this engine)."""
    if model and not has_ngram_table(model):
        return False
    if stack == "basalt":
        return last_flag(args, "--ple-io") != "ram"  # serve.py passes direct; the last flag wins
    if stack == "betelgeuse":
        return last_flag(args, "--lazy-mode") != "off"  # serve.py passes --lazy-mode on
    if stack == "flyx":
        return last_flag(args, "--ple") in ("disk", "auto")  # serve.py passes --ple host
    if stack in ("llamacpp", "prism", "l0xre"):
        # --lazy-mode defaults to auto: tensors over 4 GiB (the table) are mapped and read on demand, --load-mode none
        # or not (BIBLE B-341). llama.cpp's reads go through PrefetchVirtualMemory, which its own counters never see.
        return last_flag(args, "--lazy-mode") != "off"
    if stack in ("rstrata", "strata"):  # no switch known: 20 KiB of faults (B-344) and 29 KiB of reads a generated token
        return True
    return None


NO_SSD_FLAGS = {  # engine: the flags that keep the n-gram table and the weights in RAM and on the card
    "basalt": ("--ple-io ram",),
    "llamacpp": ("--load-mode none", "--lazy-mode off", "--cache-ram 0"),  # its prompt cache made Windows page (B-342)
    "prism": ("--load-mode none", "--lazy-mode off", "--cache-ram 0"),
    "l0xre": ("--lazy-mode off",),
    "betelgeuse": ("--lazy-mode off",),
}


def no_ssd_args(stack, args, model=None):
    """An engine's arguments with NO_SSD_FLAGS added where they set nothing. A flag that was given stays: serve.py refuses
    the ones that put the table on the SSD (table_on_ssd). Basalt refuses its flag on a model without a table; the others' also
    keep the weights from being mapped, which every model needs."""
    if stack == "basalt" and model and not has_ngram_table(model):
        return args
    return " ".join([*(f for f in NO_SSD_FLAGS.get(stack, ()) if last_flag(args, f.split()[0]) is None), args]).strip()


def lowest_effort(model):
    """What "reasoning off" asks llama.cpp for: its template drops a level it doesn't know and thinks at its highest instead (Muse knows no "none")."""
    return PINS["models"][model].get("lowest_effort", "none")


def model_file(name, prefix=""):
    """Path of a pinned model's main file, or of its file whose name starts with `prefix` (a drafter beside the model) if it has one."""
    files = list(PINS["models"][name]["files"])
    return os.path.join(MODELS, name, *next((f for f in files if prefix and f.startswith(prefix)), files[0]).split("/"))


STALL_S = 300  # a model download that writes nothing for this long is stopped (`hf` hung twice on 2026-12-21)


def folder_bytes(*dirs):
    n = 0
    for d in dirs:
        for r, _, fs in os.walk(d):
            for f in fs:
                try:
                    n += os.path.getsize(os.path.join(r, f))
                except OSError:  # a part file renamed under us
                    pass
    return n


def hf_download(hf, m, files, dest, path):
    """`hf download`, watched: when nothing it writes grows for STALL_S seconds, stop it and fetch what is still missing
    with curl (resumes, retries; the SHA-256 check after it covers both)."""
    proc = subprocess.Popen([*hf, "download", m["repo"], *files, "--revision", m["revision"], "--local-dir", dest])
    watched = [dest, os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "xet")]
    size, since = -1, time.time()
    while proc.poll() is None:
        time.sleep(10)
        now = folder_bytes(*watched)
        if now != size:
            size, since = now, time.time()
        elif time.time() - since > STALL_S:
            warn(f"hf wrote nothing for {STALL_S // 60} minutes: stopping it and fetching with curl")
            proc.kill()
            proc.wait()
    if proc.returncode == 0:
        return
    for f in [f for f in files if not os.path.exists(path(f))]:
        part = path(f) + ".part"
        os.makedirs(os.path.dirname(part), exist_ok=True)
        run(["curl", "-fL", "-C", "-", "--retry", "20", "--retry-delay", "10", "--retry-all-errors", "--speed-limit",
             "100000", "--speed-time", "120", "-o", part, f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/{f}"])
        os.replace(part, path(f))


def install_model(name):
    """Download a pinned model with the Hugging Face CLI (curl if it stalls), then check every file's SHA-256."""
    m = PINS["models"].get(name) or die(f"unknown model '{name}'. Known: {', '.join(PINS['models'])}")
    dest = os.path.join(MODELS, name)
    os.makedirs(dest, exist_ok=True)
    path = lambda f: os.path.join(dest, *f.split("/"))  # noqa: E731
    # A file another installed model pins with the same hash (the n-gram table is shared) is hard-linked, not downloaded.
    for f, want in m["files"].items():
        for other, o in PINS["models"].items():
            for of, h in o["files"].items():
                src = os.path.join(MODELS, other, *of.split("/"))
                if other != name and h == want and os.path.exists(src) and not os.path.exists(path(f)):
                    os.makedirs(os.path.dirname(path(f)), exist_ok=True)
                    os.link(src, path(f))
                    ok(f"linked {f} from {other}")
    missing = [f for f in [*m["files"], *m.get("extra_files", [])] if not os.path.exists(path(f))]
    if missing:
        # On the Windows drive, leave room for the page file: a Basalt start grows it by up to ~20 GB (AGENTS.md)
        system = WIN and os.path.splitdrive(dest)[0].upper() == os.environ.get("SystemDrive", "C:").upper()
        free, need = shutil.disk_usage(dest).free, m["bytes"] + (20 if system else 2) * 2**30
        if free < need:
            die(f"not enough disk on {dest}: {free / 2**30:.1f} GB free, {need / 2**30:.1f} GB needed for '{name}'"
                + (" (its size plus 20 GB for the page file to grow)" if system else "") +
                ". Free space, or set LOCALLM_HOME to another drive.")
        step(f"Downloading {name} ({m['bytes'] / 2**30:.1f} GB) from {m['repo']}@{m['revision'][:8]}")
        hf = [shutil.which("hf")] if shutil.which("hf") else \
            ["uvx", "--from", "huggingface_hub[cli]", "hf"] if shutil.which("uv") else \
            die("need the Hugging Face CLI: 'pip install -U huggingface_hub' or install uv (https://docs.astral.sh/uv/)")
        hf_download(hf, m, missing, dest, path)
    step(f"Verifying SHA-256 of {name} (takes a minute on 30 GB)")
    for f, want in m["files"].items():
        check_sha256(path(f), want)
        ok(f)
    shutil.rmtree(os.path.join(dest, ".cache"), ignore_errors=True)  # what a broken-off download left: 9.2 GB once (BIBLE B-456)
    return dest


# --- CUDA 13 ------------------------------------------------------------------------------------------------------------

def add_cuda13_to_path():
    """The engines' CUDA 13 runtime and cuBLAS, from runtime/cuda13 (or the system's, on Linux)."""
    if WIN:
        if not os.path.exists(os.path.join(CUDA13, "cublas64_13.dll")):
            die(f"CUDA 13 runtime missing in {CUDA13}. Run: make install")
        os.environ["PATH"] = CUDA13 + os.pathsep + os.environ["PATH"]
    elif os.path.isdir(CUDA13):
        old = os.environ.get("LD_LIBRARY_PATH")
        os.environ["LD_LIBRARY_PATH"] = CUDA13 + (os.pathsep + old if old else "")


def install_cuda13_toolkit():
    """CUDA 13.0.2 compiler, headers and libraries for the source builds: NVIDIA's redistributable zips pinned in
    config/pins.json "cuda13-toolkit", merged into one tree under <HOME>/toolchain (nvcc finds nvvm, crt and the headers
    relative to bin/). Re-unpacked when the pinned set changes; nothing is installed system-wide. Returns the folder."""
    if not WIN:
        die("the source builds are set up for Windows only (VS 2022 Build Tools, NVIDIA's Windows zips). On Linux, Basalt "
            "runs from its release build: make install")
    tk = PINS["runtimes"]["cuda13-toolkit"]
    cuda = os.path.join(HOME, "toolchain", "cuda-" + tk["version"])
    stamp = ",".join(c["sha256"] for c in tk["components"].values())
    if read_stamp(cuda) == stamp:
        ok(f"{cuda} already at {tk['version']}")
    else:
        if os.path.exists(cuda):
            shutil.rmtree(cuda)
        os.makedirs(cuda)
        for name, c in tk["components"].items():
            tmp = os.path.join(DOWNLOADS, "unpack-" + name)
            unpack(download(c), tmp)
            shutil.copytree(tmp, cuda, dirs_exist_ok=True)
            shutil.rmtree(tmp)
            ok(f"{name} {c['version']}")
        write_stamp(cuda, stamp)
    if not os.path.exists(os.path.join(cuda, "bin", exe("nvcc"))):
        die(f"nvcc missing in {cuda}")
    return cuda


def msvc_env(cuda):
    """The environment of a Visual Studio 2022 x64 prompt, with the pinned CUDA toolkit in front."""
    vswhere = os.path.join(os.environ["ProgramFiles(x86)"], "Microsoft Visual Studio", "Installer", "vswhere.exe")
    vs = subprocess.run([vswhere, "-version", "[17.0,18.0)", "-products", "*", "-requires",
                         "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                        capture_output=True, text=True).stdout.splitlines()
    if not vs:
        die("Visual Studio 2022 Build Tools with the C++ x64 tools not found")
    bat = os.path.join(vs[0], "VC", "Auxiliary", "Build", "vcvars64.bat")
    out = subprocess.run(f'cmd.exe /s /c ""{bat}" >nul && set"', capture_output=True, text=True).stdout
    env = dict(ln.split("=", 1) for ln in out.splitlines() if "=" in ln[1:])
    if "INCLUDE" not in {k.upper() for k in env}:
        die(f"{bat} set up no compiler environment")
    pathkey = next(k for k in env if k.upper() == "PATH")
    env[pathkey] = os.path.join(cuda, "bin") + os.pathsep + env[pathkey]
    env["CUDA_PATH"] = cuda
    return env


def checkout(src, dest, commit, keep=()):
    """A pinned commit of a git repository (the hash is the integrity check). Returns the full hash."""
    git = ["git", "-C", dest]
    if not os.path.exists(os.path.join(dest, ".git")):
        step(f"Cloning {src['repo']}")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        run(["git", "clone", "--filter=blob:none", "--no-checkout", src["repo"], dest])
    run([*git, "fetch", "--quiet", "--tags", "origin"])
    run([*git, "checkout", "--quiet", "--force", "--detach", commit])
    run([*git, "clean", "-fdxq", *[x for k in keep for x in ("-e", k)]])
    return subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def cmake_build(src, build, options, jobs, env, reconfigure=False, targets=()):
    if reconfigure and os.path.exists(build):
        shutil.rmtree(build)
    cuda = env["CUDA_PATH"].replace("\\", "/")
    cmake = shutil.which("cmake", path=next(v for k, v in env.items() if k.upper() == "PATH")) or die("cmake not found")
    step(f"Configuring {os.path.basename(build)}")
    run([cmake, "-S", src, "-B", build, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", *options, "-DCMAKE_C_COMPILER=cl",
         "-DCMAKE_CXX_COMPILER=cl", f"-DCMAKE_CUDA_COMPILER={cuda}/bin/nvcc.exe", f"-DCUDAToolkit_ROOT={cuda}"], env=env)
    step(f"Building with {jobs} jobs")
    t = time.time()
    run([cmake, "--build", build, "-j", str(jobs), *(["--target", *targets] if targets else [])], env=env)
    ok(f"built in {(time.time() - t) / 60:.1f} min")


# --- memory -------------------------------------------------------------------------------------------------------------

def nvidia_smi(fields):
    """One row of `nvidia-smi --query-gpu`, as a list of strings; [] without an NVIDIA GPU."""
    try:
        r = subprocess.run(["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [x.strip() for x in r.stdout.splitlines()[0].split(",")] if r.returncode == 0 and r.stdout.strip() else []


def gpu_free_mib():
    r = nvidia_smi("memory.free")
    return int(r[0]) if r else -1


def pagefile_used_mib():
    """How much of the page file holds data (Windows: its size times "% Usage"; Linux: swap in use), or None. Data only
    gets there by being written to the disk, so a rise during a run is a lower bound on what paging wrote."""
    if not WIN:
        with open("/proc/meminfo", encoding="ascii") as f:
            kb = {ln.split(":")[0]: int(ln.split()[1]) for ln in f}
        return (kb["SwapTotal"] - kb["SwapFree"]) // 1024
    m = memory_gib()
    try:
        out = subprocess.run(["typeperf", r"\Paging File(_Total)\% Usage", "-sc", "1"], capture_output=True, text=True,
                             timeout=30).stdout
        pct = float(out.splitlines()[2].split(",")[1].strip('"'))
    except (OSError, IndexError, ValueError, subprocess.TimeoutExpired):
        return None
    return int((m["commit_limit"] - m["total"]) * 1024 * pct / 100)


def gpu_total_mib():
    r = nvidia_smi("memory.total")
    return int(r[0]) if r else -1


def memory_gib():
    """RAM and commit in GiB: total, avail (free + what the system gives back at once: the figure Basalt's expert placement
    follows at start), commit_limit, commit_free."""
    if WIN:
        class S(ctypes.Structure):
            _fields_ = [("len", wintypes.DWORD), ("load", wintypes.DWORD)] + [
                (n, ctypes.c_ulonglong) for n in ("total", "avail", "commit_limit", "commit_free", "vt", "va", "ext")]
        s = S(len=ctypes.sizeof(S))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return {n: getattr(s, n) / 2**30 for n in ("total", "avail", "commit_limit", "commit_free")}
    with open("/proc/meminfo", encoding="ascii") as f:
        kb = {ln.split(":")[0]: int(ln.split()[1]) for ln in f}
    return {"total": kb["MemTotal"] / 2**20, "avail": kb["MemAvailable"] / 2**20,
            "commit_limit": kb["CommitLimit"] / 2**20, "commit_free": (kb["CommitLimit"] - kb["Committed_AS"]) / 2**20}


def ram_available_gib():
    return round(memory_gib()["avail"], 1)


# --- processes ----------------------------------------------------------------------------------------------------------

def processes():
    """{pid: path of its executable}, for the processes this user may look at."""
    out = {}
    if WIN:
        k = ctypes.WinDLL("kernel32")
        k.OpenProcess.restype = wintypes.HANDLE
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                 ctypes.POINTER(wintypes.DWORD)]
        pids, used = (wintypes.DWORD * 16384)(), wintypes.DWORD()
        k.K32EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(used))
        for pid in pids[:used.value // 4]:
            h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if h:
                buf, n = ctypes.create_unicode_buffer(4096), wintypes.DWORD(4096)
                if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                    out[pid] = buf.value
                k.CloseHandle(h)
        return out
    for d in glob.glob("/proc/[0-9]*"):
        try:  # argv[0] first: a virtual environment's python is a link, and only argv[0] keeps the runtime's path
            with open(d + "/cmdline", "rb") as f:
                arg0 = os.fsdecode(f.read().split(b"\0")[0])
            out[int(d[6:])] = arg0 if os.path.isabs(arg0) else os.readlink(d + "/exe")
        except OSError:
            pass
    return out


def kill_tree(pid):
    """Kill a process; on Windows with its children (Basalt's web server is a python.exe outside the runtime folder)."""
    if WIN:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


class _MemoryCounters(ctypes.Structure):  # PROCESS_MEMORY_COUNTERS_EX
    _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in (
        "peak_working_set", "working_set", "_a", "_b", "_c", "_d", "pagefile", "peak_pagefile", "private")]


def process_use(pids):
    """(MiB of RAM in use, seconds of CPU time so far) of these processes, summed."""
    ram, cpu = 0, 0.0
    if WIN:
        k = ctypes.WinDLL("kernel32")
        k.OpenProcess.restype = wintypes.HANDLE
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(ctypes.c_ulonglong)] * 4
    for pid in pids:
        if not WIN:
            try:
                with open(f"/proc/{pid}/statm") as f, open(f"/proc/{pid}/stat") as g:
                    ram += int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
                    cpu += sum(map(int, g.read().rsplit(")", 1)[1].split()[11:13])) / os.sysconf("SC_CLK_TCK")
            except OSError:  # it ended
                pass
            continue
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            m, t = _MemoryCounters(), [ctypes.c_ulonglong() for _ in range(4)]
            if k.K32GetProcessMemoryInfo(h, ctypes.byref(m), ctypes.sizeof(m)):
                ram += m.working_set
            if k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
                cpu += (t[2].value + t[3].value) / 1e7
            k.CloseHandle(h)
    return round(ram / 2**20), cpu


def cpu_busy_s():
    """(seconds the CPU's cores have been busy, seconds they have had) since boot, summed over the cores."""
    if WIN:
        idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
        ctypes.WinDLL("kernel32").GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        total = kernel.value + user.value  # kernel time includes idle time
        return (total - idle.value) / 1e7, total / 1e7
    with open("/proc/stat") as f:
        v = [int(x) / os.sysconf("SC_CLK_TCK") for x in f.readline().split()[1:9]]
    return sum(v) - v[3] - v[4], sum(v)


def load_now(seconds=5):
    """(CPU %, GPU %) in use by everything on this PC over the next `seconds`."""
    b0, t0 = cpu_busy_s()
    gpu = []
    for _ in range(seconds):
        time.sleep(1)
        r = nvidia_smi("utilization.gpu")
        gpu += [int(r[0])] if r and r[0].isdigit() else []
    b1, t1 = cpu_busy_s()
    return round(100 * (b1 - b0) / (t1 - t0)), round(sum(gpu) / len(gpu)) if gpu else 0


def input_idle_s():
    """Seconds since the last key press or mouse movement on this PC (Windows); None elsewhere."""
    if not WIN:
        return None

    class LastInput(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("tick", ctypes.c_uint32)]

    info = LastInput(ctypes.sizeof(LastInput))
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info))
    return ((ctypes.windll.kernel32.GetTickCount() - info.tick) & 0xFFFFFFFF) / 1000


def server_pids():
    """This repo's servers: processes whose program file is under <HOME>/runtime."""
    root = os.path.normcase(os.path.abspath(RUNTIME)) + os.sep
    return sorted(pid for pid, path in processes().items() if os.path.normcase(path).startswith(root))


def gpu_mib(pids=None):
    """Dedicated and shared GPU memory in MiB of these processes (default: this repo's servers), summed, from Windows'
    GPU Process Memory counters (nvidia-smi shows N/A per process under WDDM); None elsewhere."""
    if not WIN:
        return None
    pids = set(server_pids() if pids is None else pids)
    out = subprocess.run(["typeperf", r"\GPU Process Memory(*)\Dedicated Usage", r"\GPU Process Memory(*)\Shared Usage",
                          "-sc", "1"], capture_output=True, text=True).stdout
    rows = [r for r in csv.reader(out.splitlines()) if len(r) > 1]
    total = {"dedicated": 0.0, "shared": 0.0}
    for head, value in zip(rows[0][1:], rows[1][1:]) if len(rows) > 1 else ():
        m = re.search(r"pid_(\d+)_.*\\(Dedicated|Shared) Usage$", head)
        if m and int(m[1]) in pids and value.strip():
            total[m[2].lower()] += float(value) / 2**20
    return {k: round(v) for k, v in total.items()}


class _IoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ("reads", "writes", "others", "read_bytes", "write_bytes", "other_bytes")]


class _DiskPerformance(ctypes.Structure):  # DISK_PERFORMANCE
    _fields_ = [(n, ctypes.c_longlong) for n in ("read_bytes", "write_bytes", "read_time", "write_time", "idle_time")] + \
               [(n, ctypes.c_ulong) for n in ("reads", "writes", "queue_depth", "splits")] + \
               [("query_time", ctypes.c_longlong), ("device", ctypes.c_ulong), ("manager", ctypes.c_wchar * 8)]


def volume_io(path=None):
    """Bytes read from and written to the volume holding `path` (default <HOME>) since boot, by every program. What
    server_io can't see shows here (pages of a mapped file, the page file), beside everything else the PC does, so a
    difference means something only on a quiet machine. None where the counter can't be read (Windows:
    IOCTL_DISK_PERFORMANCE on the volume, no admin needed; Linux: /sys/dev/block/<major>:<minor>/stat)."""
    path = os.path.abspath(path or HOME)
    if WIN:
        k = ctypes.WinDLL("kernel32")
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                  wintypes.DWORD, wintypes.HANDLE]
        h = k.CreateFileW("\\\\.\\" + os.path.splitdrive(path)[0], 0, 3, None, 3, 0, None)  # no access asked, shared
        if not h or h == ctypes.c_void_p(-1).value:
            return None
        dp, n = _DiskPerformance(), wintypes.DWORD()
        ok = k.DeviceIoControl(wintypes.HANDLE(h), 0x70020, None, 0, ctypes.byref(dp), ctypes.sizeof(dp), ctypes.byref(n), None)
        k.CloseHandle(wintypes.HANDLE(h))
        return {"read_bytes": dp.read_bytes, "write_bytes": dp.write_bytes} if ok else None
    try:
        dev = os.stat(path).st_dev
        with open(f"/sys/dev/block/{os.major(dev)}:{os.minor(dev)}/stat") as f:
            v = f.read().split()
        return {"read_bytes": int(v[2]) * 512, "write_bytes": int(v[6]) * 512}  # counted in 512-byte sectors on any disk
    except (OSError, IndexError, ValueError):
        return None


def _process_list():
    """(pid, its parent's pid, when it started, hard page faults so far) of every process: Windows' own list, no admin."""
    size, nt = 1 << 20, ctypes.WinDLL("ntdll")
    while True:
        buf, got = ctypes.create_string_buffer(size), ctypes.c_ulong()
        if nt.NtQuerySystemInformation(5, buf, size, ctypes.byref(got)) & 0xFFFFFFFF != 0xC0000004:  # 5: process list
            break
        size *= 2
    raw, off = buf.raw, 0
    while True:  # SYSTEM_PROCESS_INFORMATION, x64
        yield tuple(int.from_bytes(raw[off + at:off + at + n], "little") for at, n in ((0x50, 8), (0x58, 8), (0x20, 8), (0x10, 4)))
        step = int.from_bytes(raw[off:off + 4], "little")
        if not step:
            return
        off += step


def process_tree(root):
    """The pids of a process and everything it started, on Windows. A pid is reused after its process ends, so a child
    counts only if it is younger than its parent."""
    rows = {pid: (parent, born) for pid, parent, born, _ in _process_list()}
    tree = {root} & rows.keys()
    while more := {pid for pid, (parent, born) in rows.items() if pid not in tree and parent in tree and born >= rows[parent][1]}:
        tree |= more
    return tree


class _PowerThrottling(ctypes.Structure):  # PROCESS_POWER_THROTTLING_STATE
    _fields_ = [("version", ctypes.c_ulong), ("control", ctypes.c_ulong), ("state", ctypes.c_ulong)]


def full_speed(pids=None):
    """Ask Windows to run these processes (default: this one) on the fast cores too. Windows build 26300 (2026-12-28) puts a
    program started in the background on the slow ones: 6% of its time on a fast core, 100% after this (BIBLE B-441).
    It holds until the process ends, changes no setting of Windows, and is not inherited: keep_full_speed() follows
    the children. LOCALLM_FULL_SPEED=0 leaves it to Windows, for a comparison. Linux: nothing to do."""
    if not WIN or os.environ.get("LOCALLM_FULL_SPEED") == "0":
        return
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = wintypes.HANDLE
    want = _PowerThrottling(1, 1, 0)  # we decide about EXECUTION_SPEED, and it stays off
    for pid in [os.getpid()] if pids is None else pids:
        h = k.OpenProcess(0x0200, False, pid)  # PROCESS_SET_INFORMATION
        if h:
            k.SetProcessInformation(wintypes.HANDLE(h), 4, ctypes.byref(want), ctypes.sizeof(want))
            k.CloseHandle(wintypes.HANDLE(h))


def at_full_speed(pids):
    """Whether every one of these processes has full_speed() on, read back from Windows; None on Linux or without any."""
    if not WIN or not pids:
        return None
    k, on = ctypes.WinDLL("kernel32"), []
    k.OpenProcess.restype = wintypes.HANDLE
    for pid in pids:
        h, got = k.OpenProcess(0x0200 | 0x0400, False, pid), _PowerThrottling(1)  # ... and PROCESS_QUERY_INFORMATION
        if h:
            ok = k.GetProcessInformation(wintypes.HANDLE(h), 4, ctypes.byref(got), ctypes.sizeof(got))
            on.append(bool(ok) and got.control & 1 == 1 and got.state & 1 == 0)
            k.CloseHandle(wintypes.HANDLE(h))
    return all(on) if on else None


def keep_full_speed(proc, every_s=2):
    """full_speed() for a server this script started and all it starts, until it ends: Basalt's engine is a child of its
    launcher, and a new one after an idle unload."""
    def run():
        while proc.poll() is None:
            full_speed(process_tree(proc.pid))
            time.sleep(every_s)
    if WIN:
        full_speed([proc.pid])
        threading.Thread(target=run, daemon=True).start()


def hard_faults(pids):
    """Hard page faults so far per process: pages read in from a mapped file (a GGUF the engine maps) or the page file,
    which the processes' own read counters don't show on Windows. Each one read at least a 4 KiB page. Windows: the
    HardFaultCount of NtQuerySystemInformation's process list (no admin); Linux: majflt in /proc/<pid>/stat."""
    out = {}
    if WIN:
        return {pid: faults for pid, _, _, faults in _process_list() if pid in pids}
    for pid in pids:
        try:
            with open(f"/proc/{pid}/stat") as f:
                out[pid] = int(f.read().rsplit(")", 1)[1].split()[9])  # majflt, the 12th field
        except (OSError, IndexError, ValueError):
            pass
    return out


def server_io():
    """Bytes this repo's servers (processes under <HOME>/runtime) have read and written so far, summed: their own file
    reads, such as weights streamed from the SSD. On Windows paging (mapped files, the page file) is not in it: that is
    "hard_faults" (pages read in, hard_faults()). "volume" (volume_io, every program) is taken at the same moment. "pids":
    the processes counted; one that is gone by a later call took its counts with it (a restart), so a difference is not a
    delta."""
    out = {"read_bytes": 0, "write_bytes": 0, "pids": server_pids(), "volume": volume_io()}
    out["hard_faults"] = sum(hard_faults(set(out["pids"])).values())
    for pid in out["pids"]:
        if WIN:
            k = ctypes.WinDLL("kernel32")
            k.OpenProcess.restype = wintypes.HANDLE
            h, io = k.OpenProcess(0x1000, False, pid), _IoCounters()
            if h and k.GetProcessIoCounters(wintypes.HANDLE(h), ctypes.byref(io)):
                out["read_bytes"] += io.read_bytes
                out["write_bytes"] += io.write_bytes
            if h:
                k.CloseHandle(wintypes.HANDLE(h))
            continue
        try:
            with open(f"/proc/{pid}/io") as f:
                fields = dict(ln.split(":") for ln in f if ":" in ln)
            out["read_bytes"] += int(fields["read_bytes"])
            out["write_bytes"] += int(fields["write_bytes"])
        except (OSError, KeyError, ValueError):
            pass
    return out


def stop_servers():
    """Stop every process that runs from <HOME>/runtime, and nothing else: another program's llama-server stays. Returns
    the names of what was stopped."""
    root = os.path.normcase(os.path.abspath(RUNTIME)) + os.sep
    mine = {pid: p for pid, p in processes().items() if os.path.normcase(p).startswith(root) and pid != os.getpid()}
    for pid in mine:
        kill_tree(pid)
    return [f"{os.path.basename(p)} ({pid})" for pid, p in mine.items()]
