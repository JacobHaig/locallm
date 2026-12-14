# (reply's answer, dataset's answer, same?) for math_equal: every case here came up in a real run or guards against one.
MATH_CASES = [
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
    guarded = humaneval_check(rows[0], "import os\nos.remove('x')\n" + rows[0]["prompt"] + rows[0]["canonical_solution"])[0]
    print(f"humaneval: {n}/{len(rows)} canonical solutions pass; a wrong one {'passes' if wrong else 'fails'}; "
          f"os.remove {'runs' if guarded else 'is refused'}")
    good &= n == len(rows) and not wrong and not guarded
    print("self-test", "passed" if good else "FAILED")
    return good


