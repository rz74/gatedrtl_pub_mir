"""Exp 5 expert iteration: the SFT set for the next round, built from scored samples of the train problems
(``experiments/problem_sampling.py score`` output). Keeps successes only (formal PROVEN and log adp gain >= MIN_STEP
over the start design), one per distinct design (rtl hash) per problem, at most --cap per problem (largest gain
first, then the shorter completion), so no problem or lineage dominates. Each row is the problem's prompt plus the
raw completion, reasoning included, for ``train_sft --thinking``.

    python experiments/ei_data.py runs/ei_s1/r0_train.jsonl runs/ei_s1/r1_train.jsonl --out runs/ei_s1/data_r2.jsonl
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.problems import problem_messages  # noqa: E402


def select(rows: list[dict], probs: dict[str, dict], cap: int, max_repipe: int | None = None,
           start_latency: dict[str, int] | None = None) -> list[dict]:
    """``max_repipe``: at most this many of a problem's examples may have a latency above the start design's
    (``start_latency``: problem id -> latency, default 1)."""
    start_latency = start_latency or {}
    by = collections.defaultdict(dict)
    for r in rows:
        p = probs.get(r["problem_id"])
        if not (r.get("success") and p and p["split"] == "train" and r.get("rtl_hash")):
            continue
        old = by[r["problem_id"]].get(r["rtl_hash"])
        if old is None or (r["gain"], -r["tokens"]["completion"]) > (old["gain"], -old["tokens"]["completion"]):
            by[r["problem_id"]][r["rtl_hash"]] = r
    out = []
    for pid in sorted(by):
        ranked = sorted(by[pid].values(), key=lambda r: (-r["gain"], r["tokens"]["completion"]))
        if max_repipe is None:
            best = ranked[:cap]
        else:   # re-pipelined designs gain far more adp, so pure by-gain selection would train only pipelining
            start = start_latency.get(pid, 1)
            best, n_re = [], 0
            for r in ranked:
                re = (r.get("latency") or start) > start
                if re and n_re >= max_repipe:
                    continue
                best.append(r)
                n_re += re
                if len(best) == cap:
                    break
        out += [{"messages": problem_messages(probs[pid]) + [{"role": "assistant", "content": r["response"]}],
                 "meta": {"task": probs[pid]["task"], "problem_id": pid, "rtl_hash": r["rtl_hash"],
                          "gain": r["gain"], "latency": r.get("latency"), "label": r.get("label"),
                          "completion_tokens": r["tokens"]["completion"]}} for r in best]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scored", nargs="+", help="scored sample files (<prefix>.jsonl)")
    ap.add_argument("--problems", default="problems/v2/visible.jsonl")
    ap.add_argument("--cap", type=int, default=4, help="examples per problem")
    ap.add_argument("--max-repipe", type=int, default=None,
                    help="at most this many re-pipelined examples (latency above the start's) per problem")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    probs = {p["problem_id"]: p for p in map(json.loads, open(a.problems, encoding="utf-8"))}
    rows = [json.loads(x) for f in a.scored for x in open(f, encoding="utf-8") if x.strip()]
    # every problems/v2 start design has latency 1 (checked against the hidden lineage records); a fixed-latency
    # variant states its own
    start = {pid: (p.get("latency_allowed") or [1])[0] for pid, p in probs.items()}
    out = select(rows, probs, a.cap, a.max_repipe, start)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in out)
    print(f"[ei_data] {len(rows)} samples -> {len(out)} examples from {len({r['meta']['problem_id'] for r in out})} "
          f"problems", flush=True)


if __name__ == "__main__":
    main()
