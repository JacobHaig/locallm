"""Does keep_full_speed() reach what a server starts later, and nothing else? A stand-in server (python) starts a child after
three seconds, as Basalt's launcher does after an idle unload. No model, no card.

  python tree_check.py
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
import common  # noqa: E402

CHILD = "import time; time.sleep(8)"
SERVER = f"import subprocess, sys, time; time.sleep(3); print(subprocess.Popen([sys.executable, '-c', {CHILD!r}]).pid, flush=True); time.sleep(8)"


def start():
    return subprocess.Popen([sys.executable, "-c", SERVER], stdout=subprocess.PIPE, text=True)


kept, left = start(), start()  # the second one is nobody's business
common.keep_full_speed(kept)
time.sleep(0.5)
got = {"server": common.at_full_speed([kept.pid]), "other program": common.at_full_speed([left.pid])}
child, other = int(kept.stdout.readline()), int(left.stdout.readline())
time.sleep(2.5)
got |= {"server's later child": common.at_full_speed([child]), "other program's child": common.at_full_speed([other]),
        "tree": common.process_tree(kept.pid) == {kept.pid, child}}
t = time.perf_counter()
common.full_speed(common.process_tree(kept.pid))
got["ms a round"] = round(1000 * (time.perf_counter() - t), 1)
kept.kill(), left.kill()
os.environ["LOCALLM_FULL_SPEED"] = "0"
off = start()
common.keep_full_speed(off)
time.sleep(0.5)
got["with LOCALLM_FULL_SPEED=0"] = common.at_full_speed([off.pid])
off.kill()
print(got)
ok = got["server"] and got["server's later child"] and got["tree"] and not (got["other program"] or got["other program's child"] or got["with LOCALLM_FULL_SPEED=0"])
sys.exit(0 if ok else "FAILED")
