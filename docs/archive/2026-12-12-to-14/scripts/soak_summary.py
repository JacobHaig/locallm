"""Per soak start: answered before the guard, accuracy on answered, RAM trend; then answer flips between starts.
usage: python soak_summary.py <matrix.json> <regex> [mem.log]"""
import json, re, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))["results"]
keys = [k for k in d if re.search(sys.argv[2], k)]
mem = [dict((a, int(b)) for a, b in re.findall(r"(\w+)=(\d+)", l)) | {"t": l[:8]} for l in open(sys.argv[3])] if len(sys.argv) > 3 else []
ok = {}
for k in keys:
    x = d[k]; ev = (x.get("evals_off") or {}).get("gsm8k")
    if not ev: print(k, "no gsm8k"); continue
    s = x["sessions"][-1]; e = s.get("engine") or {}; p = s.get("placed") or {}
    items = ev["items"]; answered = [i for i in items if "error" not in i]
    ok[k] = {i["i"]: i["ok"] for i in answered}
    tr = ev.get("ram_trace") or []
    print(f"{k}: avail at start {x['ram_free_mib']} MiB, copy {e.get('complement_gib')} GiB, copies {e.get('lend_ram_copies')}/{e.get('lendable_slots')} lendable, borrow {e.get('prompt_borrow_slots')}, chunk {p.get('prefill')}, args '{s.get('engine_args')}'")
    print(f"   answered {len(answered)}/{ev['problems']}, right {sum(i['ok'] for i in answered)} ({sum(i['ok'] for i in answered)/max(1,len(answered)):.1%}), failed {ev['failed_requests']}, aborted_at {ev.get('aborted_at')}, write {ev['median']['decode_tps'] and round(ev['median']['decode_tps'])} tok/s, wall {ev['wall_s']}s")
    print("   ram trace (problem, s, avail MiB):", [tuple(t) for t in tr[::4]] + ([tuple(tr[-1])] if tr else []))
    if mem and s.get("at"):
        pass
names = list(ok)
for a in range(len(names)):
    for b in range(a + 1, len(names)):
        A, B = ok[names[a]], ok[names[b]]
        common = set(A) & set(B)
        g = sum(1 for i in common if B[i] and not A[i]); l = sum(1 for i in common if A[i] and not B[i])
        print(f"flips {names[a]} -> {names[b]}: {len(common)} common, +{g} / -{l}")
