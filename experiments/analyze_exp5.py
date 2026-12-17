"""Exp 5 analysis (plan "Pre-registered tests (Stage D)"): does the trained model beat the base model on per-sample
success on held-out problems, under the formal gate?

    python experiments/analyze_exp5.py --arm base='runs/ei_s*/r0_eval.jsonl' --arm ei='runs/ei_s*/r3_eval.jsonl' \
        --arm sft3f='runs/sft3f_s*/eval.jsonl' --primary ei,base --secondary ei,sft3f --secondary ei,evolve \
        --md results/exp5_eval.md --json results/exp5_eval.json

Inputs are scored rows of ``experiments/problem_sampling.py`` (one per sample). The seed of a row is its ``seed``
field, else the first group of ``--seed-regex`` in the file path (default ``ei_s<seed>``), else 0.

Groups (from hidden.jsonl, analysis side only): ``train`` (train split), ``near`` (eval problems of lineages that
have a train problem; H5a), ``far`` (eval-only lineages; secondary).
- H5a: stratified permutation test of the pooled success count, arm labels shuffled within each (problem, seed)
  stratum, one-sided; the exact null (convolution of per-stratum hypergeometrics) is reported as a check. Also per
  seed, and an exact sign test on problems solved (paired over problems, ties dropped).
- Secondary (Holm-adjusted as one family): the stratified test for each ``--secondary`` pair, the paired Wilcoxon
  signed-rank test on best gain per problem for the primary pair (H5c), and the primary pair on far transfer.
- Descriptive: memorization (success PPA equals a hidden lineage node's, gain above headroom, latency of successes)
  and a token-matched view (the arm with more tokens per sample subsampled to the other's token total).
"""

from __future__ import annotations

import argparse
import bisect
import glob
import json
import random
import re
import sys
import warnings
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.reward import same_ppa  # noqa: E402

ALPHA = 0.05
N_PERM = 20000
RNG_SEED = 20261102
GROUPS = ("train", "near", "far")


# ---------- loading

def load_jsonl(path) -> list[dict]:
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def load_arms(specs: list[str], seed_regex: str) -> dict[str, list[dict]]:
    """``LABEL=glob`` -> rows tagged with ``arm`` and ``seed``; a repeated (seed, problem, sample) is an error."""
    arms, rx = {}, re.compile(seed_regex)
    for spec in specs:
        label, _, pat = spec.partition("=")
        paths = sorted(glob.glob(pat, recursive=True))
        if not label or not paths:
            raise SystemExit(f"--arm {spec!r}: need LABEL=glob matching at least one file")
        rows, seen = [], set()
        for p in paths:
            m = rx.search(Path(p).as_posix())
            for r in load_jsonl(p):
                r = {**r, "arm": label, "seed": str(r.get("seed", m.group(1) if m else 0))}
                key = (r["seed"], r["problem_id"], r.get("sample"))
                if key in seen:
                    raise SystemExit(f"arm {label}: duplicate (seed, problem, sample) {key} in {p}; check --seed-regex")
                seen.add(key)
                rows.append(r)
        arms[label] = rows
    return arms


def problem_info(visible: str, hidden: str | None) -> dict[str, dict]:
    """problem_id -> split, lineage, group (train/near/far), start latency, headroom, node metrics."""
    vis = {p["problem_id"]: p for p in load_jsonl(visible)}
    hid = {h["problem_id"]: h for h in load_jsonl(hidden)} if hidden and Path(hidden).exists() else {}
    train_lineages = {h["lineage"] for h in hid.values() if h["split"] == "train"}
    info = {}
    for pid, p in vis.items():
        h = hid.get(pid, {})
        lin = h.get("lineage", p["task"])
        start = next((n for n in h.get("nodes", []) if n["id"] == h.get("start")), {})
        grp = "train" if p["split"] == "train" else ("near" if not hid or lin in train_lineages else "far")
        info[pid] = {"split": p["split"], "lineage": lin, "group": grp, "start_latency": start.get("latency", 1),
                     "headroom": h.get("headroom"), "nodes": [n["metrics"] for n in h.get("nodes", [])
                                                              if n.get("metrics")]}
    return info


# ---------- statistics

def hypergeom_pmf(N: int, K: int, n: int) -> tuple[int, list[float]]:
    """Successes among ``n`` of ``N`` items, ``K`` of them successes: (lowest support value, pmf over the support)."""
    lo, hi = max(0, n - (N - K)), min(n, K)
    return lo, [comb(K, k) * comb(N - K, n - k) / comb(N, n) for k in range(lo, hi + 1)]


def strata_counts(a_rows: list[dict], b_rows: list[dict], key=lambda r: (r["problem_id"], r["seed"])) -> list:
    """Per stratum present in both arms: (n_a, s_a, n_b, s_b)."""
    c = defaultdict(lambda: [0, 0, 0, 0])
    for i, rows in ((0, a_rows), (2, b_rows)):
        for r in rows:
            c[key(r)][i] += 1
            c[key(r)][i + 1] += bool(r["success"])
    return [tuple(v) for v in c.values() if v[0] and v[2]]


def stratified_test(strata: list, n_perm: int = N_PERM, seed: int = RNG_SEED) -> dict:
    """One-sided: arm A's pooled success count under within-stratum label shuffles. p_perm = Monte Carlo
    (1 + #ge) / (1 + n_perm); p_exact = exact tail of the convolved per-stratum hypergeometric nulls."""
    obs = sum(s[1] for s in strata)
    off, cdfs, dist = 0, [], [1.0]           # null count = off + sum of per-stratum offsets drawn from the pmfs
    for na, sa, nb, sb in strata:
        lo, pmf = hypergeom_pmf(na + nb, sa + sb, na)
        off += lo
        if len(pmf) == 1:
            continue
        cdf, acc = [], 0.0
        for q in pmf:
            acc += q
            cdf.append(acc)
        cdfs.append(cdf)
        new = [0.0] * (len(dist) + len(pmf) - 1)
        for i, x in enumerate(dist):
            for j, q in enumerate(pmf):
                new[i + j] += x * q
        dist = new
    rng, ge = random.Random(seed), 0
    for _ in range(n_perm):
        ge += off + sum(min(bisect.bisect_left(c, rng.random()), len(c) - 1) for c in cdfs) >= obs
    k = obs - off
    p_exact = min(1.0, sum(dist[k:])) if 0 <= k < len(dist) else (1.0 if k < 0 else 0.0)
    na = sum(s[0] for s in strata)
    nb = sum(s[2] for s in strata)
    return {"strata": len(strata), "a": [obs, na], "b": [sum(s[3] for s in strata), nb],
            "expected_a": off + sum(i * q for i, q in enumerate(dist)), "p_perm": (1 + ge) / (1 + n_perm),
            "p_exact": p_exact, "n_perm": n_perm, "rng_seed": seed}


def sign_test(wins: int, losses: int) -> float:
    """One-sided exact sign test: P(X >= wins), X ~ Binomial(wins + losses, 1/2); ties already dropped."""
    n = wins + losses
    return 1.0 if n == 0 else sum(comb(n, i) for i in range(wins, n + 1)) / 2 ** n


def holm(ps: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order."""
    order, adj, run = sorted(range(len(ps)), key=lambda i: ps[i]), [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def wilcoxon_greater(x: list[float], y: list[float]) -> dict:
    """Paired signed-rank test, one-sided x > y. Zero differences dropped, tied |d| get midranks; p is exact (all
    2^n sign assignments over the observed ranks, by dynamic programming). scipy's p is added when importable."""
    d = [a - b for a, b in zip(x, y) if abs(a - b) > 1e-12]
    out = {"n": len(d), "method": "exact sign-flip over midranks (zeros dropped)"}
    if not d:
        return {**out, "w_plus": 0.0, "p": 1.0}
    srt = sorted(range(len(d)), key=lambda i: abs(d[i]))
    r2 = [0] * len(d)                       # doubled midranks, integers
    i = 0
    while i < len(srt):
        j = i
        while j + 1 < len(srt) and abs(abs(d[srt[j + 1]]) - abs(d[srt[i]])) <= 1e-12:
            j += 1
        for k in range(i, j + 1):
            r2[srt[k]] = i + j + 2
        i = j + 1
    w2 = sum(r for r, v in zip(r2, d) if v > 0)
    dist = Counter({0: 1})
    for r in r2:
        nxt = Counter(dist)
        for s, c in dist.items():
            nxt[s + r] += c
        dist = nxt
    out.update(w_plus=w2 / 2, p=sum(c for s, c in dist.items() if s >= w2) / 2 ** len(d))
    try:
        from scipy.stats import wilcoxon
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # small-n normal-approximation warning: the exact p above is reported
            out["p_scipy"] = float(wilcoxon(x, y, alternative="greater", zero_method="wilcox").pvalue)
    except Exception:  # noqa: BLE001 - scipy absent or all differences zero
        pass
    return out


# ---------- summaries

def summarize(rows: list[dict], info: dict) -> dict:
    n = len(rows)
    succ = [r for r in rows if r["success"]]
    tok = sum((r.get("tokens") or {}).get("completion") or 0 for r in rows)
    st = Counter(r.get("status") for r in rows)
    probs = {r["problem_id"] for r in rows}
    f = (lambda k: k / n) if n else (lambda k: float("nan"))
    return {"samples": n, "successes": len(succ), "success_rate": f(len(succ)),
            "same_latency_success_rate": f(sum(r.get("latency") == info[r["problem_id"]]["start_latency"]
                                               for r in succ)),
            "proven_rate": f(st["PROVEN"]), "unknown_rate": f(st["UNKNOWN"]), "bounded_pass": st["BOUNDED_PASS"],
            "cutoff_rate": f(sum(r.get("finish_reason") == "length" for r in rows)),
            "errors": sum(str(r.get("finish_reason") or "").startswith("error") for r in rows),
            "mean_completion_tokens": tok / n if n else float("nan"),
            "successes_per_1m_tokens": 1e6 * len(succ) / tok if tok else float("nan"),
            "problems": len(probs), "problems_solved": len({r["problem_id"] for r in succ})}


def unit(r: dict) -> tuple:
    """The paired unit of the problem-level tests: (problem, seed), so seeds are not pooled into one maximum."""
    return r["problem_id"], r["seed"]


def best_gain(rows: list[dict]) -> dict[tuple, float]:
    out = defaultdict(float)
    for r in rows:
        out[unit(r)] = max(out[unit(r)], r["gain"] if r["success"] else 0.0)
    return out


def same_latency(rows: list[dict], info: dict) -> list[dict]:
    """The rows with success redefined as a success at the start design's latency."""
    return [{**r, "success": bool(r["success"]) and r.get("latency") == info[r["problem_id"]]["start_latency"]}
            for r in rows]


def compare(a_rows: list[dict], b_rows: list[dict], n_perm: int) -> dict:
    """Stratified test pooled and per seed, sign test on (problem, seed) units solved, Wilcoxon on best gain per
    (problem, seed) unit."""
    res = {"pooled": stratified_test(strata_counts(a_rows, b_rows), n_perm)}
    res["per_seed"] = {s: stratified_test(strata_counts([r for r in a_rows if r["seed"] == s],
                                                        [r for r in b_rows if r["seed"] == s]), n_perm)
                       for s in sorted({r["seed"] for r in a_rows} & {r["seed"] for r in b_rows})}
    res["seeds_a_ge_b"] = [sum(q["a"][0] * q["b"][1] >= q["b"][0] * q["a"][1] for q in res["per_seed"].values()),
                           len(res["per_seed"])]
    probs = sorted({unit(r) for r in a_rows} & {unit(r) for r in b_rows})
    sa = {unit(r) for r in a_rows if r["success"]}
    sb = {unit(r) for r in b_rows if r["success"]}
    w, l_ = sum(p in sa and p not in sb for p in probs), sum(p in sb and p not in sa for p in probs)
    res["solved"] = {"problems": len(probs), "a": len(sa & set(probs)), "b": len(sb & set(probs)), "a_only": w,
                     "b_only": l_, "p_sign": sign_test(w, l_)}
    ga, gb = best_gain(a_rows), best_gain(b_rows)
    res["best_gain"] = {"mean_a": sum(ga[p] for p in probs) / max(1, len(probs)),
                        "mean_b": sum(gb[p] for p in probs) / max(1, len(probs)),
                        **wilcoxon_greater([ga[p] for p in probs], [gb[p] for p in probs])}
    return res


def memorization(rows: list[dict], info: dict) -> dict:
    """Successes whose (area, wns) equal a hidden node's for that problem, whose gain beats the headroom, latency."""
    succ = [r for r in rows if r["success"]]
    match = sum(any(same_ppa(r.get("metrics") or {}, m) for m in info[r["problem_id"]]["nodes"]) for r in succ)
    beat = sum(info[r["problem_id"]]["headroom"] is not None and r["gain"] > info[r["problem_id"]]["headroom"]
               for r in succ)
    n = len(succ)
    return {"successes": n, "match_node": match, "match_node_frac": match / n if n else float("nan"),
            "beats_best": beat, "beats_best_frac": beat / n if n else float("nan"),
            "latency": dict(sorted(Counter(str(r.get("latency")) for r in succ).items()))}


def token_matched(a_rows: list[dict], b_rows: list[dict], reps: int = 1000, seed: int = RNG_SEED) -> dict | None:
    """The arm with more tokens per sample, subsampled per (problem, seed) stratum (random order, samples added
    while the stratum's token total stays within the other arm's): mean successes and problems solved."""
    tk = lambda r: (r.get("tokens") or {}).get("completion") or 0  # noqa: E731
    ma, mb = (sum(map(tk, rs)) / max(1, len(rs)) for rs in (a_rows, b_rows))
    if ma == mb or not a_rows or not b_rows:
        return None
    big, small, big_is = (a_rows, b_rows, "a") if ma > mb else (b_rows, a_rows, "b")
    budget, by = defaultdict(int), defaultdict(list)
    for r in small:
        budget[(r["problem_id"], r["seed"])] += tk(r)
    for r in big:
        by[(r["problem_id"], r["seed"])].append(r)
    rng, tot_s, tot_n, tot_p = random.Random(seed), 0, 0, 0
    for _ in range(reps):
        solved = set()
        for k, rs in by.items():
            rs, used = rng.sample(rs, len(rs)), 0
            for r in rs:
                if used + tk(r) > budget.get(k, 0):
                    break
                used += tk(r)
                tot_n += 1
                tot_s += r["success"]
                solved |= {r["problem_id"]} if r["success"] else set()
        tot_p += len(solved)
    return {"subsampled": big_is, "tokens_per_sample": {"a": ma, "b": mb}, "mean_samples": tot_n / reps,
            "mean_successes": tot_s / reps, "mean_problems_solved": tot_p / reps,
            "other_successes": sum(r["success"] for r in small),
            "other_problems_solved": len({r["problem_id"] for r in small if r["success"]}), "reps": reps}


# ---------- report

def analyze(arms: dict[str, list[dict]], info: dict, split: str, primary: tuple[str, str],
            secondary: list[tuple[str, str]], n_perm: int = N_PERM,
            descriptive: list[tuple[str, str]] = ()) -> dict:
    arms = {k: [r for r in v if r["problem_id"] in info and split in ("all", info[r["problem_id"]]["split"])]
            for k, v in arms.items()}
    sel = lambda rows, g: [r for r in rows if g == "all" or info[r["problem_id"]]["group"] == g]  # noqa: E731
    groups = [g for g in GROUPS if any(sel(v, g) for v in arms.values())]
    pg = "train" if split == "train" else "near"
    out = {"split": split, "groups": groups, "primary_group": pg, "primary": list(primary),
           "secondary": [list(s) for s in secondary], "n_perm": n_perm, "rng_seed": RNG_SEED,
           "summary": {g: {a: summarize(sel(v, g), info) for a, v in arms.items()} for g in ["all"] + groups},
           "lineage": {}}
    for lin in sorted({info[r["problem_id"]]["lineage"] for v in arms.values() for r in v}):
        out["lineage"][lin] = {a: summarize([r for r in v if info[r["problem_id"]]["lineage"] == lin], info)
                               for a, v in arms.items()}
        out["lineage"][lin]["_group"] = sorted({info[r["problem_id"]]["group"] for v in arms.values() for r in v
                                                if info[r["problem_id"]]["lineage"] == lin})
    t, b = primary
    out["H5a"] = compare(sel(arms[t], pg), sel(arms[b], pg), n_perm)
    fam = []
    for x, y in secondary:
        out.setdefault("secondary_tests", {})[f"{x},{y}"] = c = compare(sel(arms[x], pg), sel(arms[y], pg), n_perm)
        fam.append((f"{x} > {y}: stratified success ({pg})", c["pooled"]["p_perm"]))
    out["same_latency"] = compare(same_latency(sel(arms[t], pg), info), same_latency(sel(arms[b], pg), info), n_perm)
    fam.append((f"{t} > {b}: same-latency success ({pg})", out["same_latency"]["pooled"]["p_perm"]))
    fam.append((f"{t} > {b}: best gain per (problem, seed), Wilcoxon ({pg}, H5c)", out["H5a"]["best_gain"]["p"]))
    if "far" in groups and pg != "far":
        out["far"] = compare(sel(arms[t], "far"), sel(arms[b], "far"), n_perm)
        fam.append((f"{t} > {b}: stratified success (far transfer)", out["far"]["pooled"]["p_perm"]))
    for x, y in descriptive:
        out.setdefault("descriptive_tests", {})[f"{x},{y}"] = compare(sel(arms[x], pg), sel(arms[y], pg), n_perm)
    out["holm"] = [{"test": n, "p": p, "p_holm": q} for (n, p), q in zip(fam, holm([p for _, p in fam]))]
    out["memorization"] = {g: {a: memorization(sel(v, g), info) for a, v in arms.items()} for g in groups}
    out["token_matched"] = token_matched(sel(arms[t], pg), sel(arms[b], pg))
    return out


def _pct(x):
    return "-" if x != x else f"{100 * x:.1f}%"


def _arm_table(sm: dict) -> list[str]:
    lines = ["| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion "
             "tokens | successes / 1M tokens | problems solved |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a, s in sm.items():
        lines.append(f"| {a} | {s['samples']} | {s['successes']} ({_pct(s['success_rate'])}) | "
                     f"{_pct(s['same_latency_success_rate'])} | {_pct(s['proven_rate'])} | {_pct(s['unknown_rate'])} | "
                     f"{_pct(s['cutoff_rate'])} | {s['mean_completion_tokens']:.0f} | "
                     f"{s['successes_per_1m_tokens']:.1f} | {s['problems_solved']}/{s['problems']} |")
    extra = [f"{a}: {s['bounded_pass']} BOUNDED_PASS" for a, s in sm.items() if s["bounded_pass"]] + \
            [f"{a}: {s['errors']} generation errors" for a, s in sm.items() if s["errors"]]
    return lines + (["", "Note: " + "; ".join(extra) + "."] if extra else [])


def _compare_lines(c: dict, x: str, y: str) -> list[str]:
    p = c["pooled"]
    lines = [f"- Pooled stratified test ({p['strata']} (problem, seed) strata): {x} {p['a'][0]}/{p['a'][1]} vs {y} "
             f"{p['b'][0]}/{p['b'][1]} (null expectation for {x}: {p['expected_a']:.1f}); one-sided permutation "
             f"p = {p['p_perm']:.4g} ({p['n_perm']} permutations, RNG seed {p['rng_seed']}); exact p = "
             f"{p['p_exact']:.4g}."]
    for s, q in c["per_seed"].items():
        lines.append(f"  - seed {s}: {q['a'][0]}/{q['a'][1]} vs {q['b'][0]}/{q['b'][1]}, p = {q['p_perm']:.4g} "
                     f"(exact {q['p_exact']:.4g})")
    k, n = c["seeds_a_ge_b"]
    lines.append(f"- Seeds where {x} >= {y} in success rate: {k}/{n}.")
    s = c["solved"]
    lines.append(f"- (problem, seed) units solved: {x} {s['a']}/{s['problems']}, {y} {s['b']}/{s['problems']}; solved only by "
                 f"{x}: {s['a_only']}, only by {y}: {s['b_only']}; exact one-sided sign test p = {s['p_sign']:.4g}.")
    g = c["best_gain"]
    lines.append(f"- Best gain per (problem, seed) (0 if unsolved): mean {g['mean_a']:.4f} vs {g['mean_b']:.4f}; Wilcoxon "
                 f"signed-rank (one-sided, {g['n']} non-zero pairs, {g['method']}) p = {g['p']:.4g}"
                 + (f" (scipy: {g['p_scipy']:.4g})" if "p_scipy" in g else "") + ".")
    return lines


def report(res: dict) -> str:
    t, b = res["primary"]
    pg = res["primary_group"]
    h = res["H5a"]["pooled"]
    lines = ["# Exp 5 - trained vs base model on RTL optimization under the formal gate", "",
             f"Split analysed: {res['split']}. Groups: " + ", ".join(res["groups"]) + ". A success is formal PROVEN, "
             "synthesized, and log adp gain >= 0.02 over the start design. Same-latency success: the success keeps "
             "the start design's latency (hidden lineage).", "",
             f"**Headline (H5a, {t} vs {b}, group {pg}):** {t} {h['a'][0]}/{h['a'][1]} "
             f"({_pct(h['a'][0] / max(1, h['a'][1]))}) vs {b} {h['b'][0]}/{h['b'][1]} "
             f"({_pct(h['b'][0] / max(1, h['b'][1]))}); stratified permutation p = {h['p_perm']:.4g} -> "
             f"{'training helped' if h['p_perm'] < ALPHA else 'not significant'} at p < {ALPHA}."]
    names = {"all": "All analysed problems", "train": "Train problems", "near": "Near transfer (held-out instances "
             "of training lineages)", "far": "Far transfer (eval-only lineages)"}
    for g, sm in res["summary"].items():
        if g == "all" and len(res["groups"]) < 2:
            continue
        lines += ["", f"## {names[g]}", ""] + _arm_table(sm)
    lines += ["", f"## H5a (primary): {t} > {b}, {pg}", ""] + _compare_lines(res["H5a"], t, b)
    lines += ["", "## Secondary (Holm-adjusted as one family)", "", "| test | p | Holm p |", "|---|---|---|"]
    lines += [f"| {x['test']} | {x['p']:.4g} | {x['p_holm']:.4g} |" for x in res["holm"]]
    for k, c in (res.get("secondary_tests") or {}).items():
        x, y = k.split(",")
        lines += ["", f"### {x} > {y} ({pg})", ""] + _compare_lines(c, x, y)
    if "same_latency" in res:
        lines += ["", f"### Same-latency success (secondary): {t} > {b}, {pg}", ""] + _compare_lines(
            res["same_latency"], t, b)
    if "far" in res:
        lines += ["", f"### Far transfer (secondary): {t} > {b}", ""] + _compare_lines(res["far"], t, b)
    for k, c in (res.get("descriptive_tests") or {}).items():
        x, y = k.split(",")
        lines += ["", f"### {x} vs {y} ({pg}, descriptive, not in the Holm family)", ""] + _compare_lines(c, x, y)
    lines += ["", "## Memorization and latency of successes", "", "| group | arm | successes | match a lineage node | "
              "beat our best (gain > headroom) | latency of successes |", "|---|---|---|---|---|---|"]
    for g, d in res["memorization"].items():
        for a, m in d.items():
            lines.append(f"| {g} | {a} | {m['successes']} | {m['match_node']} ({_pct(m['match_node_frac'])}) | "
                         f"{m['beats_best']} ({_pct(m['beats_best_frac'])}) | "
                         + ", ".join(f"{k}: {v}" for k, v in m["latency"].items()) + " |")
    tm = res["token_matched"]
    lines += ["", f"## Token-matched view ({pg}, descriptive)", ""]
    if tm:
        big, other = (t, b) if tm["subsampled"] == "a" else (b, t)
        lines.append(f"Completion tokens per sample: {t} {tm['tokens_per_sample']['a']:.0f}, {b} "
                     f"{tm['tokens_per_sample']['b']:.0f}. {big} subsampled to {other}'s token total per (problem, "
                     f"seed), {tm['reps']} draws: {tm['mean_samples']:.1f} samples, {tm['mean_successes']:.1f} "
                     f"successes, {tm['mean_problems_solved']:.1f} problems solved on average; {other}: "
                     f"{tm['other_successes']} successes, {tm['other_problems_solved']} problems solved.")
    else:
        lines.append("Equal tokens per sample (or an empty arm): nothing to match.")
    lines += ["", "## Per lineage", "", "| lineage | group | " + " | ".join(
        f"{a} success, solved" for a in res["summary"]["all"]) + " |", "|---|---|" + "---|" * len(res["summary"]["all"])]
    for lin, d in res["lineage"].items():
        cells = [f"{s['successes']}/{s['samples']}, {s['problems_solved']}/{s['problems']}" if s["samples"] else "-"
                 for a, s in d.items() if a != "_group"]
        lines.append(f"| {lin} | {'/'.join(d['_group'])} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="append", required=True, help="LABEL=glob of scored rows (repeatable)")
    ap.add_argument("--primary", required=True, help="trained,base")
    ap.add_argument("--secondary", action="append", default=[], help="a,b: is a better than b (repeatable)")
    ap.add_argument("--descriptive", action="append", default=[],
                    help="a,b: compared and reported, not tested in the Holm family (repeatable)")
    ap.add_argument("--problems", default="problems/v2/visible.jsonl")
    ap.add_argument("--hidden", default="problems/v2/hidden.jsonl")
    ap.add_argument("--split", default="eval", choices=["eval", "train", "all"])
    ap.add_argument("--seed-regex", default=r"ei_s(\d+)")
    ap.add_argument("--n-perm", type=int, default=N_PERM)
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if a.n_perm < 10000:
        raise SystemExit("--n-perm must be >= 10000 (pre-registered)")
    arms = load_arms(a.arm, a.seed_regex)
    pairs = [tuple(s.split(",")) for s in [a.primary] + a.secondary]
    desc = [tuple(s.split(",")) for s in a.descriptive]
    for p in pairs + desc:
        if len(p) != 2 or any(x not in arms for x in p):
            raise SystemExit(f"pair {p}: need two known arm labels ({', '.join(arms)})")
    res = analyze(arms, problem_info(a.problems, a.hidden), a.split, pairs[0], pairs[1:], a.n_perm, desc)
    text = report(res)
    if a.md:
        Path(a.md).write_text(text, encoding="utf-8", newline="\n")
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
