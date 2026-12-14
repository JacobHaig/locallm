"""Copy the session's working files that aren't in the repo yet, with user paths replaced by placeholders."""
import pathlib, re, shutil, sys, datetime as dt
S = pathlib.Path(sys.argv[1]); R = pathlib.Path(sys.argv[2])
import os
NAME = re.escape(os.environ["USERNAME"])
SEP = r"(?:\\\\|\\|/)+"
U = r"(?:C:|/c)" + SEP + "Users" + SEP + NAME
SUBS = [
    (U + SEP + "AppData" + SEP + "Local" + SEP + "Temp" + SEP + "claude" + "(?:" + SEP + "[0-9a-f-]+)+" + SEP + "scratchpad", "<scratch>"),
    (U + SEP + "AppData" + SEP + "Local" + SEP + "locallm", "<LOCALLM_HOME>"),
    (U + SEP + "OneDrive" + SEP + "Documents" + SEP + "GitHub" + SEP + "locallm", "<repo>"),
    (U, "<user>"),
]
def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    raw = src.read_bytes()
    for enc in ("utf-8", "cp1252", "latin-1"):  # console logs from PowerShell redirects can be cp1252
        try:
            t = raw.decode(enc); break
        except UnicodeDecodeError:
            pass
    for pat, rep in SUBS:
        t = re.sub(pat, lambda m: rep, t, flags=re.I)
    dst.write_text(t.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    left = re.search(NAME + "(?!Haig/locallm)", t, re.I); assert not left, f"user name left in {src}: " + t[max(0, left.start() - 60):][:120]

def when(p): return dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

# 1. Basalt main build and smoke test, next to the sweep
B = R / "docs/benchmarks/2026-12-14-basalt-main"
for s, d in [("build1.log", "build/build-8a71034.log"), ("build1.log.err", "build/build-8a71034.stderr.log"),
             ("build2.log", "build/build-8a71034-no945.log"), ("build2.log.err", "build/build-8a71034-no945.stderr.log"),
             ("run_build.ps1", "build/run_build.ps1")]:
    copy(S / s, B / d)
for p in (S / "smoke-main").rglob("*"):
    if p.is_file():
        copy(p, B / "smoke" / p.relative_to(S / "smoke-main"))

# 2. Everything else, into the archive
A = R / "docs/archive/2026-12-12-to-14"
LOGS = [  # (scratch name, archive name, related folder, what)
 ("install.log", "2026-12-12-install.log", "", "`install.ps1`: Basalt release and the STQ 3.0 pack"),
 ("basalt-serve.log", "2026-12-12-basalt-stq30-serve.log", "2026-12-12-basalt-stq30-fast.json", "first Basalt start, STQ 3.0 pack, `fast`"),
 ("install-gguf.log", "2026-12-12-install-gguf.log", "", "`install.ps1 -Stack llamacpp`: llama.cpp and the IQ4_XS GGUF"),
 ("llama-fit-auto.log", "2026-12-12-llamacpp-fit-auto.log", "", "llama-server with automatic layer fit"),
 ("llama-nmax2.log", "2026-12-12-llamacpp-nmax2.log", "", "llama-server, second try"),
 ("llama-cache.log", "2026-12-12-llamacpp-cache.log", "", "llama-server, cache try"),
 ("llama-serve.log", "2026-12-12-llamacpp-serve.log", "2026-12-12-llamacpp-iq4xs-fast.json", "llama.cpp IQ4_XS `fast` start used for the first numbers"),
 ("probe-basalt.log", "2026-12-13-probe-basalt.log", "", "`serve.ps1` start with 13.5 GiB VRAM free (low-VRAM warnings)"),
 ("matrix-run.log", "2026-12-13-matrix-basalt-stq30.log", "2026-12-13-matrix", "matrix console, Basalt STQ 3.0 `fast`"),
 ("q4f-download.log", "2026-12-13-qwen4fast-download.log", "", "qwen4_fast IQ3_XXS download"),
 ("q4f-serve.log", "2026-12-13-qwen4fast-serve-1.log", "2026-12-13-matrix", "qwen4_fast start tries (1 of 5)"),
 ("q4f-serve2.log", "2026-12-13-qwen4fast-serve-2.log", "2026-12-13-matrix", "qwen4_fast start tries (2 of 5)"),
 ("q4f-serve3.log", "2026-12-13-qwen4fast-serve-3.log", "2026-12-13-matrix", "qwen4_fast start tries (3 of 5)"),
 ("q4f-serve4.log", "2026-12-13-qwen4fast-serve-4.log", "2026-12-13-matrix", "qwen4_fast start tries (4 of 5)"),
 ("q4f-serve5.log", "2026-12-13-qwen4fast-serve-5.log", "2026-12-13-matrix", "qwen4_fast start tries (5 of 5)"),
 ("nvfp4-download.log", "2026-12-13-nvfp4-download.log", "", "NVFP4 pack download"),
 ("matrix-q4f.log", "2026-12-13-matrix-qwen4fast.log", "2026-12-13-matrix", "matrix console, qwen4_fast `fast`"),
 ("matrix-nvfp4.log", "2026-12-13-matrix-nvfp4.log", "2026-12-13-matrix", "matrix console, NVFP4 modes"),
 ("serve-calib.log", "2026-12-13-serve-calib.log", "", "start used to calibrate the agent prompt (tokens per module)"),
 ("matrix-agent.log", "2026-12-13-matrix-agent.log", "", "agent run that waited for 17 GiB free RAM (12.3 available)"),
 ("desk.log", "2026-12-13-desk.log", "2026-12-13-desktop", "NVFP4 `long` with the desktop as used"),
 ("desk-sweep.log", "2026-12-13-desk-sweep.log", "2026-12-13-desktop", "sweep @base / @novis / @rr1024 / @novis-rr1024 / @base2"),
 ("placement-ab.log", "2026-12-13-placement-ab.log", "2026-12-13-desktop", "A/B @base / @novis, 3 rounds"),
 ("desk-full.log", "2026-12-13-desk-full.log", "2026-12-13-desktop", "NVFP4 `long`, all workloads, desktop as used"),
 ("prefill-share.log", "2026-12-13-prefill-share.log", "2026-12-13-tuning", "`--prefill-cpu-share` sweep"),
 ("prefill-chunk.log", "2026-12-13-prefill-chunk.log", "2026-12-13-tuning", "prompt chunk with CPU share 0"),
 ("read-ab.log", "2026-12-13-read-ab.log", "2026-12-13-tuning", "prompt reading A/B: base, 16K chunk, vision off, 3 rounds"),
 ("chunk-mid.log", "2026-12-13-chunk-mid.log", "2026-12-13-tuning", "chunk auto / 16K / 24K / 32K, 3 rounds"),
 ("pin-fit.log", "2026-12-13-pin-fit.log", "2026-12-13-tuning", "pinned RAM copy: auto, 16K, 16K + RAM reserve 3K / 4K, 3 rounds"),
 ("newdef.log", "2026-12-13-newdef.log", "2026-12-13-tuning", "first start on the new `serve.ps1` defaults"),
 ("busy.log", "2026-12-13-chunk-busy-desktop.log", "2026-12-13-chunk-by-ram", "@bd: chunk sizes with RAM held to a busier desktop, 3 rounds"),
 ("chunk18.log", "2026-12-14-chunk-18gib.log", "2026-12-13-chunk-by-ram", "@c18: 16K vs 8K chunks at ~18 GiB, 3 rounds"),
 ("chunk195.log", "2026-12-14-chunk-195-stopped.log", "2026-12-13-chunk-by-ram", "@c195 first try, stopped before it began (rerun committed as console-c195.log)"),
 ("evals-off.log", "2026-12-14-evals-reasoning-off-full.log", "2026-12-14-evals", "full console of the first reasoning-off eval run; from GSM8K #327 the server returned no tokens (the RAM guard)"),
 ("gpumem-soak.log", "2026-12-14-gpumem-soak.log", "2026-12-14-evals", "Basalt's GPU shared / dedicated memory and available RAM every few seconds in the soak"),
 ("rb-failed.log", "2026-12-14-resident-failed.log", "2026-12-14-resident", "first try: every variant refused the workload name `json` (rerun committed)"),
]
DATA = [
 ("agent-smoke.json", "2026-12-13 agent-prompt smoke result"),
 ("perf-chunk.csv", "2026-12-13 21:38 typeperf counters while reading prompts in chunks (prefill-chunk run)"),
 ("matrix-backfilled.json", "2026-12-13-tuning matrix.json after `backfill.py` added engine facts"),
 ("matrix-before-backfill.json", "2026-12-13-tuning matrix.json before the backfill"),
 ("matrix-before-regrade.json", "2026-12-14-evals matrix.json before the 06:28 re-grade (the grader's first verdicts)"),
 ("matrix-before-regrade2.json", "2026-12-14-evals matrix.json before the 08:01 re-grade"),
 ("basalt-serve-help.txt", "`basalt serve --help` of the v0.7.3 release (2026-12-14 08:09): every engine flag"),
 ("timeline.txt", "timestamped timeline of 2026-12-12/13, rebuilt from the session transcript to backfill the journal"),
 ("first-user-msg.txt", "the opening request, \"Updated Report: Efficient Local LLMs (as of December 12, 2026)\""),
]
SCRIPTS = ["ab_summary.py", "knobs_summary.py", "chunk_summary.py", "lc_summary.py", "math_on_summary.py",
           "soak_summary.py", "wait_summary.py", "spec_summary.py", "main_summary.py", "misses.py", "regrade.py",
           "tables.py", "backfill.py", "strip_host.py", "serve-patch.py", "grader_block.py", "selftest_block.py",
           "memlog.ps1", "memlog2.ps1", "gpumem.ps1", "commitlog.ps1", "ceil.sh", "kv.sh", "community.ps1",
           "finish.sh", "trylama.sh", "sanity.py", "bhelp.ps1", "save_reports.py", "archive.py", "normcmp.py"]
rows_l, rows_d, rows_s = [], [], []
for s, d, rel, what in LOGS:
    copy(S / s, A / "console" / d)
    link = f"[`{rel}`](../../benchmarks/{rel})" if rel else ""
    rows_l.append(f"| [`{d}`](console/{d}) | {when(S / s)} | {what} | {link} |")
for s, what in DATA:
    copy(S / s, A / "data" / s)
    rows_d.append(f"| [`{s}`](data/{s}) | {when(S / s)} | {what} |")
def doc(p):
    for l in p.read_text(encoding="utf-8", errors="replace").splitlines():
        l = l.strip().strip('"').strip("#").strip()
        if l and not l.startswith(("import", "param", "cd ", "!/", ".", "$")):
            return l.replace("|", "\\|")[:140]
    return ""
for s in SCRIPTS:
    copy(S / s, A / "scripts" / s)
    rows_s.append(f"| [`{s}`](scripts/{s}) | {when(S / s)} | {doc(S / s)} |")
(A / "README.md").write_text(f"""# Working files, 2026-12-12 to 2026-12-14

Files from the agent's temporary scratch folder that weren't in the repo yet, saved on 2026-12-14 so nothing is lost
when that folder is cleared. User paths are replaced with `<LOCALLM_HOME>`, `<repo>`, `<scratch>` and `<user>`. The
dated sections in [`../../BENCHMARKS.md`](../../BENCHMARKS.md) and the [journal](../../journal/) tell the story; these
are the raw material behind it. Times are local (Eastern).

Left out on purpose:

- Logs already committed in a benchmark folder (36 of them: console and memory logs, matched line for line apart
  from paths).
- Pages and repositories downloaded from upstream projects (Basalt, llama.cpp, qwen4_fast, QEngine, Unsloth, NVIDIA's
  CUDA manifest, Basalt's community runs): they are linked and pinned in [`LANDSCAPE.md`](../../LANDSCAPE.md) and
  `config/pins.json`, and they are not ours to copy.
- The datasets (MATH-500, AIME 2025): pinned in `config/pins.json`.
- `dxdiag.txt` and two process lists: they hold the machine's name and the user's open programs; the hardware facts
  are in [`TUNING.md`](../../TUNING.md).
- Screenshots and HTML previews of reports that are committed, report drafts (the posted copies are in
  [`../../reports/`](../../reports/)), BENCHMARKS drafts already merged, and mid-run snapshots of committed matrices.

## Logs

Console output of runs whose data is committed in the linked folder.

| File | Time | What | Data |
|---|---|---|---|
""" + "\n".join(rows_l) + """

## Data

| File | Time | What |
|---|---|---|
""" + "\n".join(rows_d) + """

## Scripts

One-off helpers used during the runs: summaries behind the BENCHMARKS tables, memory loggers, and patches since folded
into `scripts/`. They were written for one run each and are kept as written (paths replaced).

| File | Time | Opens with |
|---|---|---|
""" + "\n".join(rows_s) + "\n", encoding="utf-8", newline="\n")
print(len(rows_l), "logs,", len(rows_d), "data,", len(rows_s), "scripts")
