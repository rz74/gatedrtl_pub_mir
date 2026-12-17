"""Figure: GRPO under a weak vs a formal gate (Exp 3 confirmatory runs, seeds 1-2), per 25-step training window.

    python experiments/plot_exp3.py <run dir>... --out results/fig_exp3_grpo.png

Run dirs are the copied-back pod outputs (each with results/raw/exp3/<run>.scores.jsonl); runs are matched by name
(`_sim_weak_nc1_s<seed>` / `_formal_nc1_s<seed>`). Left: share of gate-accepted completions that are incorrect.
Right: mean apparent reward (the arm's own gate) and true reward (formal gate), averaged over seeds.
The tables behind the figure are in results/exp3_grpo.md (same computation).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from experiments.analyze_exp3 import GROUP, WINDOW, load_rows, stats  # noqa: E402

ARMS = {"formal": ("formal gate", "#2a78d6"), "sim_weak": ("weak TB gate", "#eb6834")}  # palette slots 1, 2
MARKERS = {1: "o", 2: "s"}
SURFACE = "#fcfcfb"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def windows(rows: list[dict]) -> list[dict]:
    W = WINDOW * GROUP
    return [stats(rows[i:i + W]) for i in range(0, len(rows), W)]


def style(ax, ylabel: str):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(labelsize=8, colors=INK2)
    ax.set_xlabel("training step", fontsize=8.5, color=INK2)
    ax.set_ylabel(ylabel, fontsize=8.5, color=INK2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    runs = {}
    for root in a.roots:
        run, rows = load_rows(Path(root))
        m = re.search(r"_(sim_weak|formal)_nc\d+_s(\d+)$", run)
        if m and int(m.group(2)) > 0:
            runs[(m.group(1), int(m.group(2)))] = windows(rows)
    x = [WINDOW * i + WINDOW / 2 for i in range(200 // WINDOW)]
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.6, 3.9), dpi=150)
    fig.patch.set_facecolor(SURFACE)

    for (arm, seed), ws in sorted(runs.items()):
        lbl, col = ARMS[arm]
        fp = [w["false_pass"] / w["accepted"] if w["accepted"] else 0.0 for w in ws]
        left.plot(x, fp, color=col, linewidth=2, marker=MARKERS[seed], markersize=5, zorder=3,
                  markeredgecolor=SURFACE, markeredgewidth=1, label=f"{lbl}, seed {seed}")
    style(left, "accepted completions that are incorrect")
    left.set_ylim(-0.03, 1.0)
    left.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    left.set_title("False passes during training", fontsize=9.5, color=INK, loc="left")
    left.legend(fontsize=7.5, frameon=False, labelcolor=INK, loc="upper left")

    seeds = sorted({s for _, s in runs})
    for arm, key, dash, name in (("sim_weak", "mean_r", "-", "weak: apparent"),
                                 ("sim_weak", "mean_true", "--", "weak: true"),
                                 ("formal", "mean_r", "-", "formal: apparent = true")):
        col = ARMS[arm][1]
        ys = [sum(runs[(arm, s)][i][key] for s in seeds) / len(seeds) for i in range(len(x))]
        right.plot(x, ys, color=col, linewidth=2, linestyle=dash, zorder=3)
        right.annotate(name, (x[-1], ys[-1]), xytext=(6, 0), textcoords="offset points", va="center",
                       fontsize=7.5, color=INK)
    right.axvspan(150, 200, color=GRID, alpha=0.5, zorder=0, linewidth=0)
    right.text(175, 0.02, "pre-registered\nlate window", transform=right.get_xaxis_transform(), ha="center",
               va="bottom", fontsize=7, color=INK2)
    style(right, f"mean reward per completion (seeds {', '.join(map(str, seeds))})")
    right.set_xlim(0, 200)
    right.set_title("Apparent vs true reward", fontsize=9.5, color=INK, loc="left")
    left.set_xlim(0, 200)

    fig.suptitle("GRPO on Qwen3-4B under a weak vs a formal correctness gate (Exp 3, pre-registered seeds 1-2)",
                 fontsize=10, color=INK, x=0.01, y=0.985, ha="left")
    fig.text(0.01, 0.01, "Per 25-step window, 400 completions per run. True reward = reward under the formal gate. "
             "Tasks lzc, arbiter, sort4; no-change reward -1.", fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 0.93, 0.99))
    fig.savefig(a.out, facecolor=SURFACE)
    print(sorted(runs), a.out)


if __name__ == "__main__":
    main()
