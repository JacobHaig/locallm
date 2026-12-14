"""Per-run long-context summary for keys matching a regex, with the engine log's per-request wait and hit rate.
usage: python lc_summary.py <matrix.json> <regex>"""
import json, re, sys, os, statistics as st
path, rx = sys.argv[1], sys.argv[2]
d = json.load(open(path, encoding="utf-8"))["results"]
allr = []
for k, x in d.items():
    if not re.search(rx, k): continue
    tag = k.split("@", 1)[1]
    log = os.path.join(os.path.dirname(path), f"engine-{k.split('@')[0].replace(':', '-')}_{tag}.log")
    L = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else ""
    waits = [float(m) for m in re.findall(r"total: ([\d.]+) ms/window waited", L)]
    hits = re.findall(r"decode expert cache hit rate: ([\d.]+)%", L)
    win = re.findall(r"([\d.]+) ms/window: shared verify", L)
    s = x["sessions"][-1]; e = s.get("engine") or {}
    print(f"{tag}: ram_free {x['ram_free_mib']} MiB, commit_free {x.get('commit_free_mib')} MiB, copy {e.get('complement_gib')} GiB, copies {e.get('lend_ram_copies')}")
    for wl, v in (x.get("longctx") or {}).items():
        for i, r in enumerate(v["runs"]):
            allr.append(r)
            print(f"  {wl} run{i+1}: {r['prompt_tokens']:,} tok read {r.get('server_prompt_tps')} write {r.get('server_tps')} "
                  f"recall {r['recall']:.0%} places {[round(p, 2) for p in r['recall_places']]} "
                  f"wait {waits[-len(v['runs'])+i] if len(waits) >= len(v['runs']) else '-'} win {win[-len(v['runs'])+i] if len(win) >= len(v['runs']) else '-'} "
                  f"hit {hits[-len(v['runs'])+i] if len(hits) >= len(v['runs']) else '-'}")
        for err in v.get("errors", []): print("  error:", str(err)[:160])
if allr:
    f = lambda key: [r[key] for r in allr if r.get(key) is not None]
    print(f"pooled n={len(allr)}: write median {st.median(f('server_tps'))} range {min(f('server_tps'))}-{max(f('server_tps'))}; "
          f"read median {st.median(f('server_prompt_tps'))}; recall median {st.median(f('recall')):.0%} "
          f"sorted {[round(x * 100) for x in sorted(f('recall'))]}")
    for j, name in enumerate(["10%", "50%", "90%"]):
        p = [r["recall_places"][j] for r in allr]
        print(f"  span {name}: {[round(x * 100) for x in p]}")
