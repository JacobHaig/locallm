"""The dashboard: pick a model by what you are willing to give it (`make dashboard`). One page without a server, docs/dashboard.html, made from
scripts/dashboard.html and the rows of scripts/setups.py (config/setups.json and the committed benchmarks).

  python scripts/dashboard.py            # write docs/dashboard.html
  python scripts/dashboard.py --open     # and open a copy that also knows what is free on this PC right now
"""

import json
import os
import pathlib
import sys
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import setups  # noqa: E402

PAGE = os.path.join(c.REPO, "docs", "dashboard.html")


def write(path, **data):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html"), encoding="utf-8") as f:
        page = f.read()
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(page.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")))


def main():
    rows, book = setups.rows()
    write(PAGE, rows=rows, scores_read=book["scores_read"])
    print(f"wrote {os.path.relpath(PAGE, c.REPO)}: {len(rows)} setups")
    if "--open" in sys.argv:
        vram, ram, card = setups.this_pc()
        own = os.path.join(c.HOME, "dashboard.html")  # not in the repo: what is free changes by the minute
        write(own, rows=rows, scores_read=book["scores_read"], free={"vram": vram, "ram": ram, "gpu": card} if vram else None)
        webbrowser.open(pathlib.Path(own).as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
