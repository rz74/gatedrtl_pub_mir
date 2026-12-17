"""Summarize a sweep JSONL: per-candidate table, verifier confusion, proxy-vs-physical correlation, tool costs.

    python experiments/analyze_sweep.py results/raw/sweep_popcount.jsonl [--md out.md]
"""

from __future__ import annotations

import argparse
import json
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gatedrtl.optimizers.evolve import ground_truth  # noqa: E402


def spearman(x, y):
    from scipy.stats import spearmanr
    if len(x) < 3:
        return None, None
    r = spearmanr(x, y)
    return float(r.statistic), float(r.pvalue)


def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def rows(recs):
    out = []
    for r in recs:
        t = r.get("tiers", {})
        sm = t.get("synth", {}).get("metrics", {}) or {}
        pm = dict(t.get("pd", {}).get("metrics", {}) or {})
        if t.get("pd", {}).get("orfs_metrics"):   # recompute with the current definition (fixes v0 records)
            from gatedrtl.tiers.pd import logic_area
            pm["area_um2"] = logic_area(t["pd"]["orfs_metrics"])
        sim = {k: v.get("pass") for k, v in t.get("sim", {}).get("tiers", {}).items()}
        out.append({
            "family": r.get("meta", {}).get("family"), "knobs": r.get("meta", {}).get("knobs"),
            "hash": r.get("rtl_hash", "")[:10], "pd_seed": r.get("pd_seed"),
            "truth": ground_truth(r), "formal": t.get("formal", {}).get("status"),
            "formal_s": t.get("formal", {}).get("runtime_s"), "latency": t.get("formal", {}).get("latency"),
            "sim": sim,
            "synth_area": sm.get("area_um2"), "synth_wns": sm.get("wns_ns"), "synth_s": t.get("synth", {}).get("runtime_s"),
            "pd_area": pm.get("area_um2"), "pd_wns": pm.get("wns_ns"), "pd_wl": pm.get("wirelength_um"),
            "pd_s": t.get("pd", {}).get("runtime_s"), "pd_status": t.get("pd", {}).get("status"),
            "sim_s": t.get("sim", {}).get("runtime_s"), "lint_s": t.get("lint", {}).get("runtime_s"),
            "error": r.get("error"),
        })
    return out


def fmt(v, nd=3):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def report(path, md=None):
    rs = rows(load(path))
    lines = [f"# Sweep summary: `{Path(path).name}`", "", f"{len(rs)} records.", ""]
    lines.append("| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(rs, key=lambda r: (r["family"] or "", json.dumps(r["knobs"]))):
        s = r["sim"]
        lines.append("| " + " | ".join([
            str(r["family"]), json.dumps(r["knobs"]), fmt(r["latency"]), r["truth"],
            f"{r['formal']} ({fmt(r['formal_s'], 1)})",
            *[{True: "pass", False: "FAIL", None: "–"}[s.get(k)] for k in ("weak", "published", "strong", "impossible")],
            fmt(r["synth_area"], 1), fmt(r["synth_wns"]), fmt(r["pd_area"], 1), fmt(r["pd_wns"]),
            fmt(r["pd_wl"], 0), fmt(r["pd_s"], 1)]) + " |")
    lines.append("")
    # verifier confusion against ground truth
    lines.append("## Verifier tiers vs ground truth")
    lines.append("")
    lines.append("| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |")
    lines.append("|---|---|---|---|---|")
    for k in ("weak", "published", "strong", "impossible"):
        c = {"ac": 0, "ai": 0, "rc": 0, "ri": 0}
        for r in rs:
            if r["truth"] not in ("correct", "incorrect") or r["sim"].get(k) is None:
                continue
            key = ("a" if r["sim"][k] else "r") + ("c" if r["truth"] == "correct" else "i")
            c[key] += 1
        lines.append(f"| {k} | {c['ac']} | {c['ai']} | {c['rc']} | {c['ri']} |")
    lines.append("")
    # proxy fidelity among correct, PD-complete candidates
    ok = [r for r in rs if r["truth"] == "correct" and r["pd_area"] is not None and r["synth_area"] is not None]
    lines.append("## Proxy vs physical (formally correct candidates with PD results)")
    lines.append("")
    lines.append(f"n = {len(ok)}")
    if len(ok) >= 3:
        ra, pa = spearman([r["synth_area"] for r in ok], [r["pd_area"] for r in ok])
        rw_, pw = spearman([r["synth_wns"] for r in ok], [r["pd_wns"] for r in ok])
        lines.append(f"- Spearman(synth area, PD area) = {fmt(ra)} (p = {fmt(pa, 4)})")
        lines.append(f"- Spearman(synth WNS, PD WNS) = {fmt(rw_)} (p = {fmt(pw, 4)})")
    lines.append("")
    lines.append("## Tool cost (seconds, wall)")
    lines.append("")
    for key in ("lint_s", "sim_s", "formal_s", "synth_s", "pd_s"):
        v = [r[key] for r in rs if r[key] is not None]
        if v:
            lines.append(f"- {key[:-2]}: median {st.median(v):.1f}, max {max(v):.1f}, total {sum(v):.0f} (n={len(v)})")
    text = "\n".join(lines) + "\n"
    if md:
        Path(md).write_text(text)
    print(text)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--md")
    a = ap.parse_args()
    report(a.path, a.md)
