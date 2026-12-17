"""Textual RTL mutation operators for non-LLM search baselines.

Mutations act on comment-stripped code outside the module header (ports/parameters are never mutated, so
interface changes are not generated — the lint tier would reject them anyway). Each operator returns a list of
(description, new_text) for every applicable site; ``random_mutant`` picks one uniformly.

These operators deliberately include *plausible optimizations that may be wrong* (narrowing a width, dropping a
loop iteration, folding a term) because those are the edits an optimizer under PPA pressure tends to find.
"""

from __future__ import annotations

import random
import re

from .candidate import _strip_comments

_BODY_START = re.compile(r"\)\s*;", re.MULTILINE)   # end of the module port list


def _body_span(text: str) -> tuple[int, int]:
    m = re.search(r"\bmodule\b", text)
    if not m:
        return 0, len(text)
    end = _BODY_START.search(text, m.end())
    start = end.end() if end else 0
    stop = text.rfind("endmodule")
    return start, (stop if stop > start else len(text))


def _sites(text: str, pattern: str, flags=0):
    code = _strip_comments(text)
    lo, hi = _body_span(code)
    for m in re.finditer(pattern, code[lo:hi], flags):
        yield lo + m.start(), lo + m.end(), m


def _replace(text: str, a: int, b: int, new: str) -> str:
    return text[:a] + new + text[b:]


def op_narrow_width(text):
    """[EXPR-1:0] -> [EXPR-2:0] on a declaration (saves a bit of datapath)."""
    out = []
    for a, b, m in _sites(text, r"(logic|wire|reg)\s*\[([^\]:]+)-1:0\]"):
        out.append((f"narrow width of declaration at {a}", _replace(text, a, b, f"{m.group(1)} [{m.group(2)}-2:0]")))
    return out


def op_loop_bound(text):
    """i < N -> i < N - 1 (drops the last iteration), and i >= 0 -> i >= 1."""
    out = []
    for a, b, m in _sites(text, r"(\w+)\s*<\s*([A-Za-z_]\w*)\s*;"):
        out.append((f"loop bound {m.group(0)} -1", _replace(text, a, b, f"{m.group(1)} < {m.group(2)} - 1;")))
    for a, b, m in _sites(text, r"(\w+)\s*>=\s*0\s*;"):
        out.append((f"loop bound {m.group(0)} -> >= 1", _replace(text, a, b, f"{m.group(1)} >= 1;")))
    return out


def op_swap_operator(text):
    """Swap a binary operator for a cheaper or similar one: + -> |, ^ -> |, | -> ^, & -> |, - -> ^."""
    table = {"+": ["|", "^"], "^": ["|"], "|": ["^"], "&": ["|"], "-": ["^"]}
    out = []
    # operators surrounded by spaces only, to avoid touching '<=', '++', '+:', '-:' and part selects
    for a, b, m in _sites(text, r"(?<=\s)([+^|&\-])(?=\s)"):
        for rep in table[m.group(1)]:
            out.append((f"swap '{m.group(1)}' -> '{rep}' at {a}", _replace(text, a, b, rep)))
    return out


def op_drop_term(text):
    """x OP y -> x for OP in {^, |, +} inside an assignment's right-hand side (drops a term)."""
    out = []
    for a, b, m in _sites(text, r"([A-Za-z_][\w\[\]\.:+*\-' ]*?)\s([\^|+])\s([A-Za-z_(][^;]*?)(?=;)"):
        out.append((f"drop term after '{m.group(2)}' at {a}", _replace(text, a, b, m.group(1))))
    return out


def op_invert_condition(text):
    """!x -> x and (x) ? -> (!x) ?."""
    out = []
    for a, b, m in _sites(text, r"!(?!=)\s*([A-Za-z_]\w*(?:\[[^\]]+\])?)"):
        out.append((f"remove negation of {m.group(1)}", _replace(text, a, b, m.group(1))))
    return out


def op_constant(text):
    """Integer literal n -> n +/- 1 in the module body (outside sized literals)."""
    out = []
    for a, b, m in _sites(text, r"(?<![\w'.])(\d+)(?![\w'.])"):
        n = int(m.group(1))
        for v in {n + 1, max(0, n - 1)} - {n}:
            out.append((f"constant {n} -> {v} at {a}", _replace(text, a, b, str(v))))
    return out


OPERATORS = {
    "narrow_width": op_narrow_width,
    "loop_bound": op_loop_bound,
    "swap_operator": op_swap_operator,
    "drop_term": op_drop_term,
    "invert_condition": op_invert_condition,
    "constant": op_constant,
}


def all_mutants(text: str) -> list[tuple[str, str, str]]:
    out = []
    for name, fn in OPERATORS.items():
        for desc, new in fn(text):
            if new != text:
                out.append((name, desc, new))
    return out


def random_mutant(text: str, rng: random.Random, ops: list[str] | None = None) -> tuple[str, str, str] | None:
    names = [n for n in (ops or OPERATORS) if n in OPERATORS]
    rng.shuffle(names)
    for name in names:  # pick an operator uniformly, then a site uniformly
        cands = [(name, d, t) for d, t in OPERATORS[name](text) if t != text]
        if cands:
            return rng.choice(cands)
    return None
