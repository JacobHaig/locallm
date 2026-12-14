import json, sys, statistics as st
d = json.load(open(sys.argv[1]))
modes = ["nvfp4:long", "nvfp4:fast", "nvfp4:mtp"]
for name in ["math500", "aime25"]:
    print(f"== {name}")
    ref = d["results"]["nvfp4:long"]["evals_on"][name]["items"]
    for k in modes:
        r = d["results"].get(k, {}).get("evals_on", {}).get(name)
        if not r: continue
        it = r["items"]; th = [x.get("think", 0) for x in it]
        up = sum(1 for a, b in zip(it, ref) if a["ok"] and not b["ok"]); dn = sum(1 for a, b in zip(it, ref) if b["ok"] and not a["ok"])
        off = d["results"][k].get("evals_off", {}).get(name)
        fo = sum(1 for a, b in zip(it, off["items"]) if a["ok"] and not b["ok"]) if off else None
        fd = sum(1 for a, b in zip(it, off["items"]) if b["ok"] and not a["ok"]) if off else None
        print(f"{k:11} {r['correct']:3}/{r['problems']} first {r.get('correct_first')} off {off['correct'] if off else '-'} (+{fo}/-{fd} vs off) vs long +{up}/-{dn} | "
              f"write {r['median']['decode_tps']:.0f} accept {r['median']['draft_accept']:.2f} | think med {st.median(th):.0f} max {max(th)} | "
              f"tokens {r['tokens_total']} wall {r['wall_s']:.0f}s overall {r['tokens_per_wall_s']:.0f} | cap {r['hit_max_tokens']} failed {r['failed_requests']} | "
              f"minRAM {min(x[2] for x in r['ram_trace'])} | session {r['session']}")
