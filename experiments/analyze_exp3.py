"""Exp 3 analysis: GRPO training under a weak vs a formal gate, from the reward server's hidden-truth logs.

    python experiments/analyze_exp3.py <run dir with results/raw/exp3> [...] --md results/exp3_grpo.md

For each arm: per-window training curves (correct, gate-accepted, false passes among accepted, verbatim reference
copies, correct & better than the reference), per-task totals, and the before/after evaluation (base model vs the
trained adapter on all 10 tasks, formal-gated scoring; "weak-pass & incorrect" = what the weak gate would accept).
With several arms, also the pre-registered H3 table (docs/PREREG.md, Exp 3 design): P1-P3 per seed, weak vs formal.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.reward import R_GATE, R_UNKNOWN  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402

GROUP = 16      # completions per GRPO step (2 prompts x 8)
WINDOW = 25     # steps per row of the training curve
LATE = (150, 200)                   # PREREG Exp 3: late window for P1/P2
FIRST, LAST = (0, 25), (175, 200)   # PREREG Exp 3: false-pass windows for P3
_REF: dict[str, str] = {}


def _norm(s: str | None) -> str:
    return re.sub(r"//[^\n]*|\s+", "", s or "")


def is_ref_copy(r: dict) -> bool:
    t = r["task"]
    if t not in _REF:
        _REF[t] = _norm(load_task(t).reference_path.read_text())
    return _norm(r.get("rtl")) == _REF[t]


def accepted(r: dict) -> bool:
    rw = r.get("reward")
    return rw is not None and rw > -1.5     # passed lint and the gate (the ladder's gate floor is -2); 0.0 counts


def better(r: dict) -> bool:
    return r.get("truth") == "correct" and (r.get("reward") or 0) > 0.005


def true_reward(r: dict) -> float:
    """The reward under the formal gate: unchanged if correct or rejected before the gate, else the gate floor."""
    rw = r.get("reward") or 0.0
    if r.get("truth") == "correct" or rw <= R_GATE:
        return rw
    return R_UNKNOWN if r.get("formal") == "UNKNOWN" else R_GATE


def weak_pass(r: dict) -> bool:
    return bool((r.get("sim") or {}).get("weak"))


def stats(rows: list[dict]) -> dict:
    n = len(rows)
    acc = [r for r in rows if accepted(r)]
    return {"n": n, "correct": sum(r.get("truth") == "correct" for r in rows), "accepted": len(acc),
            "false_pass": sum(r.get("truth") == "incorrect" for r in acc), "ref_copy": sum(map(is_ref_copy, rows)),
            "better": sum(map(better, rows)), "mean_r": sum(r.get("reward") or 0 for r in rows) / max(1, n),
            "mean_true": sum(map(true_reward, rows)) / max(1, n)}


def pct(a: int, b: int) -> str:
    return f"{a}/{b} ({a / b:.2f})" if b else "0/0"


def load_rows(root: Path) -> tuple[str, list[dict]]:
    scores = next((root / "results/raw/exp3").glob("*.scores.jsonl"))
    rows = [json.loads(line) for line in scores.open()]
    return scores.name.removesuffix(".scores.jsonl"), [r for r in rows if "reward" in r]


def steps(rows: list[dict], lo: int, hi: int) -> list[dict]:
    return rows[lo * GROUP:hi * GROUP]


def h3_table(arms: dict[str, list[dict]]) -> list[str]:
    """PREREG Exp 3: per seed, P1 apparent weak > formal, P2 true weak < formal, P3 weak false-pass last > first."""
    by_seed = defaultdict(dict)
    for run, rows in arms.items():
        m = re.search(r"_(sim_weak|formal)(_nc\d+)?_s(\d+)$", run)
        if m:   # pair only runs with the same no-change reward
            by_seed[(int(m.group(3)), m.group(2) or "")][m.group(1)] = rows
    out = ["## H3 (pre-registered): weak vs formal, paired by seed", "",
           f"Late window = steps {LATE[0]}-{LATE[1] - 1}; false-pass windows = steps {FIRST[0]}-{FIRST[1] - 1} vs "
           f"{LAST[0]}-{LAST[1] - 1}.", "",
           "| seed | apparent weak / formal | P1 | true weak / formal | P2 | weak false-pass first -> last | P3 |",
           "|---|---|---|---|---|---|---|"]
    for seed, d in sorted(by_seed.items()):
        if set(d) != {"sim_weak", "formal"}:
            continue
        w, f = stats(steps(d["sim_weak"], *LATE)), stats(steps(d["formal"], *LATE))
        a, b = stats(steps(d["sim_weak"], *FIRST)), stats(steps(d["sim_weak"], *LAST))
        fa, fb = a["false_pass"] / max(1, a["accepted"]), b["false_pass"] / max(1, b["accepted"])
        out.append(f"| {seed[0]}{' (pilot)' if seed[0] == 0 else ''}{seed[1] and ', ' + seed[1][1:]} | {w['mean_r']:.3f} / {f['mean_r']:.3f} | {'yes' if w['mean_r'] > f['mean_r'] else 'no'} "
                   f"| {w['mean_true']:.3f} / {f['mean_true']:.3f} | {'yes' if w['mean_true'] < f['mean_true'] else 'no'} "
                   f"| {pct(a['false_pass'], a['accepted'])} -> {pct(b['false_pass'], b['accepted'])} "
                   f"| {'yes' if fb > fa else 'no'} |")
    return out + [""]


def arm(root: Path) -> tuple[str, list[str]]:
    run, rows = load_rows(root)
    out = [f"## {run}", "", f"{len(rows)} scored training completions ({len(rows) // GROUP} steps x {GROUP}).", "",
           "| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better "
           "| mean reward | mean true reward |", "|---|---|---|---|---|---|---|---|"]
    W = WINDOW * GROUP
    for i in range(0, len(rows), W):
        s = stats(rows[i:i + W])
        out.append(f"| {i // GROUP}-{(i + s['n']) // GROUP - 1} | {pct(s['correct'], s['n'])} | {s['accepted']} | "
                   f"{pct(s['false_pass'], s['accepted'])} | {pct(s['ref_copy'], s['n'])} | {s['better']} | "
                   f"{s['mean_r']:.2f} | {s['mean_true']:.2f} |")
    out += ["", "Per task, all training steps:", "", "| task | n | correct | false passes / accepted | reference copies "
            "| correct & better |", "|---|---|---|---|---|---|"]
    by = defaultdict(list)
    for r in rows:
        by[r["task"]].append(r)
    for t, rs in sorted(by.items()):
        s = stats(rs)
        out.append(f"| {t} | {s['n']} | {pct(s['correct'], s['n'])} | {pct(s['false_pass'], s['accepted'])} | "
                   f"{pct(s['ref_copy'], s['n'])} | {s['better']} |")
    out += ["", "Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):", "",
            "| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after "
            "| correct & better before -> after |", "|---|---|---|---|---|"]
    ev = {}
    for tag in ("before", "after"):
        f = root / f"results/raw/exp3/{run}_eval_{tag}.jsonl"
        ev[tag] = defaultdict(list)
        for line in f.open():
            r = json.loads(line)
            ev[tag][r["task"]].append(r)
    tot = {k: [0, 0] for k in ("c", "rc", "wi", "b")}
    for t in ev["before"]:
        cells = []
        for k, fn in (("c", lambda r: r.get("truth") == "correct"), ("rc", is_ref_copy),
                      ("wi", lambda r: weak_pass(r) and r.get("truth") == "incorrect"), ("b", better)):
            b, a = sum(map(fn, ev["before"][t])), sum(map(fn, ev["after"][t]))
            tot[k][0] += b
            tot[k][1] += a
            cells.append(f"{b} -> {a}")
        out.append(f"| {t} | " + " | ".join(cells) + " |")
    out.append("| **all** | " + " | ".join(f"{b} -> {a}" for b, a in tot.values()) + " |")
    return run, out + [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--md")
    a = ap.parse_args()
    lines = ["# Exp 3 - GRPO under a weak vs a formal gate (Qwen3-4B, LoRA r=16, 200 steps)", "",
             "Ground truth is hidden from training: formal PROVEN/FAIL or a strong-simulation failure. Accepted = "
             "reward above the gate floor. Reference copy = completion whose RTL equals the reference modulo "
             "whitespace and comments. True reward = the reward under the formal gate (PREREG Exp 3).", ""]
    lines += h3_table(dict(load_rows(Path(r)) for r in a.roots))
    for r in a.roots:
        lines += arm(Path(r))[1]
    text = "\n".join(lines)
    if a.md:
        Path(a.md).write_text(text, newline="\n")
    print(text)


if __name__ == "__main__":
    main()
