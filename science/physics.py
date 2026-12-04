import math, re
def kinetic_energy(m, v): return 0.5 * m * v * v
def projectile_range(v, deg, g=9.81): return v * v * math.sin(2 * math.radians(deg)) / g
def ohm_v(i, r): return i * r
OPS = r"(integrate|integral(?: of)?|differentiate|derivative(?: of)?|diff|solve|simplify|expand|factor|limit)"
def _symbolic(op, body):
    # parse_expr evaluates Python expressions internally; strictly limit its input
    # to mathematical notation before handing it to SymPy.
    if not re.fullmatch(r"[A-Za-z0-9_+*/().,=^%\\-\\s]+", body or "") or "__" in body or "." in body and re.search(r"[A-Za-z_]\\s*\\.", body):
        raise ValueError("Unsupported symbolic expression.")
    if re.search(r"\\b(?:import|exec|eval|open|compile|globals|locals|system|popen)\\b", body, re.I):
        raise ValueError("Unsupported symbolic expression.")
    try:
        import sympy as sp
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor
    except ImportError: raise RuntimeError("Symbolic maths needs sympy. Run: pip install sympy")
    T = standard_transformations + (implicit_multiplication_application, convert_xor)
    x = sp.Symbol("x"); loc = {"x": x, "e": sp.E, "pi": sp.pi}
    P = lambda t: parse_expr(t.strip(), transformations=T, local_dict=loc)
    body = re.sub(r"\b(with respect to|wrt|w\.r\.t\.?)\s*\w*", "", body, flags=re.I).strip()
    L = sp.latex
    if op.startswith("integ"):
        m = re.match(r"(.+?)\s+from\s+(.+?)\s+to\s+(.+)$", body, re.I)
        if m:
            f, a, b = P(m[1]), P(m[2]), P(m[3]); return "\\[\\int_{%s}^{%s} %s\\,dx = %s\\]" % (L(a), L(b), L(f), L(sp.simplify(sp.integrate(f, (x, a, b)))))
        f = P(body); return "\\[\\int %s\\,dx = %s + C\\]" % (L(f), L(sp.integrate(f, x)))
    if op.startswith(("diff", "deriv")):
        f = P(body); return "\\[\\frac{d}{dx}\\left(%s\\right) = %s\\]" % (L(f), L(sp.diff(f, x)))
    if op == "solve":
        eq = sp.Eq(P(body.split("=")[0]), P(body.split("=")[1])) if "=" in body else P(body)
        return "\\[%s \\Rightarrow %s\\]" % (L(eq) if "=" in body else L(eq) + " = 0", L(sp.solve(eq)))
    if op == "limit":
        m = re.match(r"(.+?)\s+as\s+(\w+)\s*(?:->|to)\s*(.+)$", body, re.I)
        if not m: raise ValueError("Use: limit sin(x)/x as x->0")
        f = P(m[1]); return "\\[\\lim_{%s \\to %s} %s = %s\\]" % (m[2], m[3], L(f), L(sp.limit(f, sp.Symbol(m[2]), P(m[3]))))
    f = P(body); fn = {"simplify": sp.simplify, "expand": sp.expand, "factor": sp.factor}[op]; return "\\[%s = %s\\]" % (L(f), L(fn(f)))
import ast, operator
_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCS = {k: getattr(math, k) for k in dir(math) if not k.startswith("_") and callable(getattr(math, k))}
_FUNCS.update(kinetic_energy=kinetic_energy, projectile_range=projectile_range, ohm_v=ohm_v, abs=abs, round=round, min=min, max=max)
_CONST = {"pi": math.pi, "e": math.e, "tau": math.tau, "inf": math.inf}
def safe_eval(expr):
    """Arithmetic only: numbers, + - * / // % **, math functions. No attribute access, names or builtins (eval() allowed sandbox escapes and 9**9**9 hangs)."""
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 10000 or (isinstance(a, int) and abs(a) > 1 and abs(b) * math.log2(abs(a)) > 100000)):
                raise ValueError("That power is too large to calculate.")
            return _BIN[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN: return _UN[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Name) and n.id in _CONST: return _CONST[n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUNCS and not n.keywords:
            return _FUNCS[n.func.id](*[ev(a) for a in n.args])
        raise ValueError("Unsupported expression. Use numbers, + - * / ** %, and functions like sqrt(), sin(), log().")
    return ev(ast.parse(expr.strip(), mode="eval"))
def calc(expr):
    e = expr.strip(); m = re.match(r"^" + OPS + r"\s+(.+)$", e, re.I)
    if m: return _symbolic(m[1].lower().split()[0], m[2])
    try: return safe_eval(e.replace("^", "**"))
    except (SyntaxError, ValueError) as err:
        if isinstance(err, ValueError) and "too large" in str(err): raise
        try: return _symbolic("simplify", e)
        except Exception: raise err


_EHRENFEST = """The Ehrenfest theorem is a result in **quantum mechanics** (Paul Ehrenfest, 1927). It relates the time evolution of quantum expectation values to classical-looking equations of motion. It is not a theorem about time-reversal invariance or an invariant probability distribution.

For an observable A with possible explicit time dependence:

\\[\\frac{d\\langle A\\rangle}{dt}=\\frac{i}{\\hbar}\\langle[H,A]\\rangle+\\left\\langle\\frac{\\partial A}{\\partial t}\\right\\rangle.\\]

For a one-dimensional particle with H=p²/(2m)+V(x), this gives:

\\[\\frac{d\\langle x\\rangle}{dt}=\\frac{\\langle p\\rangle}{m},\\qquad \\frac{d\\langle p\\rangle}{dt}=-\\left\\langle\\frac{dV}{dx}\\right\\rangle.\\]

These equations show that expectation values obey classical-looking equations, although in general \\langle V'(x)\\rangle is not equal to V'(\\langle x\\rangle). The theorem therefore does not say that a quantum system follows a single classical trajectory."""

def known_science_answer(question):
    """Small verified knowledge guard for commonly confused core physics results."""
    q = (question or '').casefold()
    if 'ehrenfest' in q and any(k in q for k in ('theorem', 'time reversal', 'probability', 'explain', 'what is', 'who is')):
        return _EHRENFEST
    return None
