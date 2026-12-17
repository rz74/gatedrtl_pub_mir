"""Exp 5 Stage B0 (sampling only, no training): N one-shot samples per problem of a lineage problem set
(gatedrtl.problems), each scored against the problem's start design through every tier.

Generation and scoring are separate phases so a scoring failure never costs GPU time again and the next model can
generate while this one is scored:

    GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local \
    python experiments/problem_sampling.py gen --model Qwen/Qwen3-8B --thinking --n 8 --out results/raw/exp5b0/q8b
    python experiments/problem_sampling.py score --out results/raw/exp5b0/q8b
    # -> <out>.gen.jsonl (completions), <out>.jsonl (one scored row per sample)

A sample is a success if formal is PROVEN, synthesis succeeds and log adp improves on the start by at least
problems.MIN_STEP (the Exp 5 definition in the plan). The hidden lineage record is never read here.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.repair_sampling import answer_text  # noqa: E402
from gatedrtl import reward as rw  # noqa: E402
from gatedrtl.candidate import Candidate  # noqa: E402
from gatedrtl.evaluate import evaluate  # noqa: E402
from gatedrtl.llm.client import Completion, make_client  # noqa: E402
from gatedrtl.llm.prompt import PROMPT_VERSION, extract_rtl  # noqa: E402
from gatedrtl.problems import MIN_STEP, TIERS, problem_messages  # noqa: E402
from gatedrtl.sweep import default_jobs  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402


def load_problems(path: str, split: str | None) -> list[dict]:
    rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    return [p for p in rows if split in (None, "all", p["split"])]


def problem_task(p: dict):
    task = load_task(p["task"], p["params"])
    cp = float(p["clock_period_ns"])
    return dataclasses.replace(task, clock_period_ns=cp, raw={**task.raw, "clock_period_ns": cp})


def score(item: dict) -> dict:
    """Every tier on the extracted design, then the Exp 5 verdict against the problem's start metrics."""
    p, answer = item["problem"], item["answer"]
    rtl = extract_rtl(answer) if answer else None
    out = {"extracted": rtl is not None, "status": None, "latency": None, "metrics": None, "gain": None,
           "success": False}
    if rtl is None:
        return out
    try:
        task = problem_task(p)
        rec = evaluate(task, Candidate.from_text(rtl, name=task.reference_path.name), tiers=TIERS)
    except Exception as e:  # noqa: BLE001 - one broken evaluation must not discard the batch
        return {**out, "status": "error", "error": f"{type(e).__name__}: {e}"[:500]}
    t = rec.get("tiers", {})
    fm, sy = t.get("formal") or {}, t.get("synth") or {}
    out.update(lint=(t.get("lint") or {}).get("status"), status=fm.get("status"), latency=fm.get("latency"),
               rtl_hash=rec.get("rtl_hash"))
    if not (t.get("lint") or {}).get("ok"):
        out["status"] = out["status"] or "LINT_FAIL"
    if sy.get("ok") and sy.get("metrics"):
        m, s = rw.derived(sy["metrics"]), rw.derived(p["start_metrics"])
        out["metrics"] = {k: m.get(k) for k in ("area_um2", "wns_ns", "period_eff_ns", "adp")}
        if (m.get("adp") or 0) > 0 and (s.get("adp") or 0) > 0:
            out["gain"] = math.log(s["adp"] / m["adp"])
        elif m.get("adp") is not None:   # slack above the clock period: no meaningful adp, never a success
            out["adp_invalid"] = True
    out["success"] = out["status"] == "PROVEN" and out["gain"] is not None and out["gain"] >= MIN_STEP
    if p.get("latency_allowed") and out["latency"] not in p["latency_allowed"]:
        out.update(success=False, latency_rejected=True)   # fixed-latency variant: other latencies never succeed
    return out


def gen(a) -> None:
    probs = load_problems(a.problems, a.split)
    client = make_client(a.model, timeout_s=3600)
    extra = {**getattr(client, "extra_body", {}), **({"top_p": a.top_p} if a.top_p else {})}
    if a.thinking is not None:
        extra["chat_template_kwargs"] = {"enable_thinking": a.thinking}
    client.extra_body = extra
    path = a.out + ".gen.jsonl"
    # resume: keep rows that got a response, redo errors and anything missing
    kept = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()] if Path(path).exists() else []
    kept = [r for r in kept if not (r["finish_reason"] or "").startswith("error")]
    have = {(r["problem_id"], r["sample"]) for r in kept}
    reqs = [(p, i) for p in probs for i in range(a.n) if (p["problem_id"], i) not in have]

    def one(r):
        p, i = r
        key = f"{p['problem_id']}:{i}" + (f":{a.seed_tag}" if a.seed_tag else "")
        seed = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)
        try:
            c = client.complete(problem_messages(p), temperature=a.temperature, max_tokens=a.max_tokens, seed=seed)
        except Exception as e:  # noqa: BLE001 - a dropped connection must not end the run; the row records it
            c = Completion(text="", model=a.model, finish_reason=f"error: {e}"[:300], prompt_tokens=0,
                           completion_tokens=0, latency_s=0.0)
        reasoning = ((getattr(c, "raw", None) or {}).get("choices") or [{}])[0].get("message", {}) \
            .get("reasoning_content")
        return {"problem_id": p["problem_id"], "sample": i, "label": a.label or a.model, "model": c.model,
                "thinking": a.thinking, "temperature": a.temperature, "top_p": a.top_p, "max_tokens": a.max_tokens,
                "prompt_version": PROMPT_VERSION, "finish_reason": c.finish_reason,
                "tokens": {"prompt": c.prompt_tokens, "completion": c.completion_tokens},
                "latency_s": c.latency_s, "response": c.text, "reasoning_chars": len(reasoning or "")}

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    done = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(a.concurrency) as tp:
        f.writelines(json.dumps(r) + "\n" for r in kept)
        for row in tp.map(one, reqs):
            f.write(json.dumps(row) + "\n")
            done += 1
            if done % 50 == 0:
                f.flush()
                print(f"[b0] {a.label or a.model}: {done}/{len(reqs)} generated", flush=True)
    print(f"[b0] {a.label or a.model}: generation done, {done} samples", flush=True)


def score_all(a) -> None:
    probs = {p["problem_id"]: p for p in load_problems(a.problems, None)}
    rows = [json.loads(x) for x in open(a.out + ".gen.jsonl", encoding="utf-8") if x.strip()]
    # thinking=True: the answer is the text after </think> (vLLM, reasoning inline); a response cut off before it has
    # no answer. Providers that return reasoning separately (DeepSeek) give the answer as the whole content.
    items = [{"problem": probs[r["problem_id"]], "answer": answer_text(r["response"], bool(r["thinking"]))}
             for r in rows]
    with ProcessPoolExecutor(a.jobs or default_jobs()) as pp, \
            open(a.out + ".jsonl", "w", encoding="utf-8", newline="\n") as f:
        n_ok = 0
        for r, s in zip(rows, pp.map(score, items, chunksize=1)):
            p = probs[r["problem_id"]]
            n_ok += s["success"]
            f.write(json.dumps({**r, "task": p["task"], "split": p["split"], **s}, default=str) + "\n")
    print(f"[b0] scored {len(rows)} samples, {n_ok} successes", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["gen", "score"])
    ap.add_argument("--problems", default="problems/v1/visible.jsonl")
    ap.add_argument("--split", default="train", help="train, eval or all")
    ap.add_argument("--model", default=None, help="model id as served (gen)")
    ap.add_argument("--label", default=None)
    ap.add_argument("--n", type=int, default=8, help="samples per problem")
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--thinking", action=argparse.BooleanOptionalAction, default=None,
                    help="Qwen3 thinking mode via chat_template_kwargs (omit for providers without it)")
    ap.add_argument("--concurrency", type=int, default=64)
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--seed-tag", default="", help="mixed into every sampling seed (e.g. run seed and round)")
    ap.add_argument("--out", required=True, help="path prefix")
    a = ap.parse_args(argv)
    gen(a) if a.phase == "gen" else score_all(a)


if __name__ == "__main__":
    main()
