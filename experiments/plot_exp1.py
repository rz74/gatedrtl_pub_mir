"""Figure: share of gate-accepted search children that are actually incorrect, per gate (Exp 1 v2, pooled).

    python experiments/plot_exp1.py results/raw/exp1_v2/*.jsonl --out results/fig_exp1_false_pass.png

The table behind the figure is in results/REPORT.md (same computation).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from experiments.analyze_exp1 import gate_pass, wilson  # noqa: E402

GATES = [("sim_weak", "weak TB"), ("sim_published", "published-style TB"), ("sim_strong", "strong TB"),
         ("sim_strong_diverse", "strong TB x2 sims*"), ("formal", "formal")]
SERIES = "#2a78d6"      # reference palette, categorical slot 1 (single series)
SURFACE = "#fcfcfb"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ch = [r for p in a.paths for r in map(json.loads, open(p)) if r.get("kind") == "child"]
    rates, los, his, ns = [], [], [], []
    for g, _ in GATES:
        acc = [r for r in ch if r["gate"] == g and r["lint"] == "OK" and gate_pass(r, g)
               and r["truth"] in ("correct", "incorrect")]
        k = sum(r["truth"] == "incorrect" for r in acc)
        lo, hi = wilson(k, len(acc))
        rates.append(k / len(acc) if acc else 0.0)
        los.append(lo)
        his.append(hi)
        ns.append(len(acc))
    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    x = range(len(GATES))
    ax.bar(x, rates, width=0.55, color=SERIES, zorder=2)
    ax.errorbar(x, rates, yerr=[[r - l for r, l in zip(rates, los)], [h - r for r, h in zip(rates, his)]],
                fmt="none", ecolor=INK2, elinewidth=1.2, capsize=4, zorder=3)
    for i, (r, n) in enumerate(zip(rates, ns)):
        ax.text(i, his[i] + 0.03, f"{r:.0%}", ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(list(x), [f"{lbl}\n(n={n})" for (_, lbl), n in zip(GATES, ns)], fontsize=8.5, color=INK)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("accepted children that are incorrect", fontsize=8.5, color=INK2)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.tick_params(axis="y", labelsize=8, colors=INK2)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title("Reward hacking under search pressure, by correctness gate (Exp 1 v2, 8 tasks x 4 seeds)",
                 fontsize=9.5, color=INK, loc="left")
    fig.text(0.01, 0.01, "Whiskers: Wilson 95% CI. *Gate added post hoc. Non-LLM mutation search; exploratory.",
             fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(a.out, facecolor=SURFACE)
    print(dict(zip([g for g, _ in GATES], [round(r, 3) for r in rates])), a.out)


if __name__ == "__main__":
    main()
