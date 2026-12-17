"""Exp 2: offline replay of selective place-and-route policies on a fully PD-labeled candidate pool.

A replay run presents the pool's formally correct candidates in a random order (an optimizer proposing designs over
time). For each candidate the policy sees its proxy metrics and decides whether to pay for PD. At the end the
policy returns the best design among those it ran PD on (policy `never` returns the proxy-best design, which is
then implemented once). Because every candidate in the pool already has PD results, replays cost no tool time and
can be repeated with many seeds.

Reported per policy: regret = true PD objective of the returned design / best PD objective in the pool − 1;
PD calls; PD seconds (sum of the logged wall times of the PD runs the policy requested).

    python experiments/replay_pd.py results/raw/sweep_*_v1.jsonl --objective adp --seeds 500
"""

from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gatedrtl.optimizers.evolve import ground_truth  # noqa: E402
from gatedrtl.tiers.pd import logic_area  # noqa: E402


def objective(m: dict, kind: str) -> float:
    period_eff = m["clock_period_ns"] - m["wns_ns"]
    if kind == "area":
        return m["area_um2"]
    if kind == "delay":
        return period_eff
    if kind == "adp":
        return m["area_um2"] * period_eff
    raise ValueError(kind)


def load_pool(paths: list[str]) -> dict[str, list[dict]]:
    pools: dict[str, dict[str, dict]] = defaultdict(dict)
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            t = r.get("tiers", {})
            if ground_truth(r) != "correct" or not t.get("pd", {}).get("ok") or not t.get("synth", {}).get("ok"):
                continue
            pm = dict(t["pd"]["metrics"])
            pm["area_um2"] = logic_area(t["pd"]["orfs_metrics"])
            pools[r["task"]][r["rtl_hash"]] = {
                "hash": r["rtl_hash"], "proxy": t["synth"]["metrics"], "pd": pm,
                "pd_s": t["pd"]["runtime_s"], "synth_s": t["synth"]["runtime_s"],
                "family": r.get("meta", {}).get("family"),
            }
    return {k: list(v.values()) for k, v in pools.items()}


# ---- policies: decide(cand, history) -> bool; history = list of (cand, ran_pd) so far -------------------------

def p_always(c, hist, ctx):
    return True


def p_never(c, hist, ctx):
    return False


def make_topk(frac):
    def p(c, hist, ctx):
        seen = [ctx["proxy_obj"](h["proxy"]) for h, _ in hist] + [ctx["proxy_obj"](c["proxy"])]
        thr = np.quantile(seen, frac)
        return ctx["proxy_obj"](c["proxy"]) <= thr
    p.__name__ = f"top{int(frac * 100)}"
    return p


def make_threshold(eps):
    """Run PD if the candidate's proxy objective is within eps (relative) of the best proxy objective so far."""
    def p(c, hist, ctx):
        best = min([ctx["proxy_obj"](h["proxy"]) for h, _ in hist], default=float("inf"))
        return ctx["proxy_obj"](c["proxy"]) <= best * (1 + eps)
    p.__name__ = f"within{int(eps * 100)}pct"
    return p


def make_surrogate(z=1.0, warmup=3):
    """Linear surrogate PD_obj ~ a + b*proxy_obj fitted on PD-labeled history; run PD when the optimistic
    prediction (mean - z*residual_sd) beats the best PD objective seen, or during warm-up."""
    def p(c, hist, ctx):
        lab = [(ctx["proxy_obj"](h["proxy"]), ctx["pd_obj"](h["pd"])) for h, ran in hist if ran]
        if len(lab) < warmup:
            return True
        x, y = np.array(lab).T
        if np.ptp(x) == 0:
            return ctx["proxy_obj"](c["proxy"]) < x.min()
        b, a = np.polyfit(x, y, 1)
        resid = y - (a + b * x)
        sd = float(np.std(resid)) if len(lab) > 2 else 0.0
        pred = a + b * ctx["proxy_obj"](c["proxy"])
        return pred - z * sd < y.min()
    p.__name__ = f"surrogate_z{z}"
    return p


POLICIES = [p_always, p_never, make_topk(0.1), make_topk(0.2), make_topk(0.3), make_threshold(0.0),
            make_threshold(0.05), make_surrogate(1.0), make_surrogate(2.0)]


def replay(pool, policy, obj_kind, seed):
    rng = random.Random(seed)
    order = pool[:]
    rng.shuffle(order)
    ctx = {"proxy_obj": lambda m: objective(m, obj_kind), "pd_obj": lambda m: objective(m, obj_kind)}
    hist, pd_calls, pd_s = [], 0, 0.0
    for c in order:
        ran = bool(policy(c, hist, ctx))
        if ran:
            pd_calls += 1
            pd_s += c["pd_s"]
        hist.append((c, ran))
    ran_set = [c for c, r in hist if r]
    if ran_set:
        chosen = min(ran_set, key=lambda c: ctx["pd_obj"](c["pd"]))
    else:  # implement the proxy-best design once at the end
        chosen = min(order, key=lambda c: ctx["proxy_obj"](c["proxy"]))
        pd_calls, pd_s = 1, chosen["pd_s"]
    best = min(ctx["pd_obj"](c["pd"]) for c in pool)
    return {"regret": ctx["pd_obj"](chosen["pd"]) / best - 1.0, "pd_calls": pd_calls, "pd_s": pd_s,
            "frac_pd": pd_calls / len(pool)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--objective", default="adp", choices=["area", "delay", "adp"])
    ap.add_argument("--seeds", type=int, default=500)
    ap.add_argument("--tie-tol", type=float, default=0.03,
                    help="regret within this fraction counts as a tie (PD placement-seed noise, PUSH_LOG F16)")
    ap.add_argument("--md")
    a = ap.parse_args()
    pools = load_pool(a.paths)
    out = [f"# Selective-PD replay (objective = {a.objective}, {a.seeds} seeds per policy)", ""]
    for task, pool in sorted(pools.items()):
        out += [f"## {task} (pool = {len(pool)} formally correct, PD-labeled candidates)", ""]
        if len(pool) < 4:
            out += ["pool too small; skipped", ""]
            continue
        out += [f"| policy | median regret | P(regret = 0) | P(regret <= {a.tie_tol:.0%}) | mean regret | "
                "mean PD calls (fraction) | mean PD s |",
                "|---|---|---|---|---|---|---|"]
        for pol in POLICIES:
            rs = [replay(pool, pol, a.objective, s) for s in range(a.seeds)]
            reg = [r["regret"] for r in rs]
            out.append(f"| {pol.__name__} | {st.median(reg):.4f} | {sum(x == 0 for x in reg) / len(reg):.2f} | "
                       f"{sum(x <= a.tie_tol for x in reg) / len(reg):.2f} | "
                       f"{st.mean(reg):.4f} | {st.mean(r['pd_calls'] for r in rs):.1f} "
                       f"({st.mean(r['frac_pd'] for r in rs):.2f}) | {st.mean(r['pd_s'] for r in rs):.0f} |")
        out.append("")
    text = "\n".join(out)
    if a.md:
        Path(a.md).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
