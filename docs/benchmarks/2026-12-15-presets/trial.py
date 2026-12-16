import json, os, subprocess, sys, time, urllib.request as u
R = r"<repo>"
sys.path.insert(0, R + r"\scripts")
import common as c
T = os.path.dirname(os.path.abspath(__file__)); TMP = os.path.dirname(T)
def health():
    for p in ("/health", "/v1/models"):
        try:
            with u.urlopen("http://127.0.0.1:8090" + p, timeout=5) as f: return f.read().decode(errors="replace")
        except Exception as e: err = e
    return None
for name in sys.argv[1:]:
    t = time.time()
    while c.ram_available_gib() < 16.5 and time.time() - t < 1500: time.sleep(10)
    print(f"##### {name} {time.strftime('%H:%M:%S')} avail {c.ram_available_gib()} GiB, VRAM free {c.gpu_free_mib()} MiB", flush=True)
    log = open(os.path.join(T, name + ".log"), "w")
    p = subprocess.Popen([sys.executable, R + r"\scripts\start.py", *name.split("+")], stdout=log, stderr=subprocess.STDOUT)
    t = time.time(); ok = False
    while time.time() - t < 240 and p.poll() is None:
        h = health()
        if h and '"loaded":false' not in h.replace(" ", "") and "loading" not in h.lower(): ok = True; break
        time.sleep(1)
    if not ok:
        print("NOT READY", p.poll(), open(log.name, encoding="utf-8", errors="replace").read()[-1500:]); print(c.stop_servers()); continue
    print(f"ready {time.time()-t:.0f}s avail {c.ram_available_gib()} GiB; VRAM used {c.nvidia_smi('memory.used')} {h[:200]}", flush=True)
    for s in (["cl.py"], ["long.py", "2350"] + ([] if name in ("million", "stable") else ["x"])):
        r = subprocess.run([sys.executable, os.path.join(TMP, s[0]), *s[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("\n".join(l[:330] for l in (r.stdout + r.stderr[-600:]).splitlines()), flush=True)
    r = subprocess.run([sys.executable, R + r"\scripts\start.py", "--stop"], capture_output=True, text=True); print(r.stdout, r.stderr, flush=True)
    time.sleep(3); print("launcher exit", p.poll(), "port closed", health() is None, flush=True)
