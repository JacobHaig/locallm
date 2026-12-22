"""Replace this PC's user paths in committed logs and data with <LOCALLM_HOME> / <repo> / <user> (AGENTS.md: "Nothing only in scratch").

  python scripts/scrub.py docs/benchmarks/2026-12-14-gguf-h2h      # every text file under it; prints what changed
Never run it on a folder a queue is still writing to; for a file still being written,
  python scripts/scrub.py --stage docs/benchmarks/<run>/matrix.json   # stages a scrubbed copy, leaves the file
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import HOME, REPO  # noqa: E402

PROFILE = os.path.expanduser("~")
EXT = (".log", ".json", ".jsonl", ".md", ".txt", ".html", ".py", ".ps1", ".tsv", ".csv")


def pattern(path):
    """The path with \\, \\\\ or / between its parts, a drive as C: or /c (none on Linux), any case."""
    parts = re.split(r"[\\/]", path)
    drive = parts[0][:1]
    return re.compile((rf"(?:{drive}:|/{drive}(?=/))" if drive else "") + "".join(r"(?:\\\\|\\|/)" + re.escape(p) for p in parts[1:]), re.I)


RULES = [(pattern(HOME), "<LOCALLM_HOME>"), (pattern(REPO), "<repo>"), (pattern(PROFILE), "<user>")]


def scrubbed(raw):
    """The file's bytes with the paths replaced, and how many were."""
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
    errors = "surrogateescape" if enc == "utf-8" else "strict"
    text, n = raw.decode(enc, errors), 0
    for rx, to in RULES:
        text, k = rx.subn(to, text)
        n += k
    return text.encode(enc, errors), n


def scrub(path):
    with open(path, "rb") as f:
        out, n = scrubbed(f.read())
    if n:
        with open(path, "wb") as f:
            f.write(out)
    return n


def stage(path):
    """Put a scrubbed copy in git's index and leave the file alone: for files a running queue still writes."""
    with open(path, "rb") as f:
        out, n = scrubbed(f.read())
    sha = subprocess.run(["git", "hash-object", "-w", "--stdin"], input=out, capture_output=True, check=True, cwd=REPO).stdout
    rel = os.path.relpath(os.path.abspath(path), REPO).replace(os.sep, "/")
    subprocess.run(["git", "update-index", "--add", "--cacheinfo", f"100644,{sha.decode().strip()},{rel}"], check=True, cwd=REPO)
    return n


if __name__ == "__main__":
    args = sys.argv[1:]
    fix = stage if "--stage" in args else scrub
    args = [a for a in args if a != "--stage"]
    if not args:
        sys.exit(__doc__)
    for root in args:
        # A file named on the command line is always handled; a folder's files only by extension (no binaries).
        files = [root] if os.path.isfile(root) else [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs
                                                     if f.endswith(EXT)]
        for p in files:
            if (n := fix(p)) or fix is stage:
                print(f"{n:5} {os.path.relpath(p, REPO)}" + (" (staged)" if fix is stage else ""))
