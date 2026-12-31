"""The dashboard: every number measured here, by category, and a page to pick a model by what you are willing to give it (`make dashboard`). One file without a
server, docs/dashboard.html, made from scripts/dashboard.html, the rows of scripts/setups.py and the figures of scripts/figures.py (all from committed files).
`python scripts/records.py` fails when it is out of date, and `python scripts/records.py runs` writes it again.

  python scripts/dashboard.py            # write docs/dashboard.html
  python scripts/dashboard.py --open     # and open a copy that also knows what is free on this PC right now
"""

import json
import os
import pathlib
import re
import sys
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import figures  # noqa: E402
import setups  # noqa: E402

PAGE = os.path.join(c.REPO, "docs", "dashboard.html")


def data():
    rows, book = setups.rows()
    pages = figures.web_pages()
    for r in rows:
        r["pages"] = pages.get((r["evidence"].split("/")[2], re.sub("[:@]", lambda m: {":": "-", "@": "_"}[m[0]], r["result"]) + ("-reason-on" if r["on"] else "-reason-off")))
    return {"rows": rows, "scores_read": book["scores_read"], "all": figures.everything(book)}


def page(**data):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html"), encoding="utf-8") as f:
        return f.read().replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def build():
    d = data()
    write(PAGE, page(**d))
    c.ok(f"docs/dashboard.html written: {len(d['rows'])} setups, {len(d['all']['runs'])} runs")
    return 0


def main():
    build()
    if "--open" in sys.argv:
        vram, ram, card = setups.this_pc()
        own = os.path.join(c.HOME, "dashboard.html")  # not in the repo: what is free changes by the minute
        write(own, page(**data(), free={"vram": vram, "ram": ram, "gpu": card} if vram else None))
        webbrowser.open(pathlib.Path(own).as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
