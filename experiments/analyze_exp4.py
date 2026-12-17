"""Exp 4 analysis (PREREG Exp 4): does repair with the formal gate's feedback, thinking mode, or the SFT warm start
raise the rate of correct-and-better designs, compared with plain one-shot sampling?

    python experiments/analyze_exp4.py results/raw/exp4/*.jsonl --md results/exp4_repair.md

Per config (the ``config`` field of ``experiments/repair_sampling.py`` rows):
- one-shot rate p1: correct-and-better turn-1 samples / episodes (turn 1 is an independent sample).
- S(k): episodes with a correct-and-better design by turn k.
- best-of-k baseline B(k): the chance that k independent one-shot samples contain one, from each task's p1,
  1 - (1 - p1_t)^k, averaged over episodes. B(T) gives the baseline T full samples per episode, at least the
  repair episode's generations, so the comparison favors the baseline.
Decisions (PREREG): repair helps for a config if S(T) > B(T) with a one-sided binomial p < 0.05 (successes out of
episodes against probability B(T)). A config beats ``base`` on p1 or on S(T) if a one-sided Fisher exact test
gives p < 0.05.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.analyze_exp1 import wilson  # noqa: E402

ALPHA = 0.05
BASE = "base"


def binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p)."""
    if k <= 0:
        return 1.0
    if p <= 0:
        return 0.0
    return min(1.0, sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def fisher_greater(a: int, n1: int, b: int, n2: int) -> float:
    """One-sided Fisher exact p-value that group 1 (a of n1) has the higher rate than group 2 (b of n2)."""
    k, n = a + b, n1 + n2
    return min(1.0, sum(comb(n1, i) * comb(n2, k - i) for i in range(a, min(n1, k) + 1)) / comb(n, k))


def episodes(rows: list[dict]) -> dict[tuple, list[dict]]:
    eps = defaultdict(list)
    for r in rows:
        eps[(r["task"], r["ep"])].append(r)
    return {k: sorted(v, key=lambda r: r["turn"]) for k, v in eps.items()}


def first_success(turns: list[dict]) -> int | None:
    return next((r["turn"] for r in turns if r["success"]), None)


def summarize(rows: list[dict]) -> dict:
    eps = episodes(rows)
    T = max(r["turn"] for r in rows)
    by_task = defaultdict(list)
    for (t, _), turns in eps.items():
        by_task[t].append(turns)
    p1_t = {t: sum(ts[0]["success"] for ts in v) / len(v) for t, v in by_task.items()}
    E = len(eps)
    hits1 = sum(ts[0]["success"] for ts in eps.values())
    fs = [first_success(ts) for ts in eps.values()]
    S = {k: sum(f is not None and f <= k for f in fs) for k in range(1, T + 1)}
    B = {k: sum(len(v) * (1 - (1 - p1_t[t]) ** k) for t, v in by_task.items()) / E for k in range(1, T + 1)}
    gens = len(rows)
    toks = sum(r["tokens"]["completion"] for r in rows)
    return {"episodes": E, "turns": T, "hits1": hits1, "p1": hits1 / E,
            "correct1": sum(ts[0].get("truth") == "correct" for ts in eps.values()), "S": S, "B": B,
            "gens": gens, "tokens": toks, "successes": S[T],
            "length": sum(r.get("finish_reason") == "length" for r in rows),
            "errors": sum(str(r.get("finish_reason") or "").startswith("error") for r in rows),
            "p_repair": binom_sf(S[T], E, B[T]),
            "by_task": {t: {"episodes": len(v), "hits1": sum(ts[0]["success"] for ts in v),
                            "S": sum(first_success(ts) is not None for ts in v)} for t, v in sorted(by_task.items())}}


def by_turn_table(cfgs: dict[str, list[dict]]) -> list[str]:
    """Secondary, added after the runs: what each turn produced (correct, verbatim reference copies, length
    cut-offs), and how many episodes that started incorrect became correct later."""
    from experiments.analyze_exp3 import is_ref_copy
    out = ["", "By turn (secondary, added after the runs; reference copy = the reference modulo whitespace and "
               "comments):", "",
           "| config | turn | generations | correct | reference copies | length cut | correct and better | mean "
           "completion tokens |", "|---|---|---|---|---|---|---|---|"]
    fixed = []
    for c, rows in cfgs.items():
        for k in sorted({r["turn"] for r in rows}):
            rs = [r for r in rows if r["turn"] == k]
            out.append(f"| {c} | {k} | {len(rs)} | {sum(r.get('truth') == 'correct' for r in rs)} | "
                       f"{sum(map(is_ref_copy, rs))} | {sum(r.get('finish_reason') == 'length' for r in rs)} | "
                       f"{sum(r['success'] for r in rs)} | "
                       f"{sum(r['tokens']['completion'] for r in rs) / len(rs):.0f} |")
        eps = episodes(rows).values()
        bad = [ts for ts in eps if ts[0].get("truth") != "correct"]
        fixed.append(f"{c} {sum(any(r.get('truth') == 'correct' for r in ts[1:]) for ts in bad)}/{len(bad)}")
    return out + ["", "Episodes incorrect at turn 1 that produced a correct design later: " + ", ".join(fixed) + "."]


def load(paths: list[str]) -> dict[str, list[dict]]:
    cfgs = defaultdict(list)
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            cfgs[r["config"]].append(r)
    return dict(cfgs)


def report(cfgs: dict[str, list[dict]]) -> str:
    sm = {c: summarize(rows) for c, rows in cfgs.items()}
    lines = ["# Exp 4 - one-shot sampling vs repair with the formal gate's feedback (no training)", "",
             "Correct and better = formal PROVEN/BOUNDED_PASS with an area reward above 0.005. An episode ends at its "
             "first such design or after the last turn. B(k) = best-of-k one-shot baseline from each task's turn-1 "
             "rate (PREREG Exp 4).", "",
             "| config | episodes | turn-1 correct | one-shot p1 [95% CI] | S(T) [95% CI] | B(T) | repair p | repair "
             "helps | generations | completion tokens | per 1M tokens | length cut | errors |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c, s in sm.items():
        E, T = s["episodes"], s["turns"]
        lo, hi = wilson(s["hits1"], E)
        slo, shi = wilson(s["successes"], E)
        lines.append(f"| {c} | {E} | {s['correct1']} | {s['hits1']} ({s['p1']:.3f}) [{lo:.3f}, {hi:.3f}] | "
                     f"{s['successes']} ({s['successes'] / E:.3f}) [{slo:.3f}, {shi:.3f}] | {s['B'][T]:.3f} | "
                     f"{s['p_repair']:.3g} | {'yes' if s['p_repair'] < ALPHA else 'no'}"
                     f"{' (degenerate: B(T) = 0, any success gives p = 0)' if s['B'][T] == 0 else ''} | {s['gens']} | "
                     f"{s['tokens']} | {1e6 * s['successes'] / max(1, s['tokens']):.2f} | {s['length']} | "
                     f"{s['errors']} |")
    lines += ["", "S(k) / B(k) by turn:", "", "| config | " + " | ".join(f"k={k}" for k in range(1, max(
        s["turns"] for s in sm.values()) + 1)) + " |", "|---|" + "---|" * max(s["turns"] for s in sm.values())]
    for c, s in sm.items():
        lines.append(f"| {c} | " + " | ".join(f"{s['S'][k]} / {s['B'][k] * s['episodes']:.1f}" for k in s["S"])
                     + " |")
    lines += by_turn_table(cfgs)
    if BASE in sm:
        b = sm[BASE]
        lines += ["", f"Against `{BASE}` (one-sided Fisher exact, p < {ALPHA}):", "",
                  "| config | p1 config / base | p | beats base on p1 | S(T) config / base | p | beats base on S(T) |",
                  "|---|---|---|---|---|---|---|"]
        for c, s in sm.items():
            if c == BASE:
                continue
            p1 = fisher_greater(s["hits1"], s["episodes"], b["hits1"], b["episodes"])
            pS = fisher_greater(s["successes"], s["episodes"], b["successes"], b["episodes"])
            lines.append(f"| {c} | {s['hits1']}/{s['episodes']} / {b['hits1']}/{b['episodes']} | {p1:.3g} | "
                         f"{'yes' if p1 < ALPHA else 'no'} | {s['successes']}/{s['episodes']} / "
                         f"{b['successes']}/{b['episodes']} | {pS:.3g} | {'yes' if pS < ALPHA else 'no'} |")
    lines += ["", "Per task (episodes, one-shot hits, episodes with a success by the last turn):", "",
              "| task | " + " | ".join(sm) + " |", "|---|" + "---|" * len(sm)]
    tasks = sorted({t for s in sm.values() for t in s["by_task"]})
    for t in tasks:
        cells = []
        for s in sm.values():
            d = s["by_task"].get(t)
            cells.append(f"{d['episodes']}, {d['hits1']}, {d['S']}" if d else "-")
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--md")
    a = ap.parse_args()
    text = report(load(a.logs))
    if a.md:
        Path(a.md).write_text(text, newline="\n")
    print(text)


if __name__ == "__main__":
    main()
