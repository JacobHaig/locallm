"""Render a benchmark matrix as one self-contained HTML report (inline SVG, no network).

    python scripts/report.py docs/benchmarks/2026-12-13-matrix/matrix.json
    python scripts/report.py MATRIX.json --extra docs/benchmarks/2026-12-12-llamacpp-iq4xs-fast.json --out report.html

Sections: headline tiles, the speed matrix (config x reasoning x workload, shaded per column), the one-shot
3D Snake game, prompt-read speed by prompt size, and GPU load per config. Colors come from the viewer's theme
tokens when present (Orca), with plain fallbacks so the file also reads in any browser.
"""

import argparse
import html
import json
import math
import os
import statistics

WORK = [("prose", "Prose"), ("code", "Code"), ("struct", "JSON"), ("edit", "Code edit"), ("game", "3D Snake game"),
        ("agent", "Agent task")]
METRICS = [  # (key, button label, what it means)
    ("write", "Write speed", "output tok/s while tokens stream (time to first token excluded)"),
    ("total", "Total speed", "output tokens / wall time, including reading the prompt"),
    ("answer", "Answer speed", "visible answer tokens / wall time: reasoning tokens count as waiting"),
    ("read", "Read speed", "prompt tokens / time to first token (only the agent task has a long prompt)"),
]


def metric(w, name):
    """Median of one metric over a workload's runs; older results lack some fields, so derive them from the runs."""
    if not w:
        return None
    runs = w.get("runs") or []

    def per_run(r):
        if name == "write":
            return r.get("decode_tps")
        if not r.get("total_s"):
            return None
        if name == "total":
            return r.get("e2e_tps") or r["tokens"] / r["total_s"]
        if name == "answer":
            return (r["tokens"] - (r.get("reasoning_tokens") or 0)) / r["total_s"]
        if name == "read":
            return r.get("read_tps") or ((r.get("prompt_tokens") or 0) / r["ttft_s"] if r.get("prompt_tokens") and r.get("ttft_s") else None)
    vals = [v for v in (per_run(r) for r in runs) if v]
    if vals:
        return statistics.median(vals)
    return (w.get("median") or {}).get("decode_tps") if name == "write" else None
NAMES = {
    "basalt": "Basalt · STQ 3.0", "nvfp4": "Basalt · NVFP4", "qwen4fast": "qwen4_fast · IQ3_XXS",
    "llamacpp": "llama.cpp · UD-IQ4_XS",
}
SERIES = ["var(--chart-1,#257de0)", "var(--chart-2,#f47230)", "var(--chart-3,#00b894)", "var(--chart-4,#f2a600)",
          "var(--chart-5,#ee7fac)"]


def label(key):
    stack, _, mode = key.partition(":")
    mode, _, tag = mode.partition("@")
    return f"{NAMES.get(stack, stack)} · {mode}" + (f" · {tag}" if tag else "")


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(v, nd=0):
    return "–" if v is None else f"{v:,.{nd}f}"


def load_extra(path):
    """A plain bench.py --json file (one config, reasoning off): returns (key, entry) shaped like matrix.json."""
    d = json.load(open(path))
    name = os.path.basename(path)
    stack = "llamacpp" if "llama" in name else "basalt"
    rows = {w: {"median": {"decode_tps": statistics.median(r["decode_tps"] for r in runs)}, "runs": runs}
            for w, runs in d["results"].items()}
    date = name[:10]
    return f"{stack}:fast ({date})", {"reasoning_off": rows}


def matrix_rows(results):
    rows = []
    for key, e in results.items():
        for rmode in ("off", "on"):
            r = e.get(f"reasoning_{rmode}")
            if r:
                rows.append((key, rmode, r))
    return rows


def heat_table(rows, mname="write"):
    work = [(w, t) for w, t in WORK if any(w in r for _, _, r in rows)]
    cols = [w for w, _ in work]
    val = {(i, w): metric(r.get(w), mname) for i, (_, _, r) in enumerate(rows) for w in cols}
    colmax = {w: max((v for (i, c), v in val.items() if c == w and v), default=1) for w in cols}
    best = {w: max(((v, i) for (i, c), v in val.items() if c == w and v), default=(0, -1))[1] for w in cols}
    head = "".join(f"<th>{esc(t)}</th>" for _, t in work) + "<th>Game time</th>"
    body = []
    for i, (key, rmode, r) in enumerate(rows):
        cells = []
        for w in cols:
            v = val[(i, w)]
            if v is None:
                cells.append('<td class="na">–</td>')
                continue
            pct = 6 + 64 * (v / colmax[w])
            mark = " best" if best[w] == i else ""
            tip = f"{label(key)}, reasoning {rmode}: {work[cols.index(w)][1]} {v:,.0f} tok/s ({dict((m, d) for m, _, d in METRICS)[mname]})"
            cells.append(f'<td class="cell{mark}" style="background:color-mix(in oklab, var(--chart-1,#257de0) {pct:.0f}%, '
                         f'var(--card,#ffffff))" data-tip="{esc(tip)}">{v:,.0f}</td>')
        g = r.get("game", {}).get("median", {})
        gt = f"{g['total_s']:.0f} s" if g.get("total_s") else "–"
        body.append(f'<tr><th class="rowh">{esc(label(key))}<span class="tag">{"reasoning on" if rmode == "on" else "reasoning off"}'
                    f'</span></th>{"".join(cells)}<td class="plain">{gt}</td></tr>')
    cg = '<colgroup><col style="width:22%">' + '<col>' * (len(cols) + 1) + '</colgroup>'
    return f'<table class="heat">{cg}<thead><tr><th></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def game_bars(rows):
    keys = []
    for key, _, r in rows:
        if "game" in r and key not in keys:
            keys.append(key)
    data = {(k, m): r["game"]["median"] for k, m, r in rows if "game" in r}
    vmax = max(v["decode_tps"] for v in data.values())
    W, left, right, bh, gap, top = 760, 230, 70, 14, 2, 8
    rowh = 2 * bh + gap + 14
    H = top + rowh * len(keys) + 26
    scale = (W - left - right) / vmax
    out = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="3D Snake game output speed by config">']
    for t in range(0, int(vmax) + 1, 100):
        x = left + t * scale
        out.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{H - 22}" class="grid"/>'
                   f'<text x="{x:.1f}" y="{H - 8}" class="axis" text-anchor="middle">{t}</text>')
    for i, k in enumerate(keys):
        y0 = top + i * rowh
        out.append(f'<text x="{left - 10}" y="{y0 + bh + 2}" class="lbl" text-anchor="end">{esc(label(k))}</text>')
        for j, m in enumerate(("off", "on")):
            v = data.get((k, m))
            if not v:
                continue
            y = y0 + j * (bh + gap)
            w = max(v["decode_tps"] * scale, 2)
            tip = (f"{label(k)}, reasoning {m}: {v['decode_tps']:,.0f} tok/s, {int(v['tokens']):,} tokens"
                   f" ({fmt(v.get('reasoning_tokens'))} reasoning) in {v['total_s']:.0f} s, {v.get('parses', '?')}/3 parse")
            out.append(f'<path d="M{left},{y} h{w - 4:.1f} a4,4 0 0 1 4,4 v{bh - 8} a4,4 0 0 1 -4,4 h{-(w - 4):.1f} z" '
                       f'fill="{SERIES[j]}" class="mark" data-tip="{esc(tip)}"/>'
                       f'<text x="{left + w + 6:.1f}" y="{y + bh - 3}" class="val">{v["decode_tps"]:,.0f}</text>')
    out.append("</svg>")
    legend = ('<div class="legend"><span><i style="background:' + SERIES[0] + '"></i>Reasoning off</span>'
              '<span><i style="background:' + SERIES[1] + '"></i>Reasoning on</span></div>')
    return legend + "".join(out)


def prefill_chart(results, keys):
    series = []
    for k in keys:
        # A size that errored has at most one run, often slowed by the same memory pressure: leave it out.
        pts = sorted((v["median"]["prompt_tokens"], v["median"]["prefill_tps"])
                     for v in (results.get(k, {}).get("prefill") or {}).values()
                     if "median" in v and "error" not in v and v["median"].get("prefill_tps"))
        if pts:
            series.append((k, pts))
    if not series:
        return "<p class='note'>No prefill data.</p>"
    xs = [x for _, p in series for x, _ in p]
    ymax = max(y for _, p in series for _, y in p) * 1.1
    W, H, left, right, top, bottom = 760, 310, 60, 150, 12, 44
    lx0, lx1 = math.log10(min(xs) * 0.8), math.log10(max(xs) * 1.25)
    X = lambda x: left + (math.log10(x) - lx0) / (lx1 - lx0) * (W - left - right)
    Y = lambda y: top + (1 - y / ymax) * (H - top - bottom)
    out = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Prompt read speed by prompt size">']
    step = 5000 if ymax > 12000 else 2000
    for t in range(0, int(ymax) + 1, step):
        out.append(f'<line x1="{left}" y1="{Y(t):.1f}" x2="{W - right}" y2="{Y(t):.1f}" class="grid"/>'
                   f'<text x="{left - 8}" y="{Y(t) + 4:.1f}" class="axis" text-anchor="end">{t // 1000}K</text>')
    for t in (4096, 16384, 32768, 65536, 131072, 262144, 524288, 1048576):
        if min(xs) * 0.8 <= t <= max(xs) * 1.25:
            out.append(f'<text x="{X(t):.1f}" y="{H - 24}" class="axis" text-anchor="middle">{t // 1024}K</text>')
    out.append(f'<text x="{(left + W - right) / 2:.0f}" y="{H - 4}" class="axis" text-anchor="middle">prompt tokens (log scale)</text>')
    for i, (k, pts) in enumerate(series):
        c = SERIES[i % len(SERIES)]
        d = " ".join(f"{'M' if j == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for j, (x, y) in enumerate(pts))
        out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2"/>')
        for x, y in pts:
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4.5" fill="{c}" stroke="var(--card,#fff)" stroke-width="2" '
                       f'class="mark" data-tip="{esc(f"{label(k)}: {x:,} tokens read at {y:,.0f} tok/s ({x / y:.1f} s)")}"/>')
    # End labels, pushed apart so none overlap (>= 15 px).
    ends = sorted(((Y(p[-1][1]), X(p[-1][0]), k) for k, p in series))
    placed = []
    for y, x, k in ends:
        y = max(y, placed[-1][0] + 15) if placed else y
        placed.append((y, x, k))
    for y, x, k in placed:
        out.append(f'<text x="{x + 10:.1f}" y="{y + 4:.1f}" class="lbl">{esc(label(k))}</text>')
    out.append("</svg>")
    legend = "<div class='legend'>" + "".join(f"<span><i style='background:{SERIES[i % len(SERIES)]}'></i>{esc(label(k))}</span>"
                                            for i, (k, _) in enumerate(series)) + "</div>"
    return legend + "".join(out)


def gpu_table(rows):
    body = []
    for key, rmode, r in rows:
        if rmode != "off":
            continue
        g = (r.get("game", {}).get("median", {}).get("gpu")) or {}
        p = (r.get("prose", {}).get("median", {}).get("gpu")) or {}
        if not g:
            continue
        body.append(f"<tr><th class='rowh'>{esc(label(key))}</th><td>{fmt(g.get('util_avg'))}%</td><td>{fmt(g.get('power_avg_w'))} W</td>"
                    f"<td>{fmt(p.get('power_avg_w'))} W</td><td>{fmt(g.get('sm_mhz_avg'))} MHz</td><td>{fmt(g.get('mem_max_mib'))} MiB</td>"
                    f"<td>{fmt(g.get('temp_max_c'))} °C</td></tr>")
    if not body:
        return ""
    return ("<table class='plainT'><thead><tr><th></th><th>GPU busy (game)</th><th>Power (game)</th><th>Power (prose)</th>"
            "<th>SM clock</th><th>VRAM peak</th><th>Temp peak</th></tr></thead><tbody>" + "".join(body) + "</tbody></table>")


def heat_switch(rows):
    """The matrix once per metric, with buttons to switch (all inline, no network)."""
    btns, tabs = [], []
    for j, (m, lab, desc) in enumerate(METRICS):
        on = " on" if j == 0 else ""
        btns.append(f'<button class="seg{on}" data-m="{m}" title="{esc(desc)}">{esc(lab)}</button>')
        tabs.append(f'<div class="mtab{on}" data-m="{m}"><p class="note">{esc(lab)}: {esc(desc)}.</p>{heat_table(rows, m)}</div>')
    return f'<div class="segs" role="tablist">{"".join(btns)}</div>' + "".join(tabs)


def bar_cell(v, vmax, color, tip, nd=0):
    if v is None:
        return '<td class="na">–</td>'
    w = max(2, 100 * v / vmax)
    return (f'<td class="barc" data-tip="{esc(tip)}"><div class="bar" style="width:{w:.1f}%;background:{color}"></div>'
            f'<span>{v:,.{nd}f}</span></td>')


def rw_panels(rows, workload="agent"):
    """Small multiples: read, write and total speed side by side, each on its own scale (never one shared axis)."""
    rs = [(k, m, r[workload]) for k, m, r in rows if workload in r]
    if not rs:
        return ("<p class='note'>No agent-task results in this matrix yet: run "
                "<code>python scripts/matrix.py --workloads agent --no-prefill --merge</code>.</p>")
    cols = [("read", "Read tok/s", SERIES[0]), ("write", "Write tok/s", SERIES[1]), ("total", "Total tok/s", SERIES[2]),
            ("answer", "Answer tok/s", SERIES[3])]
    vals = {(i, c): metric(w, c) for i, (_, _, w) in enumerate(rs) for c, _, _ in cols}
    vmax = {c: max((v for (i, cc), v in vals.items() if cc == c and v), default=1) for c, _, _ in cols}
    body = []
    for i, (k, m, w) in enumerate(rs):
        med = w.get("median") or {}
        cells = "".join(bar_cell(vals[(i, c)], vmax[c], col, f"{label(k)}, reasoning {m}: {t} {fmt(vals[(i, c)])}")
                        for c, t, col in cols)
        extra = (f"<td class='plain'>{fmt(med.get('prompt_tokens'))}</td><td class='plain'>{fmt(med.get('ttft_s'), 1)} s</td>"
                 f"<td class='plain'>{fmt(med.get('total_s'))} s</td>")
        body.append(f"<tr><th class='rowh'>{esc(label(k))}<span class='tag'>reasoning {m}</span></th>{cells}{extra}</tr>")
    head = "".join(f"<th>{t}</th>" for _, t, _ in cols) + "<th>Prompt</th><th>Read time</th><th>Wall time</th>"
    return (f"<table class='bars'><colgroup><col style='width:22%'>{'<col>' * 4}<col style='width:8%'><col style='width:8%'>"
            f"<col style='width:8%'></colgroup><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>")


def time_split(rows, workload):
    """Where one request's wall time goes: reading the prompt, reasoning, writing the answer (seconds, one axis)."""
    segs = []
    for k, m, r in rows:
        w = r.get(workload)
        med = (w or {}).get("median") or {}
        if not med.get("total_s"):
            continue
        read = med.get("ttft_s") or 0
        rate = med.get("decode_tps") or 0
        think = (med.get("reasoning_tokens") or 0) / rate if rate else 0
        answer = max(med["total_s"] - read - think, 0)
        segs.append((k, m, read, think, answer, med))
    if not segs:
        return ""
    tmax = max(a + b + c for _, _, a, b, c, _ in segs)
    W, left, right, bh, gap, top = 760, 230, 60, 16, 8, 6
    H = top + len(segs) * (bh + gap) + 26
    sc = (W - left - right) / tmax
    colors = [SERIES[0], SERIES[3], SERIES[1]]
    names = ["Reading the prompt", "Reasoning", "Writing the answer"]
    out = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Where the time goes, {workload}">']
    step = next(s for s in (1, 2, 5, 10, 20, 30, 60, 120) if tmax / s <= 8)
    for t in range(0, int(tmax) + 1, step):
        x = left + t * sc
        out.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{H - 22}" class="grid"/>'
                   f'<text x="{x:.1f}" y="{H - 8}" class="axis" text-anchor="middle">{t} s</text>')
    for i, (k, m, *parts, med) in enumerate(segs):
        y = top + i * (bh + gap)
        out.append(f'<text x="{left - 10}" y="{y + bh - 4}" class="lbl" text-anchor="end">{esc(label(k))} · {"on" if m == "on" else "off"}</text>')
        x = left
        for j, v in enumerate(parts):
            if v <= 0:
                continue
            wpx = v * sc
            tip = (f"{label(k)}, reasoning {m}: {names[j].lower()} {v:.1f} s"
                   + (f" ({fmt(med.get('prompt_tokens'))} tokens)" if j == 0 else "")
                   + (f" ({fmt(med.get('reasoning_tokens'))} tokens)" if j == 1 else ""))
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{max(wpx - 2, 1):.1f}" height="{bh}" rx="3" fill="{colors[j]}" '
                       f'class="mark" data-tip="{esc(tip)}"/>')
            x += wpx
        out.append(f'<text x="{x + 6:.1f}" y="{y + bh - 4}" class="val">{sum(parts):.0f} s</text>')
    out.append("</svg>")
    legend = "<div class='legend'>" + "".join(f"<span><i style='background:{c}'></i>{n}</span>" for c, n in zip(colors, names)) + "</div>"
    return legend + "".join(out)


def server_starts(results):
    """One record per server start: free RAM before it, where Basalt put the experts, and what that start measured."""
    from matrix import placement_numbers  # same parser the matrix uses for new sessions
    out = []
    for key, e in results.items():
        sessions = e.get("sessions") or ([{"at": None, "ram_free_mib": e.get("ram_free_mib"), "placement": e.get("placement")}]
                                          if e.get("placement") else [])
        for s in sessions:
            placed = s.get("placed") or placement_numbers(s.get("placement") or [])
            if "ram_gib" not in placed:
                continue
            ssd = placed.get("ssd_gib") or 0
            for ln in s.get("placement") or []:  # the later warning counts the experts that actually stayed on SSD
                if "experts on SSD (" in ln:
                    ssd = float(ln.split("experts on SSD (")[1].split(" GiB")[0])
            speed = {}
            for w, title in WORK:
                r = (e.get("reasoning_off") or {}).get(w)
                if r and (s["at"] is None or r.get("session") == s["at"]):
                    speed[w] = metric(r, "write")
            out.append({"key": key, "at": s["at"], "free": (s.get("ram_free_mib") or 0) / 1024, "placed": placed,
                        "ssd": ssd, "speed": speed, "args": s.get("engine_args") or e.get("config", {}).get("engine_args", "")})
    out.sort(key=lambda r: (r["at"] or "", r["key"]))
    return out


def starts_table(results):
    """Free RAM at start, then a stacked GPU / RAM / SSD bar (one GiB scale), then the speeds that start measured."""
    st = server_starts(results)
    if not st:
        return ""
    gmax = max(r["placed"].get("cuda0_gib", 0) + r["placed"]["ram_gib"] + r["ssd"] for r in st)
    fmax = max(r["free"] for r in st) or 1
    speeds = [(w, t) for w, t in (("code", "Code"), ("game", "3D Snake"), ("agent", "Agent write")) if any(w in r["speed"] for r in st)]
    smax = {w: max((r["speed"].get(w) or 0 for r in st), default=1) or 1 for w, _ in speeds}
    parts = [("GPU (VRAM)", SERIES[0], lambda r: r["placed"].get("cuda0_gib", 0)),
             ("RAM", SERIES[2], lambda r: r["placed"]["ram_gib"]),
             ("SSD (read while generating)", SERIES[1], lambda r: r["ssd"])]
    body = []
    for r in st:
        p = r["placed"]
        name = label(r["key"]) + (f" · {r['args']}" if r["args"] and r["args"] not in r["key"] else "")
        when = (r["at"] or "")[-5:]
        segs = "".join(
            f'<div class="seg2" style="width:{100 * f(r) / gmax:.1f}%;background:{c}" '
            f'data-tip="{esc(f"{name}: {f(r):.1f} GiB {n}")}"></div>' for n, c, f in parts if f(r) > 0)
        floor = (f"floor {p.get('floor_gib', 0):.1f} GiB" + (f" incl. {p['file_cache_gib']:.1f} file cache" if p.get("file_cache_gib") else ""))
        free_tip = (f"{name}: Windows had {r['free']:.1f} GiB available before the start; Basalt saw "
                    f"{fmt(p.get('engine_free_gib'), 1)} GiB, {floor}")
        cells = "".join(bar_cell(r["speed"].get(w), smax[w], SERIES[3], f"{name}: {t} {fmt(r['speed'].get(w))} tok/s (reasoning off)")
                        for w, t in speeds)
        body.append(f"<tr><th class='rowh'>{esc(label(r['key']))}<span class='tag'>{esc(when)}"
                    f"{' · ' + esc(r['args']) if r['args'] else ''}</span></th>"
                    f"{bar_cell(r['free'], fmax, 'var(--muted-foreground,#888)', free_tip, 1)}"
                    f"<td class='plain'>{fmt(p.get('engine_free_gib'), 1)}</td>"
                    f"<td class='stack'><div class='stk'>{segs}</div><span>{r['ssd']:.1f}</span></td>{cells}</tr>")
    head = ("<th>Free RAM at start (GiB)</th><th>Basalt saw</th><th>Where the weights went: GPU · RAM · SSD (GiB on SSD)</th>"
            + "".join(f"<th>{t} tok/s</th>" for _, t in speeds))
    legend = "<div class='legend'>" + "".join(f"<span><i style='background:{c}'></i>{n}</span>" for n, c, _ in parts) + "</div>"
    return (legend + f"<table class='bars'><colgroup><col style='width:24%'><col style='width:11%'><col style='width:7%'>"
            f"<col style='width:24%'>{'<col>' * len(speeds)}</colgroup><thead><tr><th></th>{head}</tr></thead>"
            f"<tbody>{''.join(body)}</tbody></table>")


def tiles(rows, results):
    best = lambda w: max(((r[w]["median"]["decode_tps"], k, m) for k, m, r in rows if w in r), default=None)
    out = []
    for w, title in (("game", "3D Snake game, one shot"), ("edit", "Peak output (code edit)"), ("prose", "Free prose")):
        b = best(w)
        if b:
            out.append(f"<div class='tile'><div class='t'>{esc(title)}</div><div class='n'>{b[0]:,.0f}<small> tok/s</small></div>"
                       f"<div class='s'>{esc(label(b[1]))}, reasoning {b[2]}</div></div>")
    pf = [(v["median"]["prefill_tps"], k, v["median"]["prompt_tokens"]) for k, e in results.items()
          for v in (e.get("prefill") or {}).values() if "median" in v and v["median"].get("prefill_tps")]
    if pf:
        b = max(pf)
        out.append(f"<div class='tile'><div class='t'>Prompt reading</div><div class='n'>{b[0]:,.0f}<small> tok/s</small></div>"
                   f"<div class='s'>{esc(label(b[1]))}, {int(b[2]):,}-token prompt</div></div>")
    return "<div class='tiles'>" + "".join(out) + "</div>"


CSS = """
.viz{font-family:var(--font-sans,system-ui,sans-serif);color:var(--foreground,#171717);background:var(--background,#fff);font-size:14px}
.viz h2{font-size:16px;margin:22px 0 4px}.viz h3{font-size:13.5px;margin:14px 0 2px}.viz .note{color:var(--muted-foreground,#666);font-size:12.5px;margin:2px 0 10px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:4px 0 8px}
.tile{background:var(--card,#fff);border:1px solid var(--border,#e5e5e5);border-radius:var(--radius,8px);padding:12px 14px}
.tile .t{font-size:12px;color:var(--muted-foreground,#666)}.tile .n{font-size:26px;font-weight:650;margin:2px 0}
.tile .n small{font-size:13px;font-weight:500;color:var(--muted-foreground,#666)}.tile .s{font-size:12px;color:var(--muted-foreground,#666)}
table{border-collapse:separate;border-spacing:2px;width:100%;font-variant-numeric:tabular-nums}
.heat{table-layout:fixed}
th{font-weight:600;font-size:12.5px;text-align:right;padding:4px 8px;color:var(--muted-foreground,#666)}
th.rowh{text-align:left;color:var(--foreground,#171717);white-space:nowrap}
.rowh .tag{display:block;font-weight:400;font-size:11.5px;color:var(--muted-foreground,#666);white-space:normal}
td{text-align:right;padding:6px 8px;border-radius:4px}
td.cell{font-weight:600;color:var(--foreground,#171717);cursor:default}
td.best{outline:2px solid var(--foreground,#171717);outline-offset:-2px}
td.na,td.plain{color:var(--muted-foreground,#666)}
.plainT td{border-bottom:1px solid var(--border,#e5e5e5);border-radius:0}
.chart{width:100%;height:auto;display:block}
.chart .grid{stroke:var(--border,#e5e5e5);stroke-width:1}
.chart .axis{fill:var(--muted-foreground,#666);font-size:11px}
.chart .lbl{fill:var(--foreground,#171717);font-size:12px}
.chart .val{fill:var(--foreground,#171717);font-size:11.5px;font-weight:600}
.chart .mark{cursor:default}.chart .mark:hover{opacity:.85}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;margin:6px 0 2px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.segs{display:flex;gap:6px;margin:6px 0 2px;flex-wrap:wrap}
.seg{font:inherit;font-size:12.5px;padding:4px 10px;border-radius:6px;border:1px solid var(--border,#e5e5e5);
background:var(--secondary,#f4f4f5);color:var(--secondary-foreground,#171717);cursor:pointer}
.seg.on{background:var(--primary,#171717);color:var(--primary-foreground,#fff);border-color:var(--primary,#171717)}
.mtab{display:none}.mtab.on{display:block}
.bars{table-layout:fixed}.bars td.barc{position:relative;text-align:left;padding:6px 4px}
.bars .bar{height:14px;border-radius:0 4px 4px 0;display:inline-block;vertical-align:middle;max-width:calc(100% - 52px)}
.bars td.barc span{font-weight:600;font-size:12px;margin-left:6px;vertical-align:middle}
.bars td.stack{text-align:left;padding:6px 4px}.bars td.stack span{font-weight:600;font-size:12px;margin-left:6px;vertical-align:middle}
.stk{display:inline-flex;gap:2px;width:calc(100% - 40px);height:14px;vertical-align:middle}.seg2{height:14px;border-radius:3px;flex-shrink:1}
.viz code{font-family:var(--font-mono,ui-monospace,monospace);font-size:12px}
#tip{position:fixed;pointer-events:none;background:var(--popover,#fff);color:var(--popover-foreground,#171717);
border:1px solid var(--border,#e5e5e5);border-radius:6px;padding:6px 9px;font-size:12.5px;box-shadow:0 2px 8px rgba(0,0,0,.15);
display:none;max-width:340px;z-index:9}
"""

JS = """
document.querySelectorAll('.seg').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('.seg').forEach(x=>x.classList.toggle('on',x===b));
  document.querySelectorAll('.mtab').forEach(t=>t.classList.toggle('on',t.dataset.m===b.dataset.m));}));
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
  el.addEventListener('mousemove',e=>{tip.textContent=el.dataset.tip;tip.style.display='block';
    const x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8);tip.style.left=x+'px';tip.style.top=(e.clientY+14)+'px';});
  el.addEventListener('mouseleave',()=>{tip.style.display='none';});
});
"""


def render(data, extras, prefill_keys, title, context):
    results = dict(extras)
    results.update(data["results"])
    rows = matrix_rows(results)
    order = lambda r: (["nvfp4", "basalt", "qwen4fast", "llamacpp"].index(r[0].split(":")[0]) if r[0].split(":")[0] in
                       ["nvfp4", "basalt", "qwen4fast", "llamacpp"] else 9, r[0], r[1])
    rows.sort(key=order)
    pk = prefill_keys or [k for k in results if results[k].get("prefill")]
    parts = [
        f"<div class='viz'>{tiles(rows, results)}",
        "<h2>Speed matrix</h2>",
        "<p class='note'>Client-measured tok/s, median of 3 runs. Switch the metric: write (while streaming), total "
        "(including reading the prompt), answer (visible tokens only, so reasoning counts as waiting), read. Shading is "
        "scaled per column (darker = faster for that task); the outlined cell is the column's best. " + esc(context) + "</p>",
        heat_switch(rows),
    ]
    stt = starts_table(results)
    if stt:
        parts += [
            "<h2>Memory at load: every server start</h2>",
            "<p class='note'>Basalt decides at start where the experts live: GPU, RAM, or read from the SSD while generating. "
            "Free RAM before the start (Windows' available memory) decides it; Basalt sees ~4.3 GiB less than Windows with "
            "vision on and ~3.4 GiB less with it off. Speeds are that start's reasoning-off write tok/s; load-only starts have none. "
            "Hover for the floor Basalt kept back.</p>", stt]
    parts += [
        "<h2>Read, write, total: the agent task</h2>",
        "<p class='note'>One request that reads a ~24K-token codebase and writes a new module plus tests. Each panel has its "
        "own scale. Read = prompt tokens / time to first token; write = output tok/s while streaming; total = output "
        "tokens / wall time; answer = visible tokens / wall time.</p>",
        rw_panels(rows),
        "<h2>One-shot 3D Snake game (Python + Ursina)</h2>",
        "<p class='note'>Output tok/s for one complete game file. Hover a bar for tokens, time and whether the code parses.</p>",
        game_bars(rows),
        "<h2>Where the time goes</h2>",
        "<p class='note'>Wall time of one request, split into reading the prompt (time to first token), reasoning "
        "(reasoning tokens at the measured write speed) and writing the answer. Agent task first, then the game.</p>",
        "<h3>Agent task</h3>", time_split(rows, "agent") or "<p class='note'>No agent-task results yet.</p>",
        "<h3>3D Snake game</h3>", time_split(rows, "game"),
    ]
    if any(k.startswith("qwen4fast") for k, _, _ in rows):
        parts.append("<p class='note'>qwen4_fast doesn't report its reasoning-token count, so its reasoning shows as answer time.</p>")
    parts += [
        "<h2>Prompt reading speed</h2>",
        "<p class='note'>Prompt tokens / time to first token, median of 2 runs after a warm-up. A missing point failed "
        "(Basalt's RAM guard stopped the request). Reading speed depends on free RAM and VRAM at the time; each run's "
        "conditions are in matrix.json and docs/BENCHMARKS.md.</p>",
        prefill_chart(results, pk),
    ]
    gt = gpu_table(rows)
    if gt:
        parts += ["<h2>GPU load (reasoning off)</h2>",
                  "<p class='note'>nvidia-smi sampled every 250 ms during each workload. High busy-% at low power means the GPU "
                  "is waiting on memory (experts read from RAM over PCIe), not computing. The RTX 5080 is rated 360 W.</p>", gt]
    parts.append("</div><div id='tip'></div>")
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{esc(title)}</title><style>{CSS}</style></head>"
            f"<body class='viz'>{''.join(parts)}<script>{JS}</script></body></html>")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("matrix")
    p.add_argument("--extra", action="append", default=[], help="bench.py --json files to add (reasoning off only)")
    p.add_argument("--prefill", default="", help="comma list of config keys for the prefill chart (default: all)")
    p.add_argument("--context", default="RTX 5080 16 GB driving the desktop, Core Ultra 9 285K, 32 GB RAM, Windows 11.")
    p.add_argument("--out")
    a = p.parse_args()
    data = json.load(open(a.matrix))
    extras = [load_extra(x) for x in a.extra]
    out = a.out or os.path.join(os.path.dirname(a.matrix), "report.html")
    page = render(data, extras, [k for k in a.prefill.split(",") if k], "Qwen4-35B-A3B on one RTX 5080", a.context)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {out} ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
