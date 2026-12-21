"""Print the Makefile's targets by category: what `make` (or `make help`) shows. Guide: docs/GUIDE.md

It reads the Makefile next to this folder: `##@ Name -- note` starts a category, `target: ## text` lists a target in it
(the rule for $(PRESETS) lists scripts/start.py's presets), `## text` on the line above `NAME ?= value` lists a setting.

  python scripts/make_help.py [make-program]      # the Makefile passes $(MAKE), so examples say gmake where that is make
"""

import os
import re
import shutil
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import start  # noqa: E402

RULE = re.compile(r"^([^\s#:=][^:=]*?)\s*:(?!=)[^#]*##(.*)$")  # targets: [prerequisites] ## text
SETTING = re.compile(r"^(\w+)\s*\?=")


def parse(path):
    """[(title, note, [(name, text)])], [(name, text)], the names in PRESETS :=."""
    sections, settings, presets, doc = [], [], [], None
    with open(path, encoding="utf-8") as f:
        for line in f.read().splitlines():
            if line.startswith("##@"):
                title, _, note = line[3:].strip().partition(" -- ")
                sections.append((title, note, []))
            elif line.startswith("## "):
                doc = line[3:].strip()
                continue
            elif m := RULE.match(line):
                if not sections:
                    sections.append(("Targets", "", []))
                names, text = m[1].strip(), m[2].strip()
                if names == "$(PRESETS)":
                    sections[-1][2].extend((n, what) for n, (what, _, _) in start.PRESETS.items())
                else:  # a pattern rule (install-%) is listed by what its % stands for
                    sections[-1][2].append((names.replace("%", "<engine>"), text))
            elif doc and (m := SETTING.match(line)):
                settings.append((m[1], doc))
            elif line.startswith("PRESETS :="):
                presets = line.split(":=", 1)[1].split()
            doc = None
    return sections, settings, presets


def main():
    make = os.path.splitext(os.path.basename(sys.argv[1]))[0] if len(sys.argv) > 1 and sys.argv[1] else "make"
    sections, settings, presets = parse(os.path.join(common.REPO, "Makefile"))
    names = [n for _, _, rows in sections for n, _ in rows] + [n for n, _ in settings]
    col = max(map(len, names)) + 2
    width = max(60, min(shutil.get_terminal_size((100, 24)).columns, 120) - 1)

    def own(text):  # `make stop` -> `gmake stop` where make is gmake
        return re.sub(r"\bmake (?=[a-z])", make + " ", text)

    def row(name, text):
        text = own(text)
        wrapped = textwrap.wrap(text, width - col - 2) or [""]
        print(f"  {name:<{col}}{wrapped[0]}")
        for more in wrapped[1:]:
            print(" " * (col + 2) + more)

    print(f"Usage: {make} <target> [NAME=value ...]      e.g. {make} daily, {make} check, {make} claude DIR=path")
    print("Guide: docs/GUIDE.md")
    for title, note, rows in sections:
        print(f"\n{title}" + (f": {own(note)}" if note else ""))
        for name, text in rows:
            row(name, text)
    if settings:
        print(f"\nSettings: NAME=value after the target, e.g. {make} daily ARGS=\"--vision off\"")
        for name, text in settings:
            row(name, text)
    if presets and sorted(presets) != sorted(start.PRESETS):
        print(f"\nwarning: PRESETS in the Makefile ({' '.join(presets)}) differ from scripts/start.py "
              f"({' '.join(start.PRESETS)})", file=sys.stderr)


if __name__ == "__main__":
    main()
