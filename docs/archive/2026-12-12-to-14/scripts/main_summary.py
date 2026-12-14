import json, sys
d = json.load(open(sys.argv[1]))
W = ["prose", "code", "struct", "edit", "game", "agent"]
for rm in ["off", "on"]:
    print(f"\n--- reasoning {rm}: write tok/s (accept)  | agent read | math500 50: right, write tok/s, tokens")
    print(f"{'variant':9} " + " ".join(f"{w:>11}" for w in W) + f" {'aread':>6} {'m500':>13}")
    for key, x in d["results"].items():
        r = x.get(f"reasoning_{rm}", {})
        cells = []
        for w in W:
            try:
                m = r[w]["median"]; cells.append(f"{m['decode_tps']:6.1f} ({m['draft_accept']*100:2.0f})")
            except KeyError:
                cells.append(f"{'-':>11}")
        ar = r.get("agent", {}).get("median", {}).get("read_tps", float("nan"))
        ev = x.get(f"evals_{rm}", {}).get("math500", {})
        em = ev.get("median", {})
        print(f"{key.split('@')[1]:9} " + " ".join(cells) + f" {ar:6.0f} {ev.get('correct','-'):>3} {em.get('decode_tps', float('nan')):5.0f} {ev.get('tokens_total',0):6}")
print("\n--- prefill read tok/s, start conditions, engine facts")
for key, x in d["results"].items():
    s = x["sessions"][-1]; e = s.get("engine", {}); pl = s.get("placed", {})
    pf = x.get("prefill", {})
    reads = {k: round(v["median"].get("prefill_tps", v["median"].get("read_tps", 0))) for k, v in pf.items()}
    print(key.split("@")[1], f"avail {s['ram_free_mib']/1024:.2f}", f"vram0 {s['vram_used_before_mib']}", reads,
          {k: e.get(k) for k in ("complement_gib", "cache_slots", "pool_workers", "pool_active", "pool_measured", "lend_ram_copies")},
          {k: pl.get(k) for k in ("ssd_gib", "cuda0_gib", "ram_gib")}, s.get("runtime", "release"))
