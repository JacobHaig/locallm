"""Can the web pages the models wrote start at all? `node --check` on the script of every stored Tetris and Kanban page, by setup (BIBLE B-461).

"Whole" in the tables only means that a page is complete. This finds a complete page whose JavaScript has a syntax error, so that nothing on it runs.
A page that passes can still be wrong: nobody played them. Needs Node (nothing else here does); checks only, runs nothing.

  python scripts/pagecheck.py [folder of a run ...]    # without one: all of them, ~15 s
"""
import collections
import glob
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

BENCHMARKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "benchmarks")
SCRIPT = re.compile(r"<script(?![^>]*(?:src=|importmap|application/json))[^>]*>(.*?)(?:</script>|$)", re.S)


def check(numbered, folder):
    i, page = numbered
    with open(page, encoding="utf-8", errors="replace") as f:
        text = f.read()
    code = os.path.join(folder, f"{i}.js")
    with open(code, "w", encoding="utf-8") as f:
        f.write("\n;\n".join(SCRIPT.findall(text)))
    r = subprocess.run(["node", "--check", code], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "</html>" not in text.lower():
        return page, "not whole"
    return page, (re.findall(r"SyntaxError.*", r.stderr) or ["error"])[0] if r.returncode else ""


runs = [os.path.basename(os.path.normpath(x)) for x in sys.argv[1:]] or ["*"]
pages = sorted(p for run in runs for p in glob.glob(os.path.join(BENCHMARKS, run, "games", "*.html")))
if not pages:
    sys.exit(f"no web pages in {', '.join(runs)}: nothing was checked")
with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
    results = list(pool.map(lambda p: check(p, tmp), enumerate(pages)))
rows = collections.defaultdict(list)
for page, fault in results:
    kind, setup = re.fullmatch(r"(tetris|kanban)-(.*?)-run\d+\.html", os.path.basename(page)).groups()
    rows[os.path.basename(os.path.dirname(os.path.dirname(page))), setup].append((kind, fault))
print(f"{len(pages)} pages\n{'can start':>9} {'whole':>6}  setup")
for (run, setup), found in sorted(rows.items()):
    whole = [f for _, f in found if f != "not whole"]
    print(f"{sum(not f for f in whole):>9} {f'{len(whole)}/{len(found)}':>6}  {run}  {setup}" + "".join(f"\n{'':18}{k}: {f}" for k, f in found if f and f != "not whole"))
