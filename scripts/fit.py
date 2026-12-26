"""Which measured setup fits what you are willing to give it, fastest first: the dashboard (`make dashboard`) as a list in the terminal.
The setups, their numbers and the rule that none reads the SSD come from scripts/setups.py.

  make fit                                  # this PC as it is now
  make fit VRAM=10 RAM=12 REASONING=off     # at most 10 GiB of video memory and 12 GiB of RAM, answers without reasoning
  make fit VRAM=8.5 RAM=16 CARD=older       # an RTX 20, 30 or 40 (CARD=amd: engines with an AMD build; no speed was measured on one)

Speeds are this repo's RTX 5080's, on any card you name.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setups  # noqa: E402

KEEP_VRAM, KEEP_RAM = .5, 2.5  # GiB that have to stay free beside a running model, when the budget is what this PC has free


def number(text):
    return float(text) if text else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vram", type=number, help="GiB of video memory it may take (default: what is free here now, less 0.5)")
    ap.add_argument("--ram", type=number, help="GiB of RAM it may take (default: what is available here now, less 2.5)")
    ap.add_argument("--reasoning", choices=["", "off", "on"], default="", help="only answers without, or only with reasoning")
    ap.add_argument("--card", choices=["", "rtx50", "older", "amd"], default="", help="default: this PC's")
    a = ap.parse_args()
    free_vram, free_ram, here = setups.this_pc()
    vram, ram = a.vram or round(free_vram - KEEP_VRAM, 1), a.ram or round(free_ram - KEEP_RAM, 1)
    card = a.card or here
    rows = [r for r in setups.rows()[0] if r["card"] <= vram and r["ram"] <= ram and (card == "rtx50" or not r["rtx50"])
            and (not a.reasoning or r["on"] == (a.reasoning == "on"))]
    print(f"At most {vram:g} GiB of video memory and {ram:g} GiB of RAM, on {dict(rtx50='an RTX 50', older='an RTX 20 to 40', amd='an AMD card')[card]}"
          + (f", reasoning {a.reasoning}" if a.reasoning else "") + (f" (free here now: {free_vram:g} and {free_ram:g})" if not (a.vram and a.ram) else "") + ".\n")
    if not rows:
        print("Nothing measured fits. `make dashboard` shows what each setup misses by.")
        return 0
    print(f"{'write tok/s':>11}  {'whole programs':>14}  {'s each':>6}  {'score':>5}  {'card GiB':>8}  {'RAM GiB':>7}  setup")
    for r in sorted(rows, key=lambda r: -r["write"]):
        code, score = r["code"], r["scores"].get("aa")
        think = {"off": "no reasoning", "lowest": "least reasoning", "free": "reasoning"}.get(r["think"]) or f"reasoning up to {int(r['think']):,} tokens"
        score = f"{'<= ' if r['on'] and r['think'] != 'free' else ''}{score}" if score else "-"  # it was scored with unlimited reasoning
        print(f"{r['write']:>11}  {f'{code["whole"]} of {code["of"]}' if code else '-':>14}  {f'{code["s"]:.0f}' if code else '-':>6}  {score:>5}  "
              f"{r['card']:>8}  {r['ram']:>7}  {r['model']} {r['file']}, {think}\n{'':>63}{r['command']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
