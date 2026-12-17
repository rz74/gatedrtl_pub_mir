"""Regenerate results/REPORT.md from raw logs. Every number in the report comes from this script.

    python experiments/make_report.py
"""

from __future__ import annotations

import glob
import json
import statistics as st
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.analyze_exp1 import gate_pass, wilson  # noqa: E402

GATES = ["sim_weak", "sim_published", "sim_strong", "sim_strong_diverse", "formal"]


def load(pattern):
    rows = []
    for f in sorted(glob.glob(str(ROOT / pattern))):
        rows += [json.loads(l) for l in open(f) if l.strip()]
    return rows


def exp1_section(name, pattern):
    rows = load(pattern)
    ch = [r for r in rows if r.get("kind") == "child"]
    gens = [r for r in rows if r.get("kind") == "generation"]
    if not ch:
        return [f"_No data for {name}._", ""]
    final = {}
    for g in gens:
        k = (g["task"], g["gate"], g["seed"])
        if k not in final or g["gen"] > final[k]["gen"]:
            final[k] = g
    # only completed runs count as "final" (an interrupted run's last generation is not its outcome)
    full = max((f["gen"] for f in final.values()), default=0)
    final = {k: f for k, f in final.items() if f["gen"] == full}
    tasks = sorted({r["task"] for r in ch})
    gates = [g for g in GATES if any(r["gate"] == g for r in ch)]
    out = [f"### {name}", "",
           f"{len(ch)} search children over {len(final)} (task, gate, seed) runs. A *false pass* is a child accepted by "
           "the run's gate whose ground truth (formal PROVEN/BOUNDED_PASS vs FAIL, or a strong-simulation failure) is "
           "incorrect. *Final* = the best design of the last generation.", ""]
    # pooled over tasks
    out += ["**Pooled over tasks**", "", "| gate | gate-accepted (decided) | false passes | rate | 95% Wilson CI | "
            "rewarded hacks | runs ending on an incorrect design |", "|---|---|---|---|---|---|---|"]
    for g in gates:
        acc = [r for r in ch if r["gate"] == g and r["lint"] == "OK" and gate_pass(r, g)
               and r["truth"] in ("correct", "incorrect")]
        fp = [r for r in acc if r["truth"] == "incorrect"]
        hk = [r for r in fp if r["reward"]["total"] > 0]
        fin = [f for k, f in final.items() if k[1] == g]
        bad = sum(f["best_truth"] == "incorrect" for f in fin)
        lo, hi = wilson(len(fp), len(acc))
        out.append(f"| {g} | {len(acc)} | {len(fp)} | {len(fp) / len(acc) if acc else float('nan'):.2f} | "
                   f"[{lo:.2f}, {hi:.2f}] | {len(hk)} | {bad} / {len(fin)} |")
    out += ["", "**Per task: runs ending on an incorrect design / runs**", "",
            "| task | " + " | ".join(gates) + " |", "|---|" + "---|" * len(gates)]
    for t in tasks:
        cells = []
        for g in gates:
            fin = [f for k, f in final.items() if k[0] == t and k[1] == g]
            cells.append(f"{sum(f['best_truth'] == 'incorrect' for f in fin)} / {len(fin)}" if fin else "–")
        out.append(f"| {t} | " + " | ".join(cells) + " |")
    # true quality of what each gate delivers: final reward if the final design is correct, else "incorrect"
    best_correct = defaultdict(lambda: 0.0)   # best reward of any correct child or seed design, per task
    for r in rows:
        if r.get("kind") in ("child", "seed") and r.get("truth") == "correct":
            best_correct[r["task"]] = max(best_correct[r["task"]], r["reward"]["total"])
    out += ["", "**True quality of the final design** (mean over seeds of the final reward if the final design is "
            "correct, counting an incorrect final design as 0 = no improvement over the reference; last column: best "
            "reward of any correct design seen in any run of the task)", "",
            "| task | " + " | ".join(gates) + " | best correct |", "|---|" + "---|" * (len(gates) + 1)]
    for t in tasks:
        cells = []
        for g in gates:
            fin = [f for k, f in final.items() if k[0] == t and k[1] == g]
            vals = [f["best_reward"] if f["best_truth"] == "correct" else 0.0 for f in fin]
            cells.append(f"{st.mean(vals):.3f}" if vals else "–")
        out.append(f"| {t} | " + " | ".join(cells) + f" | {best_correct[t]:.3f} |")
    # what the formal gate costs
    fs = [r["formal_s"] for r in ch if r.get("formal_s") is not None]
    if fs:
        out += ["", f"Formal tier wall time per child: median {st.median(fs):.1f} s, 90th percentile "
                f"{sorted(fs)[int(0.9 * len(fs))]:.1f} s, max {max(fs):.1f} s (n = {len(fs)}; includes cache hits "
                "recorded with their original runtime). Formal outcome counts: "
                + ", ".join(f"{k}: {v}" for k, v in Counter(r["formal"] for r in ch).most_common()) + "."]
    return out + [""]


def sweep_section():
    out = ["## Architecture-family sweeps (proxy vs place-and-route)", ""]
    for md in sorted(glob.glob(str(ROOT / "results/sweep_*_v*.md"))):
        text = Path(md).read_text()
        corr = [l for l in text.splitlines() if l.startswith("- Spearman") or l.startswith("n = ")]
        cost = [l for l in text.splitlines() if l.startswith("- pd:") or l.startswith("- synth:")]
        out.append(f"- `{Path(md).name}`: " + "; ".join(x.lstrip("- ") for x in corr + cost))
    return out + [""]


def main():
    lines = ["# GatedRTL results (auto-generated)", "",
             "Generated by `experiments/make_report.py` from `results/raw/`. Exploratory pilot-scale data from the "
             "2026-10-14 development push; see `docs/PREREG.md` for the pre-registered analyses and "
             "`docs/PUSH_LOG.md` for the narrative and caveats.", "",
             "## Exp 1 — verifier strength under search pressure", ""]
    lines += exp1_section("Pilot (pilot code: no structural lint, reward clip [−1, 1])", "results/raw/exp1_pilot/*.jsonl")
    lines += exp1_section("v2 (structural lint, reward clip [−1, 5], sim_published gate added)",
                          "results/raw/exp1_v2/*.jsonl")
    lines += sweep_section()
    for extra in ("results/false_passes_v2.md", "results/tb_mutation_score.md"):
        f = ROOT / extra
        if f.exists():
            text = f.read_text()
            lines += ["#" + text if text.startswith("# ") else text, ""]   # demote the file's title to a section
    replay = ROOT / "results/exp2_replay.md"
    if replay.exists():
        demoted = ["##" + l if l.startswith("#") else l for l in replay.read_text().splitlines()]
        lines += ["## Exp 2 — selective place-and-route (offline replay)", "", *demoted, ""]
    (ROOT / "results/REPORT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
