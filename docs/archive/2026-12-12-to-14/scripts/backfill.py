"""Add Basalt engine facts to single-session entries from the engine-<slug>.log saved next to matrix.json."""
import json, os, sys
sys.path.insert(0, "scripts"); import matrix
src, dst = sys.argv[1], sys.argv[2]
d = os.path.dirname(src)
data = json.load(open(src))
n = 0
for k, e in data["results"].items():
    f = os.path.join(d, "engine-" + k.replace(":", "-").replace("@", "_") + ".log")
    ss = e.get("sessions") or []
    if os.path.exists(f) and len(ss) == 1:
        ss[0]["engine"] = matrix.engine_facts(open(f, encoding="utf-8", errors="replace").read()); n += 1
json.dump(data, open(dst, "w"), indent=2)
print(n, "sessions backfilled")
