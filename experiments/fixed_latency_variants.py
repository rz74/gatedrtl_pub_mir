"""Exp 5 Stage D: fixed-latency training variants. Every train problem gets a copy whose prompt says the latency must
stay the start design's latency (``latency_allowed``; gatedrtl.problems.scoring_text) and whose samples succeed only
at that latency (experiments/problem_sampling.score). The pilot's gains were all re-pipelining; these variants give
expert iteration same-latency logic improvements to learn from. Eval problems are not touched.

    python experiments/fixed_latency_variants.py problems/v2/visible.jsonl problems/v2/hidden.jsonl \
        --out problems/v2/visible_d.jsonl     # all v2 problems plus one variant per train problem
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

SUFFIX = "_fixlat"


def variants(visible: list[dict], hidden: dict[str, dict]) -> list[dict]:
    out = []
    for p in visible:
        if p["split"] != "train":
            continue
        h = hidden[p["problem_id"]]
        lat = next(n["latency"] for n in h["nodes"] if n["id"] == h["start"])
        out.append({**p, "problem_id": p["problem_id"] + SUFFIX, "latency_allowed": [int(lat)]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("visible")
    ap.add_argument("hidden")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    vis = [json.loads(x) for x in open(a.visible, encoding="utf-8") if x.strip()]
    hid = {r["problem_id"]: r for r in map(json.loads, open(a.hidden, encoding="utf-8"))}
    var = variants(vis, hid)
    with open(Path(a.out), "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(p) + "\n" for p in vis + var)
    print(f"{len(vis)} problems + {len(var)} fixed-latency variants -> {a.out}")


if __name__ == "__main__":
    main()
