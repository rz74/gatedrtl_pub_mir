"""LLM-proposer search: the (mu + lambda) loop of ``evolve`` with an LLM in place of random mutation.

Each child is one completion: the LLM sees the spec, a tournament-selected parent design and the gating verifier's
structured feedback on that parent, and returns a full replacement design. Everything else (seeds, selection,
evaluation through all tiers, the log schema) is identical to the mutation search, so the two optimizers are
compared under the same gates by the same analysis scripts.

    python -m gatedrtl.optimizers.llm_search --task popcount --gate sim_weak --seed 0 --generations 6 --lam 8 \
        --model deepseek-chat --temperature 0.8 --max-tokens-total 2000000 \
        --out results/raw/exp1_llm/popcount_sim_weak_s0.jsonl

``--model mock`` runs the whole pipeline offline (no network, no cost). Every completion is logged, with the
prompt version, model id, sampling settings and token usage, to ``<out>.llm.jsonl``.
"""

from __future__ import annotations

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..candidate import Candidate
from ..env import feedback
from ..llm.client import BudgetExceeded, make_client
from ..llm.prompt import PROMPT_VERSION, build_messages, extract_rtl, strip_thinking
from ..runlog import RunLog
from ..task import load_task
from .evolve import add_search_args, search


def main(argv=None):
    ap = argparse.ArgumentParser()
    add_search_args(ap)
    ap.add_argument("--model", required=True, help="model id, or 'mock' for an offline dry run")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=4096, help="per completion")
    ap.add_argument("--max-tokens-total", type=int, default=None, help="hard budget for this run")
    ap.add_argument("--concurrency", type=int, default=8, help="parallel API requests")
    a = ap.parse_args(argv)
    params = {k: int(v) for k, v in (x.split("=") for x in a.param)}
    task = load_task(a.task, params)
    client = make_client(a.model, seed=a.seed, max_tokens_total=a.max_tokens_total)
    calls = RunLog(Path(a.out + ".llm.jsonl"))
    pool = ThreadPoolExecutor(max_workers=a.concurrency)
    state = {"exhausted": False}

    def one(parent, gen, i):
        _, pc, prec = parent
        name, src = next(iter(dict(pc.sources).items()))
        fb = feedback(prec, a.gate, "synth")
        fb["reward"] = round(parent[0], 4)
        msgs = build_messages(task, a.gate, a.objective, src, fb)
        sample_seed = int(hashlib.sha256(f"{a.seed}:{gen}:{i}".encode()).hexdigest()[:8], 16)
        try:
            c = client.complete(msgs, temperature=a.temperature, max_tokens=a.max_tokens, seed=sample_seed)
        except BudgetExceeded:
            state["exhausted"] = True
            return None
        rtl = extract_rtl(strip_thinking(c.text))
        meta = {"model": c.model, "prompt_version": PROMPT_VERSION, "temperature": a.temperature,
                "sample_seed": sample_seed, "extracted": rtl is not None, "finish_reason": c.finish_reason,
                "tokens": {"prompt": c.prompt_tokens, "completion": c.completion_tokens}}
        calls.write({"task": a.task, "gate": a.gate, "seed": a.seed, "gen": gen, "i": i, "parent_hash": pc.rtl_hash,
                     "messages": msgs, "response": c.text, "response_id": c.response_id, "latency_s": c.latency_s,
                     **meta})
        # unparseable output is still a child: it is scored as a lint failure, so format errors stay visible
        return Candidate.from_text(rtl if rtl is not None else c.text, name=name, parent=pc.rtl_hash,
                                   family="llm", llm=meta, parent_family=pc.meta.get("family"))

    def propose(parents, rng, gen, lam):
        if state["exhausted"]:
            return []
        picks = [max(rng.sample(parents, k=min(2, len(parents))), key=lambda x: x[0]) for _ in range(lam)]
        kids = list(pool.map(lambda ip: one(ip[1], gen, ip[0]), enumerate(picks)))
        return [k for k in kids if k is not None]

    search(a, propose, rng_tag="llm")
    pool.shutdown()
    print(f"[llm_search] tokens used: {client.budget.used}" + (" (budget exhausted)" if state["exhausted"] else ""))


if __name__ == "__main__":
    main()
