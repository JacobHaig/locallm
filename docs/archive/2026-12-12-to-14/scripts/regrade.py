"""Re-grade saved long-context answers with bench.longctx_recall; with --write, update the files' headers and
matrix.json (runs and medians). Usage: regrade.py <matrix.json> [--only kvn,kvi] [--write]"""
import json, os, re, statistics, sys
sys.path.insert(0, "scripts"); import bench
mpath = sys.argv[1]; write = "--write" in sys.argv
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
d = os.path.join(os.path.dirname(mpath), "longctx")
m = json.load(open(mpath, encoding="utf-8"))
for key, e in m["results"].items():
    if "longctx" not in e: continue
    tag = key.split("@")[1] if "@" in key else ""
    if only and tag not in only: continue
    slug = key.replace(":", "-").replace("@", "_")
    for wl, rec in e["longctx"].items():
        for i, r in enumerate(rec["runs"]):
            f = os.path.join(d, f"{wl}-{slug}-run{i+1}.txt")
            if not os.path.exists(f): print("  no file", f); continue
            s = open(f, encoding="utf-8").read()
            head, rest = s.split("\n", 1)
            exp, ans = rest.split("# answer\n", 1)
            want = [ln for ln in exp.split("\n") if ln.startswith("Record ")]
            rc, pl = bench.longctx_recall(ans, want)
            print(f"{key:24} {wl:14} run{i+1}: {r.get('recall')} -> {rc:.3f} {[round(x,2) for x in pl]}")
            if write:
                r["recall"], r["recall_places"] = rc, pl
                new = re.sub(r"recall .*$", "recall {:.0%} (10% / 50% / 90%: {}) [re-graded: records split at each 'Record N:']".format(rc, " / ".join(f"{x:.0%}" for x in pl)), head)
                open(f, "w", encoding="utf-8", newline="\n").write(new + "\n" + rest)
        if write:
            vals = [r["recall"] for r in rec["runs"] if r.get("recall") is not None]
            if vals: rec["median"]["recall"] = statistics.median(vals)
if write: json.dump(m, open(mpath, "w"), indent=2); print("written")
