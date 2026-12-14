"""Classify each wrong record of saved long-context answers (files with a Session seed): shifted copy, invented, missing.
usage: python misses.py <glob>"""
import glob, os, re, sys
sys.path.insert(0, "scripts"); import bench
for f in sorted(glob.glob(sys.argv[1])):
    s = open(f, encoding="utf-8").read(); head, rest = s.split("\n", 1)
    m = re.search(r"Session ([0-9a-f]+)\.", head)
    if not m: continue
    seed = int(m[1], 16)
    exp, ans = rest.split("# answer\n", 1)
    want = [l for l in exp.split("\n") if l.startswith("Record ")]
    got = re.findall(r"Record \d+:.*?(?=\s*Record \d+:|$)", ans, re.M)
    gd = {int(g.split(":")[0].split()[1]): g.strip().rstrip(".").split(": ", 1)[1] for g in got if ": " in g}
    val = lambda i: bench.longctx_record(seed, i).rstrip(".").split(": ", 1)[1]
    kinds = {}
    for w in want:
        i = int(w.split(":")[0].split()[1]); g = gd.get(i)
        if g == val(i): continue
        k = None if g is None else next((d for d in sorted(range(-40, 41), key=abs) if d and i + d >= 0 and g == val(i + d)), None)
        kind = "missing" if g is None else (f"shift{k:+d}" if k is not None else "invented")
        kinds.setdefault(kind, []).append(i)
    print(os.path.basename(f), head.split("recall")[1][:5].strip(), len(got), {k: (len(v), v[0], v[-1]) for k, v in kinds.items()})
