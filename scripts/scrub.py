"""Replace this PC's user paths in committed logs and data with <LOCALLM_HOME> / <repo> / <user> (AGENTS.md: "Nothing only in scratch").

  python scripts/scrub.py docs/benchmarks/2026-12-14-gguf-h2h      # every text file under it; prints what changed
Never run it on a folder a queue is still writing to.
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = os.path.expanduser("~")
HOME = os.environ.get("LOCALLM_HOME") or os.path.join(os.environ["LOCALAPPDATA"], "locallm")
EXT = (".log", ".json", ".jsonl", ".md", ".txt", ".html", ".py", ".ps1")


def pattern(path):
    """The path with \\, \\\\ or / between its parts, a drive as C: or /c, any case."""
    parts = re.split(r"[\\/]", path)
    drive = parts[0][0]
    return re.compile(rf"(?:{drive}:|/{drive}(?=/))" + "".join(r"(?:\\\\|\\|/)" + re.escape(p) for p in parts[1:]), re.I)


RULES = [(pattern(HOME), "<LOCALLM_HOME>"), (pattern(REPO), "<repo>"), (pattern(PROFILE), "<user>")]


def scrub(path):
    with open(path, "rb") as f:
        raw = f.read()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
    text = raw.decode(enc, "surrogateescape" if enc == "utf-8" else "strict")
    n = 0
    for rx, to in RULES:
        text, k = rx.subn(to, text)
        n += k
    if n:
        with open(path, "wb") as f:
            f.write(text.encode(enc, "surrogateescape" if enc == "utf-8" else "strict"))
    return n


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for root in sys.argv[1:]:
        files = [root] if os.path.isfile(root) else [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs]
        for p in files:
            if p.endswith(EXT) and (n := scrub(p)):
                print(f"{n:5} {os.path.relpath(p, REPO)}")
