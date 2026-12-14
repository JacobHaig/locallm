"""Drop the machine name from a typeperf CSV header: "\\\\HOST\\Memory\\Pages/sec" -> "\\Memory\\Pages/sec"."""
import re, sys
p = sys.argv[1]
lines = open(p, encoding="utf-8", errors="replace").read().split("\n")
lines[0] = re.sub(r'"\\\\[^\\"]+\\', '"\\\\', lines[0])
open(p, "w", encoding="utf-8").write("\n".join(lines))
print(lines[0][:200])
