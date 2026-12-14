"""Final tables for the night's sweeps, from a (backfilled) matrix.json."""
import json, sys, re, statistics as st, collections
sys.path.insert(0, "scripts"); import report
R = json.load(open(sys.argv[1]))["results"]
pf = lambda e, n: ((e.get("prefill") or {}).get(n) or {}).get("median", {}).get("prefill_tps")
for set_ in ("ab", "cm", "pf"):
    g = collections.OrderedDict()
    for k, e in R.items():
        m = re.search(rf"@{set_}-(.+)-(\d+)$", k)
        if m: g.setdefault(m[1], []).append(e)
    if not g: continue
    print(f"\n== {set_}")
    for v, es in g.items():
        ag = [(e.get("reasoning_off") or {}).get("agent") for e in es]
        runs = [r["decode_tps"] for a in ag for r in (a or {}).get("runs", [])]
        eng = [e["sessions"][-1].get("engine", {}) for e in es]
        md = lambda xs: st.median([x for x in xs if x])
        print(f"{v:12s} n={len(es)} free={min(e['sessions'][-1]['ram_free_mib'] for e in es)/1024:.1f}-{max(e['sessions'][-1]['ram_free_mib'] for e in es)/1024:.1f}"
              f" read={md([report.metric(a, 'read') for a in ag]):,.0f} 4k={md([pf(e, 'prefill_4k') for e in es]):,.0f}"
              f" 32k={md([pf(e, 'prefill_32k') for e in es]):,.0f} 128k={md([pf(e, 'prefill_128k') for e in es]):,.0f}"
              f" write9={st.median(runs):.0f} starts={[round(report.metric(a, 'write')) for a in ag]}"
              f" copy={[x.get('complement_gib') for x in eng]} pinned={sum(bool(x.get('pinned')) for x in eng)}/{len(eng)}"
              f" uncov={[max(0, x.get('prompt_borrow_slots', 0) - x.get('lend_ram_copies', 0)) for x in eng]}"
              f" 32k_each={[round(pf(e, 'prefill_32k') or 0) for e in es]} 128k_each={[round(pf(e, 'prefill_128k') or 0) for e in es]}")
pts = report.start_points(R)
print("\n== pinned groups")
grp = collections.defaultdict(list)
for p in pts:
    grp[(p["novis"], bool(p["eng"].get("pinned")))].append(p)
for (nv, pin), v in sorted(grp.items()):
    c = [p["eng"]["complement_gib"] for p in v]; w = [round(p["write"]) for p in v if p["write"]]
    print(f"vision {'off' if nv else 'on '} pinned={pin}: n={len(v)} copy {min(c):.2f}-{max(c):.2f} write {min(w)}-{max(w)}")
print("\n== uncovered vs 32K read (sorted)")
for p in sorted(pts, key=lambda p: (p["uncovered"] or 0)):
    print(f"{p['uncovered']:>5} {round(p['read32'] or 0):>6} {p['key'].split('@')[1]}")
