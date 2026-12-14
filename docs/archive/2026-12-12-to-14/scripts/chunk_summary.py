import json, sys
d = json.load(open(sys.argv[1]))
print(f"{'variant':10} {'at':5} {'avail':>6} {'eng':>5} {'after':>6} {'lend':>5} {'pin':>3} {'code w':>7} {'agent w':>7} {'agent r':>7} {'32K r':>7} {'128K r':>7} {'agentRAMmin':>10}")
for key, x in d["results"].items():
    s = x["sessions"][-1]
    e = s.get("engine") or {}
    p = s.get("placed") or {}
    ro = x.get("reasoning_off", {})
    pf = x.get("prefill", {})
    def m(w, f):
        try: return ro[w]["median"][f]
        except KeyError: return float("nan")
    def pp(w):
        try: return pf[w]["median"]["prefill_tps"]
        except KeyError: return float("nan")
    try: amin = min(ro["agent"]["median"]["ram_free_mib"])
    except KeyError: amin = -1
    print(f"{key.split('@')[1]:10} {s['at'][-5:]:5} {s['ram_free_mib']/1024:6.2f} {p.get('engine_free_gib',0):5.1f} {x['after_load']['ram_free_mib']:6d} {e.get('lend_ram_copies',0):5d} {'y' if e.get('pinned') else 'n':>3} {m('code','decode_tps'):7.1f} {m('agent','decode_tps'):7.1f} {m('agent','read_tps'):7.0f} {pp('prefill_32k'):7.0f} {pp('prefill_128k'):7.0f} {amin:10d}")
