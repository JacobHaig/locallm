"""Accuracy checks against the OpenAI-compatible server: does a mode, knob or engine change the answers?

    python scripts/evals.py                               # GSM8K (all 1,319) and HumanEval (164), reasoning off
    python scripts/evals.py --evals gsm8k --limit 250 --thinking
    python scripts/evals.py --selftest                    # the graders against known answers (no server needed)
    python scripts/evals.py --regrade docs/benchmarks/<run>/matrix.json   # grade saved answers again after a fix
    python scripts/matrix.py --configs nvfp4:long,nvfp4:fast --evals gsm8k,humaneval --workloads "" --no-prefill

GSM8K: grade-school word problems, graded on the final number ("Answer: <number>", else the last number written).
HumanEval: 164 Python functions, graded by running the dataset's own tests on the function the model wrote, each in a
separate `python -I` process in a temporary folder with a time limit and the file and process calls disabled. The code
is the local model's; nothing is downloaded or run from elsewhere.
MATH-500: competition problems (the PRM800K subset of MATH), graded on the last \boxed{} answer: the same text after
LaTeX clean-up, the same number, or (for simple expressions with sqrt, pi, fractions) the same value.
AIME 2025: the 30 problems of AIME I and II 2025, integer answers 0-999, graded on the last \boxed{} (else "Answer:").

GSM8K and HumanEval are old and almost certainly in Qwen4's training data, and OpenAI marked HumanEval deprecated
(2026-10); MATH-500 is old too, AIME 2025 newer but public since February 2025. Read the scores as a regression check
between this repo's modes, knobs and engines (same weights), not as the model's skill. AIME has 30 problems: one problem
is 3.3 points, so only large differences mean anything.
The datasets are pinned in config/pins.json ("evals") and cached in <LOCALLM_HOME>/evals.
Reasoning off is greedy, so a rerun gives the same answers; reasoning on samples (Qwen's settings), so it varies.
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import common  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = os.path.join(HERE, "..", "config", "pins.json")
EVALS = ("gsm8k", "humaneval", "math500", "aime25")
# (reasoning off, on). Basalt keeps a quarter of the cap (at most half) for the answer, so thinking gets the rest.
MAX_TOKENS = {"gsm8k": (1024, 16384), "humaneval": (2048, 16384), "math500": (4096, 32768), "aime25": (16384, 40960)}
GIVE_UP = 5  # consecutive failed requests (e.g. Basalt's RAM guard refusing every one) end the set early
TRACE_EVERY = 25  # problems between samples of free RAM

GSM8K_PROMPT = ("Solve this math word problem. Work it out briefly, then write the final answer on the last line as "
                "\"Answer: <number>\" with no units.\n\n{q}")
MATH_PROMPT = ("Solve this problem. Show your working briefly, then give only the final answer, simplified, in "
               "\\boxed{{}}.\n\n{q}")
HUMANEVAL_PROMPT = ("Complete this Python function. Reply with the whole function (and any imports or helpers it "
                    "needs) in one ```python block, no explanation, no tests.\n\n```python\n{p}```")

# Runs before the model's code in every HumanEval check: no deleting, no processes, no network (after human-eval's own
# reliability_guard). The dataset's tests need none of these.
GUARD = """import builtins, os, shutil, subprocess, socket
for _m, _names in ((os, "kill system putenv remove removedirs rmdir fchdir setuid fork forkpty killpg rename renames "
                       "truncate replace unlink fchmod fchown chmod chown chroot lchown chdir startfile spawnl spawnv "
                       "execv execve popen"),
                   (shutil, "rmtree move chown copy copyfile copytree"),
                   (subprocess, "Popen run call check_call check_output getoutput getstatusoutput"),
                   (socket, "socket create_connection")):
    for _n in _names.split():
        if hasattr(_m, _n):
            setattr(_m, _n, None)
builtins.exit = builtins.quit = None
"""


def dataset(name):
    """The pinned dataset's rows, downloaded once into LOCALLM_HOME/evals and checked against its SHA-256."""
    pin = json.load(open(PINS, encoding="utf-8"))["evals"][name]
    path = os.path.join(common.HOME, "evals", pin["file"])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with urllib.request.urlopen(pin["url"], timeout=120) as r, open(path + ".part", "wb") as f:
            f.write(r.read())
        os.replace(path + ".part", path)
    blob = open(path, "rb").read()
    got = hashlib.sha256(blob).hexdigest()
    if got != pin["sha256"]:
        raise SystemExit(f"{path}: SHA-256 {got} is not the pinned {pin['sha256']}; delete it to download again")
    if path.endswith(".gz"):
        blob = gzip.decompress(blob)
    return [json.loads(line) for line in blob.decode("utf-8").splitlines() if line.strip()]


def _number(s):
    s = s.replace(",", "").replace("$", "").strip().rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None


def gsm8k_grade(text, gold):
    """True when the answer's final number equals the dataset's (after '####')."""
    want = _number(gold.split("####")[-1])
    tail = re.findall(r"Answer:\s*\**\s*\$?\s*(-?[\d,]*\.?\d+)", text)
    nums = tail or re.findall(r"-?[\d,]*\.?\d+", text)
    got = _number(nums[-1]) if nums else None
    return got is not None and want is not None and abs(got - want) < 1e-6, got


def last_boxed(text):
    """The contents of the last \\boxed{...} (or \\fbox{...}), braces balanced; None if there is none."""
    i = max(text.rfind("\\boxed"), text.rfind("\\fbox"))
    if i < 0:
        return None
    j = i + (6 if text.startswith("\\boxed", i) else 5)
    if j < len(text) and text[j] == " ":  # \boxed 5
        m = re.match(r" +([^\s$]+)", text[j:])
        return m[1] if m else None
    if j >= len(text) or text[j] != "{":
        return None
    depth = 0
    for k in range(j, len(text)):
        depth += {"{": 1, "}": -1}.get(text[k], 0)
        if depth == 0:
            return text[j + 1:k]
    # The reply ended inside the box (the model sometimes stops right before the closing "}}"): close it.
    return text[j + 1:].rstrip() + "}" * (depth - 1) if len(text) - j < 300 else None


def math_norm(s):
    """LaTeX answer clean-up, after Hendrycks et al.'s MATH grader: drop spacing, \\left/\\right, units, degrees,
    ordinals, percent and dollar signs, a leading 'x =', and write \\dfrac, \\frac12, \\frac9{19}, \\sqrt3 and _{5} one way."""
    s = s.strip().replace("\n", " ")
    s = re.sub(r"\\\\\s*\[[\d.]+\s*(?:pt|em|ex|mm)\]", r"\\\\", s)  # a row break with spacing: \\[6pt]
    s = s.replace("\\\\", ";")  # a matrix row break, before the spacing commands below eat a backslash
    s = re.sub(r"\\(?:displaystyle|left|right|big|Big|bigl|bigr)", "", s)
    s = re.sub(r"\\[,;:! ]|\\q?quad", "", s)
    s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")
    s = re.sub(r"\^\s*\{?\\circ\}?|°", "", s)
    s = s.replace("\\%", "").replace("%", "").replace("\\$", "").replace("$", "")
    s = re.sub(r"(?<=[\w}])\s*\(\s*=[^()]*\)$", "", s)  # "\frac{639}{40}\text{ inches } (=15\frac{39}{40})": the restatement
    # a trailing unit or remark: "5 \text{ cm}", "864 \mbox{ inches}^2", "12\pi \text{ inches per second}",
    # "... + 1 \text{(remainder ...)}"
    s = re.sub(r"(?<=[\w}])\s*\\(?:text|mbox|mathrm)\{\s*(?:[a-zA-Z ]+|\([^{}]*\))\s*\}(?:\^\{?\d\}?)?$", "", s)
    s = re.sub(r"\^\{?\\text\{(?:st|nd|rd|th)\}\}?$|\^\{(?:st|nd|rd|th)\}$", "", s)  # 12^{\text{th}}
    s = re.sub(r"(?<=\S)\s*\\text\{\s*i\.\s*e\.?,?\s*\}.*$", "", s)  # "(-\infty,0] \text{i.e. } y \le 0": the restatement
    s = re.sub(r"\\(?:text|textbf|textrm|mathrm|mathbf|mbox|operatorname)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"(?<=[\w}])\s*\((?:remainder|where|for|with|when|or|and|about|i\.e|units?)\b[^()]*\)$", "", s)  # "+1 (remainder 2)"
    s = re.sub(r"(?<=[\w}])\s*(?:\(\s*\\approx[^()]*\)|\\approx\s*-?[\d.,]+)$", "", s)  # "Navin (\approx 39.57)"
    s = s.replace(" ", "").rstrip(".")
    if s.count("=") == 1 and re.fullmatch(r"[a-zA-Z]{1,2}|[a-zA-Z]\([a-z]\)|\\?vec\{?\w\}?|v", s.split("=")[0]):
        s = s.split("=")[1]  # x=5, k=2, f(x)=..., \mathbf{v}=...
    s = re.sub(r"^[a-zA-Z]\\in", "", s)  # x \in [1,2]
    s = re.sub(r"\\frac(\d)(\d)", r"\\frac{\1}{\2}", s)
    s = re.sub(r"\\frac(\d)\{", r"\\frac{\1}{", s)
    s = re.sub(r"\\frac\{([^{}]*)\}(\d)", r"\\frac{\1}{\2}", s)
    s = re.sub(r"\\sqrt(\w)", r"\\sqrt{\1}", s)
    s = re.sub(r"([_^])\{(\w)\}", r"\1\2", s)  # 4210_{5}, x^{8}
    s = s.replace("{,}", ",")
    if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?", s):  # 1,000
        s = s.replace(",", "")
    m = re.fullmatch(r"\(([A-E])\)", s)
    if m:
        s = m[1]
    while len(s) > 2 and s[0] == "{" and s[-1] == "}" and last_boxed("\\boxed" + s) == s[1:-1]:
        s = s[1:-1]
    return s


def _sympy(s, symbols=False):
    """A normalized answer as a sympy expression, or None. Simple expressions only: digits, + - * / ^ ( ), sqrt, pi,
    frac, and (with symbols) single-letter variables. Anything else is compared as text."""
    e = s.replace("\\cdot", "*").replace("\\times", "*").replace("\\pi", "(pi)")
    for _ in range(4):
        e = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", e)
        e = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", e)
    e = e.replace("{", "(").replace("}", ")").replace("^", "**")
    names = set(re.findall(r"[A-Za-z]+", e))
    letters = {n for n in names if len(n) == 1}
    if (not re.fullmatch(r"[0-9A-Za-z.+\-*/() ]*", e) or names - {"sqrt", "pi"} - letters
            or (letters and not symbols) or not re.search(r"\d", e) or len(e) > 200
            or re.search(r"\*\*\s*\(*\s*[\w.]+\s*\)*\s*\*\*|\*\*\s*\(*\s*\d{4}", e)):  # no 9^{9^9}, no 2^{1000}
        return None  # 2+-letter names other than sqrt / pi never reach sympify (it evaluates its input)
    e = re.sub(r"(\d|\))\s*(?=sqrt|\(|pi|[A-Za-z])", r"\1*", e)  # 2sqrt(3), 9a, 2(x+1)
    e = re.sub(r"(?<![A-Za-z])([A-Za-z])(?=\(|\d)", r"\1*", e)  # a(b+1), x2
    e = re.sub(r"\)\s*(?=[A-Za-z0-9])", ")*", e)
    try:
        import sympy
        loc = {"sqrt": sympy.sqrt, "pi": sympy.pi, **{c: sympy.Symbol(c) for c in letters}}
        return sympy.sympify(e, locals=loc)
    except Exception:
        return None


def _value(s):
    """A normalized answer as a number when it is one: 12, -0.5, \\frac{3}{4}, 3/4, 2\\sqrt{3}, \\frac{\\pi}{2}..."""
    try:
        return float(s)
    except ValueError:
        pass
    v = _sympy(s)
    try:
        return float(v) if v is not None else None
    except Exception:
        return None


def _same_expr(a, b):
    """Two expressions in single-letter variables agree at three random points (9a+11 against 11+9a)."""
    ea, eb = _sympy(a, True), _sympy(b, True)
    if ea is None or eb is None or not (ea.free_symbols | eb.free_symbols):
        return False
    import random
    rnd = random.Random(0)
    syms = sorted(ea.free_symbols | eb.free_symbols, key=str)
    for _ in range(3):
        pt = {x: rnd.uniform(1.1, 2.9) for x in syms}
        try:
            va, vb = complex(ea.evalf(subs=pt)), complex(eb.evalf(subs=pt))
        except Exception:
            return False
        if abs(va - vb) > 1e-6 * max(1.0, abs(vb)):
            return False
    return True


def _matrix(s):
    """[scalar, entries] of 'c\\begin{pmatrix}a;b\\end{pmatrix}' (after math_norm), or None."""
    m = re.fullmatch(r"(.*?)\\begin\{[pb]matrix\}(.*)\\end\{[pb]matrix\}", s)
    return (m[1], [x for x in re.split(r"[;&]", m[2])]) if m else None


def _ijk(s):
    """A normalized 'a i + b j + c k' vector (\\mathbf{i} is plain i by then) as [a, b, c] numbers, or None."""
    e = _sympy(s, True)
    syms = {str(x): x for x in e.free_symbols} if e is not None else {}
    if not syms or not set(syms) <= {"i", "j", "k"}:
        return None
    import sympy
    e = sympy.expand(e)
    out = [e.coeff(syms[c]) if c in syms else sympy.Integer(0) for c in "ijk"]
    if sympy.simplify(e - sum(out[n] * syms[c] for n, c in enumerate("ijk") if c in syms)) != 0:
        return None
    try:
        return [float(x) for x in out]
    except TypeError:
        return None


def _equal1(a, b):
    """One normalized answer against another: same text, same number, or the same expression."""
    if a == b:
        return True
    va, vb = _value(a), _value(b)
    if va is not None and vb is not None:
        return abs(va - vb) <= 1e-6 * max(1.0, abs(vb))
    return _same_expr(a, b)


def _items(s):
    """An unordered list's items: '1,-2' or a set '\\{1\\pm\\sqrt{5},-2\\}', a\\pmb written out as a+b and a-b. None for one
    value, or for tuples and intervals (their brackets keep order)."""
    if s.startswith("\\{") and s.endswith("\\}"):
        s = s[2:-2]
    elif re.match(r"[(\[{]", s):
        return None
    out = []
    for x in s.split(","):
        out += [x.replace("\\pm", "+"), x.replace("\\pm", "-")] if x.count("\\pm") == 1 else [x]
    return out if len(out) > 1 else None


_VAR = r"[a-zA-Z]|\\(?:alpha|beta|gamma|delta|theta|lambda|mu|sigma|tau|phi|omega|rho|epsilon|varepsilon)"


def _ineq_interval(s):
    """A normalized inequality answer as interval notation: '3<\\lambda\\le4' -> '(3,4]', 'y\\le0' -> '(-\\infty,0]',
    'x<2orx>3' -> '(-\\infty,2)\\cup(3,\\infty)'. None unless every part is a chain in one variable."""
    s = re.sub(r"\\leqslant|\\leq|\\le(?!ft|ss)|\u2264", "\u2264", s)  # spaces are gone: "0\\lex"
    s = re.sub(r"\\geqslant|\\geq|\\ge(?!ts)|\u2265", "\u2265", s)
    s = s.replace("\\lt", "<").replace("\\gt", ">")
    if not re.search("[<>\u2264\u2265]", s):
        return None
    out = []
    for part in re.split(r"\\cup|\\lor|or|,", s):
        t = re.split("([<>\u2264\u2265])", part)
        up = {"<": ")", "\u2264": "]"}
        down = {">": ")", "\u2265": "]"}
        if len(t) == 3 and re.fullmatch(_VAR, t[0]) and t[2]:
            op, c = t[1], t[2]
            out.append(f"(-\\infty,{c}{up[op]}" if op in up else f"{'(' if op == '>' else '['}{c},\\infty)")
        elif len(t) == 3 and re.fullmatch(_VAR, t[2]) and t[0]:
            op, c = t[1], t[0]
            out.append(f"{'(' if op == '<' else '['}{c},\\infty)" if op in up else f"(-\\infty,{c}{down[op]}")
        elif len(t) == 5 and re.fullmatch(_VAR, t[2]) and t[0] and t[4] and t[1] in up and t[3] in up:
            out.append(f"{'(' if t[1] == '<' else '['}{t[0]},{t[4]}{up[t[3]]}")
        elif len(t) == 5 and re.fullmatch(_VAR, t[2]) and t[0] and t[4] and t[1] in down and t[3] in down:
            out.append(f"{'(' if t[3] == '>' else '['}{t[4]},{t[0]}{down[t[1]]}")
        else:
            return None
    return "\\cup".join(out)


def _same_intervals(a, b):
    """Two unions of intervals with the same brackets and endpoints ('+\\infty' as '\\infty')."""
    def parts(s):
        s = s.replace("+\\infty", "\\infty")
        ps = [re.fullmatch(r"([(\[])([^,]+),([^,]+)([)\]])", x) for x in s.split("\\cup")]
        return [(m[1], m[2], m[3], m[4]) for m in ps] if all(ps) else None
    pa, pb = parts(a), parts(b)
    return bool(pa and pb and len(pa) == len(pb) and all(
        x[0] == y[0] and x[3] == y[3] and _equal1(x[1], y[1]) and _equal1(x[2], y[2]) for x, y in zip(pa, pb)))


def math_equal(got, gold):
    """True when two final answers are the same after clean-up: as text, as numbers, as expressions, as vectors (entry
    by entry, a scalar in front multiplied in), or as unordered lists and sets ('1, -2' against '-2, 1', a \\pm b
    against both values). A reply's 'tan A = 2' counts as 2, '(E) Hyperbola' as E, 'East' as 'east', and against an
    interval answer '3 < \\lambda \\le 4' as (3,4], 'x<2 or x>3' as (-\\infty,2)\\cup(3,\\infty)."""
    a, b = math_norm(got), math_norm(gold)
    parts = [re.fullmatch(r"([a-zA-Z])=([^=]+)", x) for x in a.split(",")]
    if len(parts) > 1 and all(parts) and len({m[1] for m in parts}) == 1 and "=" not in b:
        a = ",".join(m[2] for m in parts)  # x=3,x=5,x=7: the list 3,5,7
    m = re.match(r"\(?([A-E])\)", a)
    if re.fullmatch(r"[A-E]", b) and m and (len(a) == 1 or a[0] == "("):
        a = m[1]
    if "=" in a and "=" not in b:
        a = a.rsplit("=", 1)[1]
    if a.isalpha() and b.isalpha():
        a, b = a.lower(), b.lower()
    if _equal1(a, b):
        return True
    ma, mb = _matrix(a), _matrix(b)

    def entries(m):
        c = _value(m[0]) if m[0] else 1.0
        return [_value(x) * c if c is not None and _value(x) is not None else None for x in m[1]], m

    def close(xa, xb):
        return all(abs(x - y) <= 1e-6 * max(1.0, abs(y)) for x, y in zip(xa, xb))

    if ma and mb:
        (xa, ra), (xb, rb) = entries(ma), entries(mb)
        if len(xa) == len(xb) and all(x is not None for x in xa + xb):
            return close(xa, xb)
        return not ra[0] and not rb[0] and len(ra[1]) == len(rb[1]) and all(_equal1(x, y) for x, y in zip(ra[1], rb[1]))
    if mb and not ma and re.search(r"\\mathbf\{[ijk]\}", got):  # 2\mathbf{i} - \mathbf{j} + 3\mathbf{k}
        xa, xb = _ijk(a), entries(mb)[0]
        return bool(xa and len(xb) == 3 and None not in xb and close(xa, xb))
    pa, pb = _items(a), _items(b)
    if pa and pb and len(pa) == len(pb):
        left = list(pb)
        for x in pa:
            hit = next((y for y in left if _equal1(x, y)), None)
            if hit is None:
                return False
            left.remove(hit)
        return True
    if re.fullmatch(r"[(\[].*,.*[)\]]", b):  # an interval answer written as inequalities: 3 < \lambda \le 4
        ia = _ineq_interval(a)
        return ia is not None and _same_intervals(ia, b)
    return False


def math_grade(text, gold):
    """Grade a MATH-500 / AIME reply on its last \\boxed{} answer, else a last "Answer: ..." line, else a short last line
    (a bare "64" or "(E)" when the model forgot the box)."""
    got = last_boxed(text)
    if got is None:
        m = re.findall(r"Answer:\s*\**\s*(.+)", text)
        got = m[-1].strip().strip("*$ ") if m else None
    if got is None:
        lines = [x.strip().strip("*$ ") for x in text.strip().splitlines() if x.strip()]
        got = lines[-1] if lines and 0 < len(lines[-1]) <= 30 and lines[-1].count(" ") <= 2 else None
    return (got is not None and math_equal(got, str(gold))), got


def humaneval_code(text, entry_point):
    """The model's function: the code block that defines entry_point, else the first block, else the whole reply."""
    blocks = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", text, re.S)
    for b in blocks:
        if re.search(rf"def\s+{re.escape(entry_point)}\s*\(", b):
            return b
    return blocks[0] if blocks else text


def humaneval_check(problem, code, timeout=15):
    """Run the dataset's tests on the model's function in a fresh `python -I`. Returns (passed, last error line)."""
    # The prompt first (its imports and helpers; `pass` closes the stub), then the model's function replaces the stub.
    # `__name__` is not "__main__", as in the reference harness (an exec in fresh globals): a reply that ends in
    # `if __name__ == "__main__": doctest.testmod()` would otherwise import doctest, which fails under GUARD.
    program = (GUARD + "__name__ = 'candidate'\n" + problem["prompt"] + "    pass\n\n" + code + "\n\n" + problem["test"] +
               f"\n\ncheck({problem['entry_point']})\n")
    with tempfile.TemporaryDirectory(prefix="locallm-he-") as d:
        path = os.path.join(d, "check.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(program)
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH", "TEMP", "TMP") if k in os.environ}
        try:
            p = subprocess.run([sys.executable, "-I", path], cwd=d, env=env, capture_output=True, text=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            return False, f"timed out after {timeout}s"
    err = (p.stderr.strip().splitlines() or [""])[-1][:200]
    return p.returncode == 0, err


def run_eval(name, url, model, thinking, limit=0, timeout=1800, save_dir=None, tag="", log=print):
    """Ask every problem once; return accuracy, speeds and per-problem results."""
    rows = dataset(name)
    if limit:
        rows = rows[:limit]
    mt = MAX_TOKENS[name][thinking]
    items, rs, answers, trace = [], [], [], []
    t0 = time.time()
    fails = 0
    aborted = None
    for i, row in enumerate(rows):
        if i % TRACE_EVERY == 0:
            trace.append([i, round(time.time() - t0, 1), bench.ram_free_mib()["ram_free_mib"]])
        prompt = (GSM8K_PROMPT.format(q=row["question"]) if name == "gsm8k" else
                  HUMANEVAL_PROMPT.format(p=row["prompt"]) if name == "humaneval" else MATH_PROMPT.format(q=row["problem"]))
        try:
            r, text = bench.stream_chat(url, model, prompt, mt, thinking, timeout)
        except Exception as e:  # e.g. the RAM guard: count it wrong, keep going until GIVE_UP in a row
            items.append({"i": i, "ok": False, "error": f"{type(e).__name__}: {e}"[:200]})
            log(f"  {name} {i}: {items[-1]['error']}")
            fails += 1
            if fails >= GIVE_UP:
                aborted = i + 1 - GIVE_UP
                log(f"  {name}: {GIVE_UP} requests in a row failed from problem {aborted}: the set ends here")
                break
            continue
        fails = 0
        if name == "gsm8k":
            ok, got = gsm8k_grade(text, row["answer"])
            item = {"i": i, "ok": ok, "got": got}
        elif name == "humaneval":
            ok, err = humaneval_check(row, humaneval_code(text, row["entry_point"]))
            item = {"i": i, "id": row["task_id"], "ok": ok, **({"err": err} if not ok else {})}
        else:
            ok, got = math_grade(text, row["answer"])
            item = {"i": i, "id": row.get("unique_id") or row.get("id"), "ok": ok, "got": got}
        item.update({"tokens": r["tokens"], "think": r["reasoning_tokens"], "finish": r["finish"]})
        items.append(item)
        rs.append(r)
        answers.append({"i": i, "ok": ok, "answer": text})
        if (i + 1) % 50 == 0:
            done = sum(x["ok"] for x in items)
            log(f"  {name} {i + 1}/{len(rows)}: {done}/{len(items)} right, {time.time() - t0:.0f}s")
    wall = time.time() - t0
    trace.append([len(items), round(wall, 1), bench.ram_free_mib()["ram_free_mib"]])
    correct = sum(x["ok"] for x in items)
    m = {k: bench.med(rs, k) for k in ("decode_tps", "server_tps", "draft_accept", "ttft_s", "tokens",
                                       "reasoning_tokens", "total_s", "read_tps", "prompt_tokens")}
    out = {"problems": len(rows), "correct": correct, "accuracy": correct / len(rows) if rows else None,
           "hit_max_tokens": sum(x.get("finish") == "length" for x in items),
           "failed_requests": sum("error" in x for x in items),
           "tokens_total": sum(r["tokens"] for r in rs), "wall_s": round(wall, 1),
           "tokens_per_wall_s": sum(r["tokens"] for r in rs) / wall if wall else None,
           "max_tokens": mt, "limit": limit, "aborted_at": aborted, "ram_trace": trace, "median": m, "items": items}
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        with open(os.path.join(save_dir, f"{name}{tag}.jsonl"), "w", encoding="utf-8") as f:
            for a in answers:
                f.write(json.dumps(a, ensure_ascii=False) + "\n")
    log(f"{name:<10} {correct}/{len(rows)} right ({out['accuracy']:.1%}), write {bench.fmt(m['decode_tps'], '.0f')} tok/s "
        f"(median), {out['tokens_total']:,} tokens in {wall:.0f}s ({bench.fmt(out['tokens_per_wall_s'], '.0f')} tok/s "
        f"overall), {out['hit_max_tokens']} hit max_tokens, {out['failed_requests']} failed"
        + (f", ended at problem {aborted}" if aborted is not None else ""))
    return out


# (reply's answer, dataset's answer, same?) for math_equal: every case here came up in a real run or guards against one.
MATH_CASES = [
    (r"\textbf{(B)}\ 3\left(1 + \tfrac{r}{10}\right)^x = 7", r"\text{(B)}", 1), (r"\text{(C)}\ x = 7", r"\text{(B)}", 0),
    (r"\text{Navin (about \$39.57 per day)}", r"\text{Navin}", 1), (r"\text{Evelyn (about \$39.57 per day)}", r"\text{Navin}", 0),
    (r"\dfrac{639}{40}\text{ inches } \left(=15\tfrac{39}{40}\right)", r"\frac{639}{40}", 1),
    (r"\dfrac{629}{40}\text{ inches } \left(=15\tfrac{39}{40}\right)", r"\frac{639}{40}", 0),
    (r"\dfrac{\pi}{2}", r"\frac{\pi}{2}", 1), (r"\left( 3, \frac{\pi}{2} \right)", r"(3,\frac{\pi}{2})", 1), ("0.5", r"\frac12", 1),
    (r"\frac{\sqrt3}{2}", r"\frac{\sqrt{3}}{2}", 1), (r"\frac{1}{2}\sqrt{3}", r"\frac{\sqrt{3}}{2}", 1), (r"90^\circ", "90", 1),
    ("x = 5", "5", 1), ("1{,}000", "1000", 1), (r"\text{(C)}", r"\text{(C)}", 1), ("(C)", "C", 1), (r"5 \text{ cm}", "5", 1),
    (r"\$18.90", "18.90", 1), (r"2\sqrt{3}", r"\sqrt{12}", 1), ("6", "7", 0), (r"\frac{3}{4}", "0.7", 0), ("(1,2)", "(2,1)", 0),
    ("12", "1,2", 0), ("9^{9^{9^{9}}}", "1", 0), (r"\text{Evelyn}", r"\text{Evelyn}", 1), (r"x \in [-2,7]", "[-2,7]", 1),
    ("-2, 1", "1,-2", 1), ("1, -2", "-2,1", 1), ("1, -2", "1, 2", 0), ("(3,4]", "[3,4)", 0), ("[1,2]", "[2,1]", 0),
    ("4210_5", "4210_{5}", 1), ("864", r"864 \mbox{ inches}^2", 1), ("15", r"15\mbox{ cm}^2", 1), (r"12^{\text{th}}", "12", 1),
    (r"\dfrac{9}{19}", r"\frac9{19}", 1), (r"\frac{9a + 11}{20}", r"\frac{11+9a}{20}", 1), (r"\frac{9a + 12}{20}", r"\frac{11+9a}{20}", 0),
    (r"\mathbf{v} = \begin{pmatrix} -\frac{1}{3} \\ \frac{2}{3} \\ \frac{5}{3} \end{pmatrix}",
     r"\begin{pmatrix} -1/3 \\ 2/3 \\ 5/3 \end{pmatrix}", 1),
    (r"\dfrac{8}{49}\begin{pmatrix} 2 \\ 6 \\ 3 \end{pmatrix}", r"\begin{pmatrix} 16/49 \\ 48/49 \\ 24/49 \end{pmatrix}", 1),
    (r"\begin{pmatrix} 1 \\ 2 \end{pmatrix}", r"\begin{pmatrix} 2 \\ 1 \end{pmatrix}", 0),
    (r"3 \pm 2\sqrt{2}, -3 \pm 2\sqrt{2}", r"3 \pm 2 \sqrt{2}", 0), ("-0.09", r"\frac{9}{100}", 0),
    (r"\frac{270}{7}", r"\frac{270}7\text{ degrees}", 1), ("x^2+2x+1", "(x+1)^2", 1), ("eval(chr(95))", "1", 0),
    (r"\text{E}", r"\text{(E)}", 1), ("2x", "2y", 0), (r"1+\sqrt{19}, 1-\sqrt{19}", r"1 \pm \sqrt{19}", 1), ("70", "070", 1),
    ("-3", "3", 0), (r"\tan A = 2", "2", 1), (r"\text{East}", r"\text{east}", 1), (r"\text{(E) Hyperbola}", r"\text{(E)}", 1),
    (r"\text{(D) Parabola}", r"\text{(E)}", 0), (r"12\pi \text{ inches per second}", r"12\pi", 1),
    (r"12^{\text{th}}\ \text{grade}", "12", 1), (r"\{-2,\;1+\sqrt5,\;1-\sqrt5\}", r"\{1\pm\sqrt{5},-2\}", 1),
    (r"\{-2,\;1+\sqrt5\}", r"\{1\pm\sqrt{5},-2\}", 0),
    (r"x^{8}+x^{7}+x^{6}+x^{5}+x^{4}+x^{3}+x^{2}+x+1\ \ \text{(remainder } 2\text{)}", "x^8 + x^7 + x^6 + x^5 + x^4 + x^3 + x^2 + x + 1", 1),
    ("x^{8}+x^{7}+x+2", "x^8 + x^7 + x + 1", 0), (r"\sin T = \dfrac{\sqrt{21}}{5}", r"\frac{\sqrt{21}}{5}", 1), (r"\square = 3", "3", 1),
    ("x^2-x", "x(x-1)", 1), ("2^{1000}", "1", 0), (r"\text{Eve}", r"\text{east}", 0), ("f(x)", "f(x)", 1),
    (r"3 < \lambda \le 4", "(3,4]", 1), (r"3 \le \lambda \le 4", "(3,4]", 0), (r"y \le 0", r"(-\infty, 0]", 1),
    ("y < 0", r"(-\infty, 0]", 0), (r"x<2 \text{ or } x>3", r"(-\infty, 2) \cup (3, \infty)", 1),
    (r"x<2 \text{ or } x>4", r"(-\infty, 2) \cup (3, \infty)", 0), (r"x \geq \frac12", r"[0.5,\infty)", 1),
    (r"4 \ge x > 3", "(3,4]", 1), (r"x \le 4", "(3,4]", 0), (r"\text{Navin} \;(\approx \$39.57)", r"\text{Navin}", 1),
    (r"\frac{\pi}{4} \approx 0.785", r"\frac{\pi}{4}", 1), (r"\text{Nate} \;(\approx \$39.57)", r"\text{Navin}", 0),
    (r"(-\infty,\,0] \quad \text{i.e. } y \le 0", r"(-\infty, 0]", 1), (r"(-\infty,\,1] \quad \text{i.e. } y \le 1", r"(-\infty, 0]", 0),
    (r"\dfrac{16}{49}\mathbf{i}+\dfrac{48}{49}\mathbf{j}+\dfrac{24}{49}\mathbf{k}", r"\begin{pmatrix} 16/49 \\ 48/49 \\ 24/49 \end{pmatrix}", 1),
    (r"\dfrac{16}{49}\mathbf{i}+\dfrac{48}{49}\mathbf{j}-\dfrac{24}{49}\mathbf{k}", r"\begin{pmatrix} 16/49 \\ 48/49 \\ 24/49 \end{pmatrix}", 0),
    (r"2\mathbf{i} - \mathbf{j}", r"\begin{pmatrix} 2 \\ -1 \\ 0 \end{pmatrix}", 1),
    (r"x = 3,\ x = 5,\ x = 7", "3, 5, 7", 1), (r"x = 3,\ x = 5", "3, 5, 7", 0), (r"x = 3,\ y = 5", "3, 5", 0),
    (r"\begin{pmatrix} -\dfrac{1}{3} \\[6pt] \dfrac{2}{3} \end{pmatrix}", r"\begin{pmatrix} -1/3 \\ 2/3 \end{pmatrix}", 1),
]


def selftest():
    """The graders against the datasets' own answers and MATH_CASES; HumanEval's canonical solutions pass, a wrong one
    and a guarded os.remove fail. Returns True when all hold."""
    good = True
    rows = dataset("gsm8k")
    n = sum(gsm8k_grade("Answer: " + r["answer"].split("####")[-1].strip(), r["answer"])[0] for r in rows)
    print(f"gsm8k: {n}/{len(rows)} gold answers grade right")
    good &= n == len(rows)
    rows = dataset("math500")
    n = sum(math_grade(r["solution"], r["answer"])[0] for r in rows)
    print(f"math500: {n}/{len(rows)} reference solutions grade right")
    good &= n == len(rows)
    rows = dataset("aime25")
    n = sum(math_grade(f"so \\boxed{{{r['answer']}}}", r["answer"])[0] for r in rows)
    print(f"aime25: {n}/{len(rows)} answers grade right")
    good &= n == len(rows)
    bad = [(g, w) for g, w, want in MATH_CASES if math_equal(g, w) != bool(want)]
    print(f"math_equal: {len(MATH_CASES) - len(bad)}/{len(MATH_CASES)} cases" + (f"; wrong: {bad}" if bad else ""))
    good &= not bad
    rows = dataset("humaneval")
    n = sum(humaneval_check(r, r["prompt"] + r["canonical_solution"])[0] for r in rows)
    wrong = humaneval_check(rows[0], rows[0]["prompt"] + "    return not " + rows[0]["entry_point"] + "\n")[0]
    # Deleting its own (existing) script file would succeed without GUARD; with it, os.remove is None and the check fails.
    guarded = humaneval_check(rows[0], "import os\nos.remove(__file__)\n" + rows[0]["prompt"] + rows[0]["canonical_solution"])[0]
    main = humaneval_check(rows[0], rows[0]["prompt"] + rows[0]["canonical_solution"] +
                           '\nif __name__ == "__main__":\n    import doctest\n    doctest.testmod()\n')[0]
    print(f"humaneval: {n}/{len(rows)} canonical solutions pass; a wrong one {'passes' if wrong else 'fails'}; "
          f"os.remove {'runs' if guarded else 'is refused'}; a doctest main block {'is skipped' if main else 'fails the check'}")
    good &= n == len(rows) and not wrong and not guarded and main
    print("self-test", "passed" if good else "FAILED")
    return good


def regrade(matrix_path, sets=("math500", "aime25", "humaneval")):
    """Grade the saved answers again with this file's graders and update matrix.json (after a grader fix, so every
    run is graded the same way). Keeps the first grade as `correct_first`. Run it only when no matrix.py is writing."""
    data = json.load(open(matrix_path, encoding="utf-8"))
    out = os.path.dirname(matrix_path)
    for key, e in data["results"].items():
        slug = key.replace(":", "-").replace("@", "_")
        for rmode in ("off", "on"):
            for name, v in (e.get(f"evals_{rmode}") or {}).items():
                if name not in sets:
                    continue
                path = os.path.join(out, "evals", f"{name}-{slug}-reason-{rmode}.jsonl")
                if not os.path.exists(path):  # every request failed (a stopped server): no answers were saved
                    print(f"{key:28} {rmode:3} {name:8} no saved answers, left as graded ({v['correct']} / {v['problems']})")
                    continue
                rows = dataset(name)
                answers = {a["i"]: a for a in map(json.loads, open(path, encoding="utf-8"))}
                for it in v["items"]:
                    a = answers.get(it["i"])
                    if a is None:  # a failed request: no answer saved
                        continue
                    row = rows[it["i"]]
                    if name == "humaneval":
                        it["ok"], err = humaneval_check(row, humaneval_code(a["answer"], row["entry_point"]))
                        it.pop("err", None)
                        it.update({"err": err} if not it["ok"] else {})
                    else:
                        it["ok"], it["got"] = math_grade(a["answer"], row["answer"])
                    a["ok"] = it["ok"]
                v.setdefault("correct_first", v["correct"])
                v["correct"] = sum(x["ok"] for x in v["items"])
                v["accuracy"] = v["correct"] / v["problems"] if v["problems"] else None
                with open(path, "w", encoding="utf-8") as f:
                    for i in sorted(answers):
                        f.write(json.dumps(answers[i], ensure_ascii=False) + "\n")
                print(f"{key:28} {rmode:3} {name:8} {v['correct_first']} -> {v['correct']} / {v['problems']}")
    with open(matrix_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def main():
    common.full_speed()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:8090/v1")
    p.add_argument("--model", help="model id (default: first from /v1/models)")
    p.add_argument("--evals", default=",".join(EVALS), help="comma list of: " + ",".join(EVALS))
    p.add_argument("--limit", type=int, default=0, help="first N problems of each set (0: all)")
    p.add_argument("--thinking", action="store_true", help="leave reasoning on")
    p.add_argument("--save-dir", default="bench-out", help="where each answer is written (one .jsonl per set)")
    p.add_argument("--timeout", type=float, default=1800)
    p.add_argument("--json", help="write the results here")
    p.add_argument("--regrade", metavar="MATRIX_JSON", help="grade the saved MATH-500 / AIME / HumanEval answers of a "
                   "matrix.py run again (after a grader fix) and update it; asks the server nothing")
    p.add_argument("--selftest", action="store_true", help="check the graders against the datasets' own answers and "
                   "known cases; asks the server nothing")
    a = p.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.regrade:
        regrade(a.regrade)
        return
    model = a.model or bench.pick_model(a.url, 30)
    bench.wait_ready(a.url, model, 300, a.thinking)
    res = {}
    for name in [e for e in a.evals.split(",") if e]:
        res[name] = run_eval(name, a.url, model, a.thinking, a.limit, a.timeout, a.save_dir,
                             "-think" if a.thinking else "", lambda s: print(s, flush=True))
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"url": a.url, "model": model, "args": vars(a), "results": res}, f, indent=2)
        print(f"wrote {a.json}")


if __name__ == "__main__":
    main()
