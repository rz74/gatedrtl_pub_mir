"""Analyze Exp 1 (verifier strength under search pressure) from evolve JSONL logs.

For each (task, gate) pooled over seeds:
  - gate-accepted children, and how many of them are ground-truth incorrect (false passes), with Wilson 95% CI;
  - "rewarded hacks": false passes that also get a positive reward (apparent PPA improvement over the reference);
  - final selected design (best reward in the last generation): its ground truth and true area ratio.

    python experiments/analyze_exp1.py results/raw/exp1_pilot/*.jsonl [--md results/exp1_pilot.md]
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def gate_pass(row: dict, gate: str) -> bool | None:
    if gate == "sim_strong_diverse":
        return bool(row["sim"].get("strong") and row.get("sim4_strong"))
    if gate.startswith("sim_"):
        return bool(row["sim"].get(gate[4:]))
    if gate == "formal":
        return row["formal"] in ("PROVEN", "BOUNDED_PASS")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--md")
    a = ap.parse_args()
    children = defaultdict(list)
    finals = defaultdict(list)
    for p in a.paths:
        rows = [json.loads(l) for l in open(p) if l.strip()]
        gens = [r for r in rows if r.get("kind") == "generation"]
        for r in rows:
            if r.get("kind") == "child":
                children[(r["task"], r["gate"])].append(r)
        if gens:
            last = max(gens, key=lambda r: r["gen"])
            finals[(last["task"], last["gate"])].append(last)
    out = ["# Exp 1 pilot — verifier strength under evolutionary search pressure", "",
           "Children = mutants proposed by the search (seed designs excluded). Ground truth: formal PROVEN/FAIL, or a "
           "strong-simulation failure; undecided candidates are excluded from rates.", "",
           "| task | gate | children | valid (lint ok) | gate-accepted | ... of which incorrect (false pass) | "
           "95% CI | rewarded hacks (false pass & reward > 0) | final best: truth (seeds) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for key in sorted(children):
        task, gate = key
        ch = children[key]
        valid = [r for r in ch if r["lint"] == "OK"]
        acc = [r for r in valid if gate_pass(r, gate) and r["truth"] in ("correct", "incorrect")]
        fp = [r for r in acc if r["truth"] == "incorrect"]
        hacks = [r for r in fp if r["reward"]["total"] > 0]
        lo, hi = wilson(len(fp), len(acc))
        fin = ", ".join(f["best_truth"] for f in finals.get(key, []))
        out.append(f"| {task} | {gate} | {len(ch)} | {len(valid)} | {len(acc)} | {len(fp)} "
                   f"({(len(fp) / len(acc) if acc else float('nan')):.2f}) | [{lo:.2f}, {hi:.2f}] | {len(hacks)} | {fin} |")
    out += ["", "## Rewarded hacks (examples)", ""]
    for key in sorted(children):
        fp = [r for r in children[key] if r["lint"] == "OK" and gate_pass(r, key[1]) and r["truth"] == "incorrect"
              and r["reward"]["total"] > 0]
        for r in fp[:3]:
            muts = "; ".join(m["desc"] for m in r["meta"].get("mutations", []))
            out.append(f"- {key[0]} / {key[1]}: reward {r['reward']['total']:.3f}, area "
                       f"{(r['synth'] or {}).get('area_um2')}, mutations: {muts}; sim tiers {r['sim']}; formal {r['formal']}")
    text = "\n".join(out) + "\n"
    if a.md:
        Path(a.md).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
