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
import re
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
          "var(--chart-5,#ee7fac)", "#7c5cd6"]  # 6th: validated with the five (dataviz validate_palette.js, light)


def label(key):
    stack, _, mode = key.partition(":")
    mode, _, tag = mode.partition("@")
    return f"{NAMES.get(stack, stack)} · {mode}" + (f" · {tag}" if tag else "")


def rowlabel(key):
    """label() for a table row header: the tag after the last ' · ' never breaks at its hyphens."""
    head, sep, tag = label(key).rpartition(" · ")
    return esc(head + sep) + f"<span class='nw'>{esc(tag)}</span>" if sep else esc(tag)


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
    game = "game" in cols
    head = "".join(f"<th>{esc(t)}</th>" for _, t in work) + ("<th>Game time</th>" if game else "")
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
        gt = (f'<td class="plain">{g["total_s"]:.0f} s</td>' if g.get("total_s") else '<td class="plain">–</td>') if game else ""
        body.append(f'<tr><th class="rowh">{rowlabel(key)}<span class="tag">{"reasoning on" if rmode == "on" else "reasoning off"}'
                    f'</span></th>{"".join(cells)}{gt}</tr>')
    cg = '<colgroup><col style="width:22%">' + '<col>' * (len(cols) + (1 if game else 0)) + '</colgroup>'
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
    if len(series) > len(SERIES):  # more lines than distinct hues: a table instead of recycled colors
        return prefill_table(series)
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
    # End labels in the right margin for lines that reach the largest prompt, pushed apart (>= 15 px). A line that
    # stops earlier (a smaller max context, or a failed size) is named by the legend only: a label there would sit
    # on the lines that go on.
    ends = sorted(((Y(p[-1][1]), X(p[-1][0]), k) for k, p in series if p[-1][0] >= max(xs) * 0.95))
    placed = []
    for y, x, k in ends:
        y = max(y, placed[-1][0] + 15) if placed else y
        placed.append((y, x, k))
    for y, x, k in placed:
        out.append(f'<text x="{x + 10:.1f}" y="{y + 4:.1f}" class="lbl" paint-order="stroke" stroke="var(--card,#fff)" '
                   f'stroke-width="3">{esc(label(k))}</text>')
    out.append("</svg>")
    legend = "<div class='legend'>" + "".join(f"<span><i style='background:{SERIES[i % len(SERIES)]}'></i>{esc(label(k))}</span>"
                                            for i, (k, _) in enumerate(series)) + "</div>"
    return legend + "".join(out)


def prefill_table(series):
    """Prompt-read speed per config and prompt size, as bars on one scale per size column."""
    nominal = lambda x: min((4096, 16384, 32768, 65536, 131072, 262144, 524288, 1048576), key=lambda n: abs(math.log(x / n)))
    sizes = sorted({nominal(x) for _, p in series for x, _ in p})
    val = {(k, nominal(x)): y for k, p in series for x, y in p}
    vmax = {s: max((v for (k, ss), v in val.items() if ss == s), default=1) for s in sizes}
    head = "".join(f"<th>{s // 1024}K-token prompt</th>" for s in sizes)
    body = "".join(
        f"<tr><th class='rowh'>{rowlabel(k)}</th>"
        + "".join(bar_cell(val.get((k, s)), vmax[s], SERIES[0], f"{label(k)}: {int(s):,}-token prompt read at {fmt(val.get((k, s)))} tok/s")
                  for s in sizes) + "</tr>"
        for k, _ in series)
    return (f"<table class='bars'><colgroup><col style='width:30%'>{'<col>' * len(sizes)}</colgroup>"
            f"<thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table>")


AB_TAG = re.compile(r"@([a-z0-9]+)-(.+)-(\d+)$")  # @<set>-<variant>-<n>; only the sets in AB_SETS count
AB_SETS = {"ab": "A/B: prompt chunk and vision, replicated starts",
           "cm": "A/B: prompt chunk size, replicated starts",
           "pf": "A/B: 16K chunk with a larger RAM reserve (pinned RAM copy), replicated starts",
           "bd": "A/B: prompt chunk on a busier desktop (RAM held at 16.5 GiB available), replicated starts",
           "c18": "A/B: 8K against 16K prompt chunks, RAM held at 18.0 GiB available, replicated starts",
           "c195": "A/B: 8K against 16K prompt chunks, RAM held at 19.5 GiB available, replicated starts",
           "c19": "A/B: 8K against 16K prompt chunks, RAM held at 19.0 GiB available, replicated starts",
           "kn": "A/B: Basalt engine knobs (RAM held at 18.0 GiB available), replicated starts",
           "vr": "A/B: VRAM reserve and drafter window, with long prompts (RAM held at 18.0 GiB available), replicated starts",
           "vp": "A/B: VRAM reserve when another program takes VRAM after load (RAM held at 18.0 GiB available), replicated starts",
           "vq": "A/B: 700 against 400 MiB VRAM reserve when another program takes VRAM after load (RAM held at 16.5 GiB available), replicated starts",
           "pw": "A/B: CPU pool size with Basalt's wait counters on (RAM held at 16.0 GiB available), replicated starts"}


def ab_section(results, set_):
    """Replicated A/B runs (tags @<set>-<variant>-<n>): one row per variant, a dot per start, a tick at the median,
    and a table of the medians."""
    groups = {}
    for k, e in results.items():
        m = AB_TAG.search(k)
        if m and m[1] == set_:
            groups.setdefault(m[2], []).append((int(m[3]), k, e))
    if not groups:
        return ""
    variants = list(groups)  # first-seen order = the rotation order in the sweep file
    # Colour follows the entity: when every variant runs its own prompt chunk, use the chunk colours of the
    # "What decides it" charts; otherwise the rotation order.
    chunks = {v: chunk_of((sorted(groups[v])[0][2].get("sessions") or [{}])[-1]) for v in variants}
    flags = {v: (groups[v][0][2].get("config") or {}).get("engine_args") or "defaults" for v in variants}
    for v in variants:  # a program taking VRAM after load (matrix.py --vram-ballast-mib) is part of the variant
        vb = ((sorted(groups[v])[0][2].get("sessions") or [{}])[-1]).get("vram_ballast")
        if vb:
            flags[v] = ("" if flags[v] == "defaults" else flags[v] + " ") + f"+ {vb['mib']} MiB VRAM taken after load"
    # When the first variant runs the defaults (or flags every other variant also starts with, e.g. diagnostics), every
    # other row is read against it: a dashed line at its median in each panel, and the change in the table.
    base = flags[variants[0]]
    ref = variants[0] if len(variants) > 2 and (base == "defaults" or all(flags[v].startswith(base) for v in variants)) else None
    if len(set(chunks.values())) == len(variants) and all(c in CHUNKS for c in chunks.values()):
        colour = {v: SERIES[CHUNKS.index(chunks[v]) % len(SERIES)] for v in variants}
    elif len(variants) <= len(SERIES):
        colour = {v: SERIES[i] for i, v in enumerate(variants)}
    else:  # more variants than hues: the row label carries identity, never a recycled hue
        colour = {v: SERIES[0] for v in variants}
    pf = lambda e, n: ((e.get("prefill") or {}).get(n) or {}).get("median", {}).get("prefill_tps")
    off = lambda e, w, m: metric((e.get("reasoning_off") or {}).get(w), m)
    if set_ == "kn":  # engine knobs: mostly about writing, so every writing workload
        panels = [(f"{t}: write tok/s", lambda e, w=w: off(e, w, "write")) for t, w in
                  (("Prose", "prose"), ("Code", "code"), ("Code edit", "edit"), ("3D Snake game", "game"),
                   ("Agent task", "agent"))] + [("Agent task: read tok/s", lambda e: off(e, "agent", "read"))]
    elif set_ in ("vr", "vp", "vq", "pw"):  # the reserve gives the expert cache more slots: writing, and reading short and long prompts
        panels = [(f"{t}: write tok/s", lambda e, w=w: off(e, w, "write")) for t, w in
                  (("Code", "code"), ("3D Snake game", "game"), ("Agent task", "agent"))] + [
                  ("Agent task: read tok/s", lambda e: off(e, "agent", "read")),
                  ("32K prompt: read tok/s", lambda e: pf(e, "prefill_32k")),
                  ("128K prompt: read tok/s", lambda e: pf(e, "prefill_128k"))]
    else:
        panels = [("Agent task: read tok/s", lambda e: off(e, "agent", "read")),
                  ("32K prompt: read tok/s", lambda e: pf(e, "prefill_32k")),
                  ("128K prompt: read tok/s", lambda e: pf(e, "prefill_128k")),
                  ("Agent task: write tok/s", lambda e: off(e, "agent", "write"))]
    out = []
    for title, get in panels:
        pts = {v: [(n, k, e, get(e)) for n, k, e in sorted(groups[v])] for v in variants}
        vals = [y for v in variants for *_, y in pts[v] if y]
        if not vals:
            continue
        # Dots, not bars: the axis need not start at zero. Zoom to the data so a ~5% gap is visible.
        vmax, vmin = max(vals), min(vals)
        step = next(s for s in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000) if (vmax - vmin) * 1.3 / s <= 5)
        lo = max(0, int((vmin - (vmax - vmin) * 0.15) // step * step))
        hi = int(-(-(vmax + (vmax - vmin) * 0.1) // step) * step)
        W, left, right, top, rowh = 380, 120, 14, 8, 26
        H = top + rowh * len(variants) + 24
        X = lambda y: left + (y - lo) / max(hi - lo, 1) * (W - left - right)
        svg = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="{esc(title)}">']
        for t in range(lo, hi + 1, step):
            tick = f"{t / 1000:g}K" if vmax >= 3000 else str(t)
            svg.append(f'<line x1="{X(t):.1f}" y1="{top}" x2="{X(t):.1f}" y2="{H - 20}" class="grid"/>'
                       f'<text x="{X(t):.1f}" y="{H - 6}" class="axis" text-anchor="middle">{tick}</text>')
        ref_ys = [p[3] for p in pts[ref] if p[3]] if ref else []
        if ref_ys:
            svg.append(f'<line x1="{X(statistics.median(ref_ys)):.1f}" y1="{top}" x2="{X(statistics.median(ref_ys)):.1f}" '
                       f'y2="{H - 20}" stroke="var(--muted-foreground,#666)" stroke-width="1.5" stroke-dasharray="4 3"/>')
        for i, v in enumerate(variants):
            y = top + i * rowh + rowh / 2
            c = colour[v]
            svg.append(f'<text x="{left - 8}" y="{y + 4:.1f}" class="lbl" text-anchor="end">{esc(v)}</text>')
            ys = [p[3] for p in pts[v] if p[3]]
            if ys:
                med = statistics.median(ys)
                svg.append(f'<line x1="{X(med):.1f}" y1="{y - 9:.1f}" x2="{X(med):.1f}" y2="{y + 9:.1f}" stroke="var(--foreground,#171717)" stroke-width="2"/>')
            for n, k, e, val in pts[v]:
                if not val:
                    continue
                s = (e.get("sessions") or [{}])[-1]
                tip = (f"{v}, start {n} ({(s.get('at') or '')[-5:]}): {val:,.0f} tok/s; "
                       f"{(s.get('ram_free_mib') or 0) / 1024:.1f} GiB free at start"
                       + (f"; {pin_tip(s['engine'])}" if s.get("engine") else ""))
                svg.append(f'<circle cx="{X(val):.1f}" cy="{y:.1f}" r="5" fill="{c}" stroke="var(--card,#fff)" stroke-width="2" '
                           f'class="mark" data-tip="{esc(tip)}"/>')
        svg.append("</svg>")
        out.append(f"<div><h3>{esc(title)}</h3>{''.join(svg)}</div>")
    legend = "<p class='note'>" + " · ".join(f"<b>{esc(v)}</b>: <code>{esc(f)}</code>" for v, f in flags.items()) + "</p>"
    if ref:
        what = "the defaults" if base == "defaults" else "the reference"
        legend += (f"<p class='note'>The dashed line in each panel is the median of <b>{esc(ref)}</b> ({what}); the "
                   "table gives each knob's change against it.</p>")
    pct = lambda m, r: (lambda d: f"{d:+d}%" if d else "±0%")(round(100 * (m / r - 1)))
    med = lambda v, get: (lambda ys: statistics.median(ys) if ys else None)([y for y in (get(e) for _, _, e in groups[v]) if y])
    rows = []
    for v in variants:
        cells = []
        for _, get in panels:
            m, r = med(v, get), (med(ref, get) if ref else None)
            if m is None:
                cells.append("<td>–</td>")
            elif r and v != ref:
                cells.append(f"<td><span class='nw'>{m:,.0f} <small style='color:var(--muted-foreground,#666)'>"
                             f"{pct(m, r)}</small></span></td>")
            else:
                cells.append(f"<td>{m:,.0f}</td>")
        rows.append(f"<tr><th class='rowh'><span class='nw'>{esc(v)}</span></th><td style='text-align:left;white-space:nowrap'><code>{esc(flags[v])}</code></td>"
                    f"<td>{len(groups[v])}</td>{''.join(cells)}</tr>")
    table = ("<table class='plainT'><thead><tr><th>Variant</th><th style='text-align:left'>Flags</th><th>Starts</th>"
             + "".join(f"<th>{esc(t)}</th>" for t, _ in panels) + "</tr></thead><tbody>" + "".join(rows)
             + "</tbody></table><p class='note'>Medians of each start's own median. docs/BENCHMARKS.md quotes the median of all runs pooled, "
             "which can differ by a few tok/s.</p>")
    return legend + "<div class='grid2'>" + "".join(out) + "</div>" + table


CHUNKS = ["auto chunk", "8K chunk", "16K chunk", "24K chunk", "32K chunk", "auto ≤16K"]  # fixed colour order


def chunk_of(session):
    """The prompt chunk a start ran with: Basalt's own settings line if recorded, else the extra flags."""
    v = (session.get("placed") or {}).get("prefill")
    if v is None:
        m = re.search(r"--prefill (\S+)", session.get("engine_args") or "")
        v = m[1] if m else "auto"
    if v.isdigit():
        return f"{int(v) // 1024}K chunk"
    m = re.fullmatch(r"auto:(\d+)", v)
    return f"auto ≤{int(m[1]) // 1024}K" if m else "auto chunk"


def start_points(results):
    """One point per server start that has Basalt's engine facts, with that start's own measurements."""
    pts = []
    for key, e in results.items():
        for s in e.get("sessions") or []:
            eng = s.get("engine") or {}
            if not eng.get("complement_gib"):
                continue
            at = s.get("at")
            mine = lambda w: w if w and w.get("session") in (None, at) else None
            ag = mine((e.get("reasoning_off") or {}).get("agent"))
            pf = mine((e.get("prefill") or {}).get("prefill_32k")) or {}
            args = s.get("engine_args") or ""
            chunk = chunk_of(s)
            pts.append({"key": key, "at": at, "eng": eng, "chunk": chunk, "novis": "--vision off" in args, "args": args,
                        "write": metric(ag, "write"), "read32": (pf.get("median") or {}).get("prefill_tps"),
                        # lent slots with no RAM copy: re-read from the SSD for every prompt chunk
                        "uncovered": max(0, eng["prompt_borrow_slots"] - (eng.get("lend_ram_copies") or 0))
                                     if eng.get("prompt_borrow_slots") else None})
    return pts


def scatter(pts, xget, yget, title, xlab, xfmt, vlines=(), shape=lambda p: "circle"):
    """Dots on two linear axes (neither starts at zero); colour = prompt chunk, hollow = vision off."""
    pts = [p for p in pts if xget(p) is not None and yget(p)]
    if not pts:
        return ""
    xs, ys = [xget(p) for p in pts] + [v for v, _ in vlines], [yget(p) for p in pts]
    nice = lambda span: next(s for s in (0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000)
                             if span / s <= 6)
    xs_, ys_ = nice((max(xs) - min(xs)) or 1), nice((max(ys) - min(ys)) or 1)
    x0, x1 = (min(xs) // xs_) * xs_, -(-max(xs) // xs_) * xs_
    y0, y1 = max(0, (min(ys) // ys_) * ys_), -(-max(ys) // ys_) * ys_
    W, H, l, r, t, b = 380, 250, 46, 12, 10, 40
    X = lambda v: l + (v - x0) / ((x1 - x0) or 1) * (W - l - r)
    Y = lambda v: H - b - (v - y0) / ((y1 - y0) or 1) * (H - t - b)
    out = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="{esc(title)}">']
    v = y0
    while v <= y1 + 1e-9:
        out.append(f'<line x1="{l}" y1="{Y(v):.1f}" x2="{W - r}" y2="{Y(v):.1f}" class="grid"/>'
                   f'<text x="{l - 6}" y="{Y(v) + 4:.1f}" class="axis" text-anchor="end">{v / 1000:g}K</text>' if v >= 1000 else
                   f'<line x1="{l}" y1="{Y(v):.1f}" x2="{W - r}" y2="{Y(v):.1f}" class="grid"/>'
                   f'<text x="{l - 6}" y="{Y(v) + 4:.1f}" class="axis" text-anchor="end">{v:g}</text>')
        v += ys_
    v = x0
    while v <= x1 + 1e-9:
        out.append(f'<text x="{X(v):.1f}" y="{H - b + 16}" class="axis" text-anchor="middle">{xfmt(v)}</text>')
        v += xs_
    out.append(f'<text x="{(l + W - r) / 2:.1f}" y="{H - 6}" class="axis" text-anchor="middle">{esc(xlab)}</text>')
    for i, (v, name) in enumerate(sorted(vlines)):
        out.append(f'<line x1="{X(v):.1f}" y1="{t}" x2="{X(v):.1f}" y2="{H - b}" stroke="var(--foreground,#171717)" '
                   f'stroke-width="1.5" stroke-dasharray="4 3"/>')
    for i, (v, name) in enumerate(v for v in sorted(vlines) if v[1]):
        out.append(f'<text x="{X(v) - 4:.1f}" y="{t + 10 + 13 * i}" class="axis" text-anchor="end" paint-order="stroke" '
                   f'stroke="var(--card,#fff)" stroke-width="3">{esc(name)}</text>')
    for p in sorted(pts, key=lambda p: p["at"] or ""):
        c = SERIES[CHUNKS.index(p["chunk"]) % len(SERIES)] if p["chunk"] in CHUNKS else SERIES[4]
        fill, stroke = ("var(--card,#fff)", c) if p["novis"] else (c, "var(--card,#fff)")
        cx, cy = X(xget(p)), Y(yget(p))
        tip = (f"{label(p['key'])} ({(p['at'] or '')[-5:]}{', ' + p['args'] if p['args'] else ''}): "
               f"{yget(p):,.0f} tok/s; {pin_tip(p['eng'])}")
        if shape(p) == "square":
            out.append(f'<rect x="{cx - 5:.1f}" y="{cy - 5:.1f}" width="10" height="10" fill="{fill}" stroke="{stroke}" '
                       f'stroke-width="2" class="mark" data-tip="{esc(tip)}"/>')
        else:
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{fill}" stroke="{stroke}" stroke-width="2" '
                       f'class="mark" data-tip="{esc(tip)}"/>')
    out.append("</svg>")
    return f"<div><h3>{esc(title)}</h3>{''.join(out)}</div>"


def mechanism_section(results):
    """Why prompt reading and writing moved between starts: Basalt's RAM copy of the experts, start by start."""
    pts = start_points(results)
    if len(pts) < 3:
        return ""
    read = scatter(pts, lambda p: p["uncovered"], lambda p: p["read32"], "32K prompt: read tok/s",
                   "cache slots a prompt chunk borrows that have no RAM copy", lambda v: f"{v:,.0f}")
    # the pin limit as observed: midway between the largest copy that was pinned and the smallest that was refused
    # (the allowance Basalt prints when it refuses is taken later, with more in use, and sits below copies it pinned)
    lines = {}
    for novis in (False, True):
        ok = [p["eng"]["complement_gib"] for p in pts if p["novis"] == novis and p["eng"].get("pinned")]
        no = [p["eng"]["complement_gib"] for p in pts if p["novis"] == novis and p["eng"].get("pinned") is False]
        if ok and no and max(ok) < min(no):
            lines[novis] = (max(ok) + min(no)) / 2
    # one label, left of the leftmost line, so it never sits on the dots between the two lines
    names = " · ".join(f"~{v:.1f} vision {'off' if k else 'on'}" for k, v in sorted(lines.items(), key=lambda kv: kv[1]))
    vl = [(v, f"pin limit: {names}" if i == 0 else "") for i, v in enumerate(sorted(lines.values()))]
    write = scatter(pts, lambda p: p["eng"]["complement_gib"], lambda p: p["write"], "Agent task: write tok/s",
                    "Basalt's RAM copy of the experts (GiB)", lambda v: f"{v:g}", vl,
                    shape=lambda p: "circle" if p["eng"].get("pinned") else "square")
    used = [c for c in CHUNKS if any(p["chunk"] == c for p in pts)]
    legend = ("<div class='legend'>" + "".join(f"<span><i style='background:{SERIES[CHUNKS.index(c) % len(SERIES)]}'></i>{c}</span>"
                                                for c in used)
              + "<span>hollow = vision off</span><span>● pinned · ■ kept pageable</span></div>")
    return legend + "<div class='grid2'>" + read + write + "</div>"


def gpu_table(rows):
    body = []
    for key, rmode, r in rows:
        if rmode != "off":
            continue
        g = (r.get("game", {}).get("median", {}).get("gpu")) or {}
        p = (r.get("prose", {}).get("median", {}).get("gpu")) or {}
        if not g:
            continue
        body.append(f"<tr><th class='rowh'>{rowlabel(key)}</th><td>{fmt(g.get('util_avg'))}%</td><td>{fmt(g.get('power_avg_w'))} W</td>"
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
        body.append(f"<tr><th class='rowh'>{rowlabel(k)}<span class='tag'>reasoning {m}</span></th>{cells}{extra}</tr>")
    head = "".join(f"<th>{t}</th>" for _, t, _ in cols) + "<th>Prompt</th><th>Read time</th><th>Wall time</th>"
    return (f"<table class='bars'><colgroup><col style='width:22%'>{'<col>' * 4}<col style='width:8%'><col style='width:8%'>"
            f"<col style='width:8%'></colgroup><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>")


EVAL_SETS = [("gsm8k", "GSM8K"), ("humaneval", "HumanEval"), ("math500", "MATH-500"), ("aime25", "AIME 2025")]


def wilson(k, n, z=1.96):
    """95% interval of a pass rate (Wilson), as fractions."""
    if not n:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def evals_section(results):
    """Accuracy per config and reasoning mode (scripts/evals.py): one 0-100% bar per set with its 95% interval, how many
    problems flipped against the first config with the same reasoning mode, then the speeds on their own scales."""
    rows = [(k, m, e[f"evals_{m}"]) for m in ("off", "on") for k, e in results.items() if e.get(f"evals_{m}")]
    if not rows:
        return ""
    sets = [(s, t) for s, t in EVAL_SETS if any(s in r for _, _, r in rows)]
    first = {}  # the reference per reasoning mode and set: the first run with no failed request, untagged ones first
    for k, m, r in sorted(rows, key=lambda x: "@" in x[0]):
        for s, _ in sets:
            if s in r and not r[s]["failed_requests"]:
                first.setdefault((m, s), (k, {x["i"]: x["ok"] for x in r[s]["items"]}))
    speed = [("decode", "Write tok/s", SERIES[1]), ("overall", "Overall tok/s", SERIES[2])]
    sv = {}
    for i, (k, m, r) in enumerate(rows):
        for s, _ in sets:
            v = r.get(s)
            if v:
                sv[(i, s, "decode")] = v["median"].get("decode_tps")
                sv[(i, s, "overall")] = v.get("tokens_per_wall_s")
    vmax = {c: max((v for (_, _, cc), v in sv.items() if cc == c and v), default=1) for c, _, _ in speed}
    tables = []
    for s, title in sets:  # one table per set, speed bars on one scale across them
        body = []
        for i, (k, m, r) in enumerate(rows):
            v = r.get(s)
            if not v:
                continue
            lo, hi = wilson(v["correct"], v["problems"])
            acc = v["accuracy"]
            tip = (f"{label(k)}, reasoning {m}: {title} {v['correct']}/{v['problems']} = {acc:.1%} "
                   f"(95% interval {lo:.1%}-{hi:.1%}); {v['hit_max_tokens']} hit max_tokens, {v['failed_requests']} failed")
            cells = [f'<td class="barc" data-tip="{esc(tip)}"><div class="bar" style="width:{max(2, 100 * acc):.1f}%;'
                     f'background:{SERIES[0]}"></div><span>{100 * acc:.1f}%</span>'
                     f'<span class="ci">{v["correct"]}/{v["problems"]} · {100 * lo:.1f}–{100 * hi:.1f}</span>'
                     + (f'<span class="ci warn">{v["failed_requests"]} requests failed'
                        + (f', set ended at {v["aborted_at"]}' if v.get("aborted_at") is not None else "")
                        + ': not a score</span>' if v["failed_requests"] else "") + '</td>']
            fk, fitems = first.get((m, s), (k, {}))
            if v["failed_requests"]:
                cells.append("<td class='na'>–</td>")
            elif fk == k:
                cells.append("<td class='plain'>reference</td>")
            else:
                mine = {x["i"]: x["ok"] for x in v["items"]}
                gained = sum(1 for i2, ok in mine.items() if ok and fitems.get(i2) is False)
                lost = sum(1 for i2, ok in mine.items() if not ok and fitems.get(i2) is True)
                cells.append(f"<td class='plain' data-tip='{esc(f'Against {label(fk)}: right here and wrong there on {gained}, the reverse on {lost}')}'>"
                             f"+{gained} / −{lost}</td>")
            for c, t, col in speed:
                x = sv.get((i, s, c))
                cells.append(bar_cell(x, vmax[c], col, f"{label(k)}, reasoning {m}: {title} {t} {fmt(x)}"))
            med = v["median"]
            think = med.get("reasoning_tokens") or 0
            cells.append(f"<td class='plain'>{fmt(med.get('tokens'))}" + (f" ({fmt(think)} thinking)" if think else "")
                         + f"<span class='tag'>{v['hit_max_tokens']} hit the cap ({v['max_tokens']:,})</span></td>")
            body.append(f"<tr><th class='rowh'>{rowlabel(k)}<span class='tag'>reasoning {m}</span></th>{''.join(cells)}</tr>")
        head = ("<th>Accuracy (right · 95% interval)</th><th>Flipped vs first</th>" + "".join(f"<th>{t}</th>" for _, t, _ in speed)
                + "<th>Tokens / answer</th>")
        tables.append(f"<h3>{esc(title)}</h3><table class='bars'><colgroup><col style='width:20%'><col style='width:24%'>"
                      f"<col style='width:9%'><col><col><col style='width:15%'></colgroup><thead><tr><th></th>{head}</tr></thead>"
                      f"<tbody>{''.join(body)}</tbody></table>")
    return "".join(tables)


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
                if "did not start" in ln:  # a retried engine start: only the last attempt counts
                    ssd = placed.get("ssd_gib") or 0
                elif "experts on SSD (" in ln:
                    ssd = float(ln.split("experts on SSD (")[1].split(" GiB")[0])
            speed = {}
            for w, title in WORK:
                r = (e.get("reasoning_off") or {}).get(w)
                if r and (s["at"] is None or r.get("session") == s["at"]):
                    speed[w] = metric(r, "write")
            out.append({"key": key, "at": s["at"], "free": (s.get("ram_free_mib") or 0) / 1024, "placed": placed,
                        "ssd": ssd, "speed": speed, "args": s.get("engine_args") or e.get("config", {}).get("engine_args", ""),
                        "eng": s.get("engine") or {}})
    out.sort(key=lambda r: (r["at"] or "", r["key"]))
    return out


def pin_tip(eng):
    """Basalt's RAM copy of the experts: its size, whether the driver pinned it, and the prompt path's lending."""
    if not eng.get("complement_gib"):
        return ""
    t = f"RAM copy {eng['complement_gib']:.2f} GiB, " + ("pinned" if eng.get("pinned") else "kept pageable (over the pin budget)")
    if eng.get("lendable_slots"):
        t += f"; {eng.get('lend_ram_copies', 0):,} of {eng['lendable_slots']:,} lendable cache slots have a RAM copy"
    if eng.get("chunk_auto_tokens"):
        t += f"; auto prompt chunk {eng['chunk_auto_tokens']:,} tokens"
    return t


def pin_cell(eng, name):
    if not eng.get("complement_gib"):
        return "<td class='plain'>–</td>"
    ok = eng.get("pinned")
    return (f"<td class='plain' data-tip=\"{esc(name + ': ' + pin_tip(eng))}\">{eng['complement_gib']:.1f}"
            f"<span class='tag'>{'pinned' if ok else '<b>pageable</b>'}</span></td>")


def starts_table(results):
    """Free RAM at start, then a stacked GPU / RAM / SSD bar (one GiB scale), then the speeds that start measured."""
    st = server_starts(results)
    if not st:
        return ""
    gmax = max(r["placed"].get("cuda0_gib", 0) + r["placed"]["ram_gib"] + r["ssd"] for r in st)
    fmax = max(r["free"] for r in st) or 1
    speeds = [(w, t) for w, t in (("code", "Code"), ("game", "3D Snake"), ("agent", "Agent write")) if any(w in r["speed"] for r in st)]
    has_eng = any(r["eng"].get("complement_gib") for r in st)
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
        if has_eng:
            cells = pin_cell(r["eng"], name) + cells
        body.append(f"<tr><th class='rowh'>{rowlabel(r['key'])}<span class='tag'>{esc(when)}"
                    f"{' · ' + esc(r['args']) if r['args'] else ''}</span></th>"
                    f"{bar_cell(r['free'], fmax, 'var(--muted-foreground,#888)', free_tip, 1)}"
                    f"<td class='plain'>{fmt(p.get('engine_free_gib'), 1)}</td>"
                    f"<td class='stack'><div class='stk'>{segs}</div><span>{r['ssd']:.1f}</span></td>{cells}</tr>")
    head = ("<th>Free RAM at start (GiB)</th><th>Basalt saw</th><th>Where the weights went: GPU · RAM · SSD (GiB on SSD)</th>"
            + ("<th>RAM copy (GiB)</th>" if has_eng else "") + "".join(f"<th>{t} tok/s</th>" for _, t in speeds))
    legend = "<div class='legend'>" + "".join(f"<span><i style='background:{c}'></i>{n}</span>" for n, c, _ in parts) + "</div>"
    return (legend + f"<table class='bars'><colgroup><col style='width:24%'><col style='width:11%'><col style='width:7%'>"
            f"<col style='width:24%'>{'<col>' * (len(speeds) + has_eng)}</colgroup><thead><tr><th></th>{head}</tr></thead>"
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
th.rowh{text-align:left;color:var(--foreground,#171717);white-space:normal}
.nw{white-space:nowrap}
.rowh .tag{display:block;font-weight:400;font-size:11.5px;color:var(--muted-foreground,#666);white-space:normal}
td{text-align:right;padding:6px 8px;border-radius:4px}
td.cell{font-weight:600;color:var(--foreground,#171717);cursor:default}
td.best{outline:2px solid var(--foreground,#171717);outline-offset:-2px}
td.na,td.plain{color:var(--muted-foreground,#666)}
td.plain .tag{display:block;font-size:11px;color:var(--muted-foreground,#666)}
td.plain .tag b{color:var(--foreground,#171717)}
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
.bars td.barc span.ci{font-weight:400;font-size:11px;color:var(--muted-foreground,#666)}
.bars td.barc span.ci.warn{display:block;margin-left:0;color:var(--destructive,#c0392b)}
th.grp{text-align:center;border-bottom:1px solid var(--border,#e5e5e5)}
.bars td.stack{text-align:left;padding:6px 4px}.bars td.stack span{font-weight:600;font-size:12px;margin-left:6px;vertical-align:middle}
.stk{display:inline-flex;gap:2px;width:calc(100% - 40px);height:14px;vertical-align:middle}.seg2{height:14px;border-radius:3px;flex-shrink:1}
.grid2{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:4px 28px}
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


EVAL_NOTE = ("<p class='note'>scripts/evals.py, one answer per problem. GSM8K (grade-school math) is graded on the final "
             "number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 (30 problems) on the "
             "last \\boxed{} answer. All are public, likely in the training data: compare modes and knobs, not models. The bar is 0-100%, with its 95% interval beside it; flipped = "
             "problems right here and wrong in the first complete row with the same reasoning mode, and the reverse (same "
             "problems, so a few flips either way is noise from tiny numeric differences). Write = median output tok/s "
             "per answer; overall = all output tokens / wall time, prompt reading and grading included. ")


def render(data, extras, prefill_keys, title, context):
    results = dict(extras)
    results.update(data["results"])
    rows = matrix_rows(results)
    first_at = lambda k: ((results[k].get("sessions") or [{}])[0].get("at") or "")  # start order: drift follows time
    order = lambda r: (["nvfp4", "basalt", "qwen4fast", "llamacpp"].index(r[0].split(":")[0]) if r[0].split(":")[0] in
                       ["nvfp4", "basalt", "qwen4fast", "llamacpp"] else 9, first_at(r[0]), r[0], r[1])
    rows.sort(key=order)
    # Sweeps that ran one workload (the agent task) have their own sections below; when full runs exist, keep the
    # matrix and the per-workload panels to those so they stay readable.
    full = [r for r in rows if len([w for w, _ in WORK if w in r[2]]) >= 3]
    hidden = len({r[0] for r in rows}) - len({r[0] for r in full}) if full else 0
    if full:
        rows = full
    pk = prefill_keys or [k for k in results if results[k].get("prefill")]
    ev = evals_section(results)
    if not rows:  # an accuracy-only matrix: no speed workloads to chart
        parts = ["<div class='viz'>"]
        if ev:
            parts += ["<h2>Accuracy</h2>", EVAL_NOTE + esc(context) + "</p>", ev]
        if pk:
            parts += ["<h2>Prompt reading speed</h2>", prefill_chart(results, pk)]
        parts.append("</div><div id='tip'></div>")
        return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{esc(title)}</title><style>{CSS}</style></head>"
                f"<body class='viz'>{''.join(parts)}<script>{JS}</script></body></html>")
    parts = [
        f"<div class='viz'>{tiles(rows, results)}",
        "<h2>Speed matrix</h2>",
        "<p class='note'>Client-measured tok/s, median of 3 runs. Switch the metric: write (while streaming), total "
        "(including reading the prompt), answer (visible tokens only, so reasoning counts as waiting), read. Shading is "
        "scaled per column (darker = faster for that task); the outlined cell is the column's best. " + esc(context)
        + (f" {hidden} single-workload sweep starts are left out here; they are in the per-start and A/B sections." if hidden else "")
        + "</p>",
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
    mech = mechanism_section(results)
    if mech:
        parts += [
            "<h2>What decides it: Basalt's RAM copy of the experts</h2>",
            "<p class='note'>One dot per server start. Left: each prompt chunk borrows GPU cache slots and their experts "
            "are copied back afterwards, from Basalt's RAM copy when it has one, else re-read from the SSD; the fewer "
            "borrowed slots lack a RAM copy, the faster long prompts read. Smaller chunks borrow fewer slots (auto, ~48K "
            "tokens: ~4,850; 16K: 2,004). Right: Basalt "
            "sizes that RAM copy from free RAM, then pins it only if it fits the GPU's pin budget (dashed: between the "
            "largest copy pinned and the smallest refused); over it, "
            "the copy is kept pageable and writing slows. Hover a dot for the start's numbers.</p>", mech]
    for set_, heading in AB_SETS.items():
        ab = ab_section(results, set_)
        if ab:
            parts += [
                f"<h2>{esc(heading)}</h2>",
                "<p class='note'>Variants started in rotation, so free RAM drifting between starts hits each alike. One dot "
                "per server start (hover for its time and free RAM), the black tick is the median. Look for gaps between "
                "rows that are larger than the spread within a row.</p>", ab]
    if ev:
        parts += ["<h2>Accuracy</h2>", EVAL_NOTE + "</p>", ev]
    parts += [
        "<h2>Read, write, total: the agent task</h2>",
        "<p class='note'>One request that reads a ~24K-token codebase and writes a new module plus tests. Each panel has its "
        "own scale. Read = prompt tokens / time to first token; write = output tok/s while streaming; total = output "
        "tokens / wall time; answer = visible tokens / wall time.</p>",
        rw_panels(rows),
    ]
    has_game = any("game" in r for _, _, r in rows)
    if has_game:
        parts += ["<h2>One-shot 3D Snake game (Python + Ursina)</h2>",
                  "<p class='note'>Output tok/s for one complete game file. Hover a bar for tokens, time and whether the code parses.</p>",
                  game_bars(rows)]
    parts += [
        "<h2>Where the time goes</h2>",
        "<p class='note'>Wall time of one request, split into reading the prompt (time to first token), reasoning "
        "(reasoning tokens at the measured write speed) and writing the answer.</p>",
        "<h3>Agent task</h3>", time_split(rows, "agent") or "<p class='note'>No agent-task results yet.</p>",
    ]
    if has_game:
        parts += ["<h3>3D Snake game</h3>", time_split(rows, "game")]
    if any(k.startswith("qwen4fast") for k, _, _ in rows):
        parts.append("<p class='note'>qwen4_fast doesn't report its reasoning-token count, so its reasoning shows as answer time.</p>")
    parts += [
        "<h2>Prompt reading speed</h2>",
        "<p class='note'>Prompt tokens / time to first token, median of 2 runs after a warm-up. A missing point is a request that failed (Basalt's RAM "
        "guard) or a prompt longer than the mode's context (fast and mtp: 64K). Reading speed depends on free RAM and VRAM at the time; each run's "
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
