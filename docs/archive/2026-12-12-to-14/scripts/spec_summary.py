import json, sys
d = json.load(open(sys.argv[1]))
print(f"{'variant':9} {'avail':>6} {'code':>6} {'acc':>4} {'think':>5} {'struct':>6} {'acc':>4} {'think':>5} {'agent':>6} {'acc':>4} {'tok':>6} {'think':>5} {'m500':>5} {'acc':>4} {'ok':>3} {'tok':>6} {'ovr':>4}")
for key, x in d["results"].items():
    s = x["sessions"][-1]; ro = x.get("reasoning_on", {}); ev = x.get("evals_on", {}).get("math500", {})
    def w(n, f):
        try: return ro[n]["median"][f]
        except KeyError: return float("nan")
    m = ev.get("median", {})
    print(f"{key.split('@')[1]:9} {s['ram_free_mib']/1024:6.2f} {w('code','decode_tps'):6.1f} {w('code','draft_accept'):4.2f} {w('code','reasoning_tokens'):5.0f} "
          f"{w('struct','decode_tps'):6.1f} {w('struct','draft_accept'):4.2f} {w('struct','reasoning_tokens'):5.0f} {w('agent','decode_tps'):6.1f} {w('agent','draft_accept'):4.2f} {w('agent','tokens'):6.0f} {w('agent','reasoning_tokens'):5.0f} "
          f"{m.get('decode_tps', float('nan')):5.0f} {m.get('draft_accept', float('nan')):4.2f} {ev.get('correct', -1):3} {ev.get('tokens_total', 0):6} {ev.get('tokens_per_wall_s', 0):4.0f}")
