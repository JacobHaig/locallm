def math_norm(s):
    """LaTeX answer clean-up, after Hendrycks et al.'s MATH grader: drop spacing, \\left/\\right, units, degrees,
    ordinals, percent and dollar signs, a leading 'x =', and write \\dfrac, \\frac12, \\frac9{19}, \\sqrt3 and _{5} one way."""
    s = s.strip().replace("\n", " ")
    s = s.replace("\\\\", ";")  # a matrix row break, before the spacing commands below eat a backslash
    s = re.sub(r"\\(?:displaystyle|left|right|big|Big|bigl|bigr)", "", s)
    s = re.sub(r"\\[,;:! ]|\\q?quad", "", s)
    s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")
    s = re.sub(r"\^\s*\{?\\circ\}?|°", "", s)
    s = s.replace("\\%", "").replace("%", "").replace("\\$", "").replace("$", "")
    s = re.sub(r"\^\{?\\text\{(?:st|nd|rd|th)\}\}?$|\^\{(?:st|nd|rd|th)\}$", "", s)  # 12^{\text{th}}
    # a trailing unit after a number: "5 \text{ cm}", "864 \mbox{ inches}^2", "\frac{270}7\text{ degrees}"
    s = re.sub(r"([\d}])\s*\\(?:text|mbox|mathrm)\{\s*[a-zA-Z ]+\}(?:\^\{?\d\}?)?$", r"\1", s)
    s = re.sub(r"\\(?:text|textbf|textrm|mathrm|mathbf|mbox|operatorname)\{([^{}]*)\}", r"\1", s)
    s = s.replace(" ", "").rstrip(".")
    if s.count("=") == 1 and re.fullmatch(r"[a-zA-Z]{1,2}|[a-zA-Z]\([a-z]\)|\\?vec\{?\w\}?|v", s.split("=")[0]):
        s = s.split("=")[1]  # x=5, k=2, f(x)=..., \mathbf{v}=...
    s = re.sub(r"^[a-zA-Z]\\in", "", s)  # x \in [1,2]
    s = re.sub(r"\\frac(\d)(\d)", r"\\frac{\1}{\2}", s)
    s = re.sub(r"\\frac(\d)\{", r"\\frac{\1}{", s)
    s = re.sub(r"\\frac\{([^{}]*)\}(\d)", r"\\frac{\1}{\2}", s)
    s = re.sub(r"\\sqrt(\w)", r"\\sqrt{\1}", s)
    s = re.sub(r"_\{(\w)\}", r"_\1", s)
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
            or (letters and not symbols) or not re.search(r"\d", e) or len(e) > 120 or e.count("**") > 1):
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


def _equal1(a, b):
    """One normalized answer against another: same text, same number, or the same expression."""
    if a == b:
        return True
    va, vb = _value(a), _value(b)
    if va is not None and vb is not None:
        return abs(va - vb) <= 1e-6 * max(1.0, abs(vb))
    return _same_expr(a, b)


def math_equal(got, gold):
    """True when two final answers are the same after clean-up: as text, as numbers, as expressions, as vectors (entry
    by entry, a scalar in front multiplied in), or as unordered lists ('1, -2' against '-2, 1'; not tuples or
    intervals, whose brackets keep order)."""
    a, b = math_norm(got), math_norm(gold)
    if _equal1(a, b):
        return True
    ma, mb = _matrix(a), _matrix(b)
    if ma and mb:
        def entries(m):
            c = _value(m[0]) if m[0] else 1.0
            return [_value(x) * c if c is not None and _value(x) is not None else None for x in m[1]], m
        (xa, ra), (xb, rb) = entries(ma), entries(mb)
        if len(xa) == len(xb) and all(x is not None for x in xa + xb):
            return all(abs(x - y) <= 1e-6 * max(1.0, abs(y)) for x, y in zip(xa, xb))
        return not ra[0] and not rb[0] and len(ra[1]) == len(rb[1]) and all(_equal1(x, y) for x, y in zip(ra[1], rb[1]))
    if "," in a and "," in b and not re.match(r"[(\[{]", a) and not re.match(r"[(\[{]", b):
        pa, pb = a.split(","), b.split(",")
        if len(pa) == len(pb):
            left = list(pb)
            for x in pa:
                hit = next((y for y in left if _equal1(x, y)), None)
                if hit is None:
                    return False
                left.remove(hit)
            return True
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
        got = lines[-1] if lines and 0 < len(lines[-1]) <= 30 else None
    return (got is not None and math_equal(got, str(gold))), got


