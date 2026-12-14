import hashlib, pathlib, re, subprocess, sys
scratch = pathlib.Path(sys.argv[1])
drop = re.compile(r"C:[\\/]+Users|<scratch>|<repo>|<out>|<>\\|^\d\d:\d\d$")
def norm(p):
    t = p.read_text(encoding="utf-8", errors="replace").replace("\r", "")
    return hashlib.sha1("\n".join(l for l in t.split("\n") if not drop.search(l)).strip().encode()).hexdigest()
files = subprocess.run(["git", "ls-files", "docs/benchmarks"], capture_output=True, text=True).stdout.split()
committed = {}
for f in files:
    if f.endswith((".log", ".txt", ".md")):
        committed.setdefault(norm(pathlib.Path(f)), f)
for p in sorted(scratch.glob("*.log")) + sorted(scratch.glob("*.txt")):
    h = norm(p)
    print(("SAME-AS " + committed[h]) if h in committed else "NEW", p.name, p.stat().st_size)
