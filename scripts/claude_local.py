"""Run Claude Code on the local server (scripts/start.py) instead of Anthropic's. Guide: docs/GUIDE.md

The settings live in this process only: a `claude` started the normal way still uses your Anthropic account.

  python scripts/claude_local.py --dir C:/code/myproject
  python scripts/claude_local.py --dir C:/code/myproject -p "explain this repo"    # anything else goes to claude
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    p.add_argument("--dir", default=".", help="project folder (default: here)")
    p.add_argument("--url", default="http://127.0.0.1:8090")
    a, rest = p.parse_known_args()
    key = "local"  # any text will do, unless the server was started with LISTEN= and its key
    if os.path.exists(common.API_KEY):
        with open(common.API_KEY, encoding="ascii") as f:
            key = f.read().strip()
    try:
        with urllib.request.urlopen(a.url + "/health", timeout=5) as r:
            health = json.load(r)
    except (OSError, ValueError):
        sys.exit(f"error: no server ready at {a.url}. Start one first: make daily")
    # Claude Code assumes a 1M-token window for a model it doesn't know; give it the server's real one.
    ctx = health.get("max_context") or 65536
    claude = shutil.which("claude") or sys.exit("error: Claude Code is not installed (no `claude` on PATH)")

    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env |= dict.fromkeys(("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
                          "ANTHROPIC_DEFAULT_HAIKU_MODEL"), "qwen4")
    env |= {"ANTHROPIC_BASE_URL": a.url, "ANTHROPIC_AUTH_TOKEN": key, "CLAUDE_CODE_MAX_CONTEXT_TOKENS": str(ctx),
            "CLAUDE_CODE_ATTRIBUTION_HEADER": "0", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
    print(f"Claude Code on {a.url}, context {ctx} tokens", file=sys.stderr)
    proc = subprocess.Popen([claude, *rest], cwd=a.dir, env=env)
    while True:
        try:
            return proc.wait()
        except KeyboardInterrupt:  # Ctrl+C belongs to Claude Code
            pass


if __name__ == "__main__":
    sys.exit(main())
