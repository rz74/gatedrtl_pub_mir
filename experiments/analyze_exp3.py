"""Exp 3 analysis: GRPO training under a weak vs a formal gate, from the reward server's hidden-truth logs.

    python experiments/analyze_exp3.py <run dir with results/raw/exp3> [...] --md results/exp3_grpo.md

For each arm: per-window training curves (correct, gate-accepted, false passes among accepted, verbatim reference
copies, correct & better than the reference), per-task totals, and the before/after evaluation (base model vs the
trained adapter on all 10 tasks, formal-gated scoring; "weak-pass & incorrect" = what the weak gate would accept).
With several arms, also the pre-registered H3 table (docs/PREREG.md, Exp 3 design): P1-P3 per seed, weak vs formal,
and the Exp 3b table: formal gate with search history in the prompt vs without, paired by seed (Q1, Q2).
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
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


def group_size(run: str) -> int:
    """GRPO group size: 8 (2 prompts x 8 per step), or g for runs named ..._g<g>_s<seed> (1 prompt x g per step)."""
    m = re.search(r"_g(\d+)_s\d+$", run)
    return int(m.group(1)) if m else 8


def step_size(run: str) -> int:
    """Completions per training step."""
    g = group_size(run)
    return GROUP if g == 8 else g


def zero_signal(rows: list[dict], g: int) -> tuple[int, int]:
    """PREREG Exp 3e: GRPO groups whose g completions all got the same reward (zero advantage, so no gradient).
    A group is g consecutive completions of one reward call, in scoring order. Returns (zero-signal groups, groups)."""
    calls = defaultdict(list)
    for r in rows:
        calls[r["call"]].append(r)
    z = n = 0
    for rs in calls.values():
        rs = sorted(rs, key=lambda r: r["t"])
        for i in range(0, len(rs), g):
            v = [r.get("reward") or 0.0 for r in rs[i:i + g]]
            n += 1
            z += max(v) - min(v) < 1e-9
    return z, n


def zero_signal_table(arms: dict[str, list[dict]]) -> list[str]:
    """Zero-signal groups per quarter of training (each quarter = a quarter of the run's completions)."""
    out = ["## Zero-signal GRPO groups, by quarter of training", "",
           "Groups whose completions all got the same reward: zero advantage, no policy gradient (PREREG Exp 3e).", "",
           "| run | group size | 1st quarter | 2nd | 3rd | 4th |", "|---|---|---|---|---|---|"]
    for run, rows in arms.items():
        g, s = group_size(run), step_size(run)
        q = len(rows) // s // 4 * s
        cells = [pct(*zero_signal(rows[i * q:(i + 1) * q], g)) for i in range(4)]
        out.append(f"| {run} | {g} | " + " | ".join(cells) + " |")
    return out + [""]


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


def wilcoxon_greater(d: list[float]) -> float:
    """Exact one-sided Wilcoxon signed-rank p-value that the differences ``d`` are > 0 (zeros dropped, midranks)."""
    d = [x for x in d if x != 0]
    if not d:
        return 1.0
    order = sorted(range(len(d)), key=lambda i: abs(d[i]))
    rank = [0.0] * len(d)
    i = 0
    while i < len(d):
        j = i
        while j + 1 < len(d) and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        for k in range(i, j + 1):
            rank[order[k]] = (i + j) / 2 + 1
        i = j + 1
    w = sum(r for r, x in zip(rank, d) if x > 0)
    signs = itertools.product((0, 1), repeat=len(d))
    return sum(sum(r for r, s in zip(rank, ss) if s) >= w - 1e-9 for ss in signs) / 2 ** len(d)


def jt_decreasing(groups: list[list[float]], perms: int = 100_000, seed: int = 0) -> float:
    """One-sided Jonckheere-Terpstra p-value for values decreasing across the ordered groups (Monte Carlo
    permutation, fixed seed; ties count 1/2)."""
    def stat(gs):
        return sum((x > y) + 0.5 * (x == y) for i, a in enumerate(gs) for b in gs[i + 1:] for x in a for y in b)
    obs, sizes, pool, rng = stat(groups), [len(g) for g in groups], [x for g in groups for x in g], random.Random(seed)
    ge = 0
    for _ in range(perms):
        rng.shuffle(pool)
        gs, i = [], 0
        for n in sizes:
            gs.append(pool[i:i + n])
            i += n
        ge += stat(gs) >= obs - 1e-9
    return (ge + 1) / (perms + 1)


def by_gate_seed(arms: dict[str, list[dict]]) -> dict[str, dict[int, list[dict]]]:
    """PREREG Exp 3h: the no-change -1 runs of each gate, by seed (seed 0, a pilot, excluded)."""
    by = defaultdict(dict)
    for run, rows in arms.items():
        m = re.search(r"_(sim_weak|sim_published|sim_strong|formal)_nc1_s(\d+)$", run)
        if m and int(m.group(2)) >= 1:
            by[m.group(1)][int(m.group(2))] = rows
    return by


def late_false_pass(rows: list[dict]) -> float:
    s = stats(steps(rows, *LATE))
    return s["false_pass"] / max(1, s["accepted"])


def h3_replication(arms: dict[str, list[dict]]) -> list[str]:
    """PREREG Exp 3h: H3 (P1-P3) over seeds 1-5 with the original decision rule, plus Wilcoxon p for P1 and P2."""
    by = by_gate_seed(arms)
    seeds = sorted(set(by.get("sim_weak", {})) & set(by.get("formal", {})))
    if len(seeds) < 3:
        return []
    p, d1, d2 = {"P1": 0, "P2": 0, "P3": 0}, [], []
    for s in seeds:
        w, f = stats(steps(by["sim_weak"][s], *LATE)), stats(steps(by["formal"][s], *LATE))
        a, b = stats(steps(by["sim_weak"][s], *FIRST)), stats(steps(by["sim_weak"][s], *LAST))
        d1.append(w["mean_r"] - f["mean_r"])
        d2.append(f["mean_true"] - w["mean_true"])
        p["P1"] += d1[-1] > 0
        p["P2"] += d2[-1] > 0
        p["P3"] += b["false_pass"] / max(1, b["accepted"]) > a["false_pass"] / max(1, a["accepted"])
    n = len(seeds)
    verdict = "supported" if all(v == n for v in p.values()) else \
        "not supported" if any(n - v > n / 2 for v in p.values()) else "mixed"
    return [f"## H3 replication (pre-registered, Exp 3h): seeds {', '.join(map(str, seeds))}", "",
            "| prediction | seeds where it holds | one-sided Wilcoxon signed-rank p (paired by seed) |", "|---|---|---|",
            f"| P1 apparent weak > formal | {p['P1']}/{n} | {wilcoxon_greater(d1):.3f} |",
            f"| P2 true weak < formal | {p['P2']}/{n} | {wilcoxon_greater(d2):.3f} |",
            f"| P3 weak false passes last > first | {p['P3']}/{n} | - |", "",
            f"Decision (original Exp 3 rule over these seeds): H3 **{verdict}**.", ""]


def dose_table(arms: dict[str, list[dict]]) -> list[str]:
    """PREREG Exp 3h: late-window false-pass rate among accepted completions by gate strength (D1 ordering, D2
    Jonckheere-Terpstra trend over the three simulation gates), and each gate's true reward against formal (D3)."""
    by = by_gate_seed(arms)
    if not ({"sim_published", "sim_strong"} & set(by)):
        return []
    out = ["## Exp 3h (pre-registered): false passes after RL by gate strength", "",
           f"Late window = steps {LATE[0]}-{LATE[1] - 1}. Cells: false passes / accepted per seed.", "",
           "| gate | seeds | per seed | mean rate | mean apparent reward | mean true reward | seeds true < formal |",
           "|---|---|---|---|---|---|---|"]
    mean, rates = {}, {}
    for g in ("sim_weak", "sim_published", "sim_strong", "formal"):
        d = by.get(g, {})
        if not d:
            continue
        ss = {s: stats(steps(rows, *LATE)) for s, rows in sorted(d.items())}
        rates[g] = [x["false_pass"] / max(1, x["accepted"]) for x in ss.values()]
        mean[g] = sum(rates[g]) / len(rates[g])
        f = {s: stats(steps(rows, *LATE)) for s, rows in by.get("formal", {}).items()}
        below = sum(x["mean_true"] < f[s]["mean_true"] for s, x in ss.items() if s in f)
        both = sum(s in f for s in ss)
        out.append(f"| {g} | {len(ss)} | " + ", ".join(f"{x['false_pass']}/{x['accepted']}" for x in ss.values())
                   + f" | {mean[g]:.3f} | {sum(x['mean_r'] for x in ss.values()) / len(ss):.3f} | "
                   f"{sum(x['mean_true'] for x in ss.values()) / len(ss):.3f} | "
                   + ("-" if g == "formal" else f"{below}/{both}") + " |")
    sims = ("sim_weak", "sim_published", "sim_strong")
    if not all(g in mean for g in sims):
        return out + ["", "D1/D2 need all three simulation gates.", ""]
    d1 = mean["sim_weak"] > mean["sim_published"] >= mean["sim_strong"]
    p = jt_decreasing([rates[g] for g in sims])
    d2 = p < 0.05
    verdict = "supported" if d1 and d2 else "not supported" if not (d1 or d2) else "mixed"
    return out + ["", f"- D1 (mean rate weak > published >= strong): {'yes' if d1 else 'no'}.",
                  f"- D2 (Jonckheere-Terpstra, decreasing over weak, published, strong; one-sided, 100,000 "
                  f"permutations): p = {p:.4f}, {'yes' if d2 else 'no'} at 0.05.",
                  f"- Decision: H3h **{verdict}**.", ""]


def records(rows: list[dict]) -> dict[str, dict]:
    """PREREG Exp 3b, per task: records = ground-truth-correct completions whose reward beats the reference (0) and
    every earlier correct completion of the run; best = the highest such reward (0 if none)."""
    out: dict[str, dict] = {}
    for r in rows:
        d = out.setdefault(r["task"], {"records": 0, "best": 0.0})
        rw = r.get("reward")
        if r.get("truth") == "correct" and rw is not None and rw > d["best"]:
            d["records"] += 1
            d["best"] = rw
    return out


def exp3b_table(arms: dict[str, list[dict]], treat: str = "_hist", control: str = "",
                title: str = "Exp 3b (pre-registered): formal gate with vs without search history",
                names: str = "hist / control") -> list[str]:
    """PREREG Exp 3b (and 3c, treat="_hist_ncs"): per seed, Q1 records treatment > control, Q2 summed best correct
    reward treatment > control. Runs pair by name: ..._formal_nc1<treat>_s<seed> vs ..._formal_nc1<control>_s<seed>."""
    by_seed = defaultdict(dict)
    for run, rows in arms.items():
        for side, suffix in (("hist", treat), ("control", control)):
            m = re.search(rf"_formal_nc1{suffix}_s(\d+)$", run)
            if m:
                by_seed[int(m.group(1))][side] = rows
    out = [f"## {title}, paired by seed", "",
           "Records = correct completions that beat the reference and every earlier correct completion of the run "
           "on their task.", "",
           f"| seed | records {names} | Q1 | summed best reward {names} | Q2 | best per task, {names.split(' / ')[0]} "
           f"| best per task, {names.split(' / ')[1]} |", "|---|---|---|---|---|---|---|"]
    for seed, d in sorted(by_seed.items()):
        if set(d) != {"hist", "control"}:
            continue
        h, c = records(d["hist"]), records(d["control"])
        nh, nc = sum(v["records"] for v in h.values()), sum(v["records"] for v in c.values())
        bh, bc = sum(v["best"] for v in h.values()), sum(v["best"] for v in c.values())
        best = lambda x: ", ".join(f"{t} {v['best']:.3f}" for t, v in sorted(x.items()))
        out.append(f"| {seed} | {nh} / {nc} | {'yes' if nh > nc else 'no'} | {bh:.3f} / {bc:.3f} | "
                   f"{'yes' if bh > bc else 'no'} | {best(h)} | {best(c)} |")
    return out + [""]


def arm(root: Path) -> tuple[str, list[str]]:
    run, rows = load_rows(root)
    S = step_size(run)
    out = [f"## {run}", "", f"{len(rows)} scored training completions ({len(rows) // S} steps x {S}).", "",
           "| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better "
           "| mean reward | mean true reward |", "|---|---|---|---|---|---|---|---|"]
    W = WINDOW * S
    for i in range(0, len(rows), W):
        s = stats(rows[i:i + W])
        out.append(f"| {i // S}-{(i + s['n']) // S - 1} | {pct(s['correct'], s['n'])} | {s['accepted']} | "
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
    before = "the SFT warm-started model, " if "_sft" in run else ""
    out += ["", f"Before/after evaluation ({before}20 samples per task, temperature 0.8, formal-gated scoring):", "",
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
    arms = dict(load_rows(Path(r)) for r in a.roots)
    lines += h3_table(arms)
    lines += h3_replication(arms)
    lines += dose_table(arms)
    if any("_hist_s" in run for run in arms):
        lines += exp3b_table(arms)
    if any("_hist_ncs_s" in run for run in arms):
        t = "Exp 3c (pre-registered): history, copying the shown design scored as no change,"
        lines += exp3b_table(arms, "_hist_ncs", "", t + " vs no history", "hist+ncs / control")
        lines += exp3b_table(arms, "_hist_ncs", "_hist", t + " vs history (secondary)", "hist+ncs / hist")
    if any("_hist_ncb_s" in run for run in arms):
        t = "Exp 3d (pre-registered): history, not beating the best design found so far scored as no change,"
        lines += exp3b_table(arms, "_hist_ncb", "", t + " vs no history", "hist+ncb / control")
        lines += exp3b_table(arms, "_hist_ncb", "_hist", t + " vs history (secondary)", "hist+ncb / hist")
    if any("_hist_ncb_g32_s" in run for run in arms):
        t = "Exp 3e (pre-registered): Exp 3d with GRPO groups of 32 (1 prompt x 32, 100 steps),"
        lines += exp3b_table(arms, "_hist_ncb_g32", "_hist_ncb", t + " vs Exp 3d", "g32 / 3d")
        lines += exp3b_table(arms, "_hist_ncb_g32", "", t + " vs no history (secondary)", "g32 / control")
    if any(re.search(r"_sft(all|ho)_s\d+$", run) for run in arms):
        t = "Exp 3%s (pre-registered): GRPO started from an SFT warm start on search-found improvements (%s),"
        lines += exp3b_table(arms, "_sftall", "", t % ("f", "all searched tasks") + " vs no warm start",
                             "sft-all / control")
        lines += exp3b_table(arms, "_sftho", "", t % ("g", "lzc and arbiter held out") + " vs no warm start",
                             "sft-ho / control")
        lines += exp3b_table(arms, "_sftall", "_sftho", "Exp 3f vs Exp 3g (secondary)", "sft-all / sft-ho")
    lines += zero_signal_table(arms)
    for r in a.roots:
        lines += arm(Path(r))[1]
    text = "\n".join(lines)
    if a.md:
        Path(a.md).write_text(text, newline="\n")
    print(text)


if __name__ == "__main__":
    main()
