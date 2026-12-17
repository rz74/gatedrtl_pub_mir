"""Exp 4 (sampling diagnostic, no training): one-shot samples vs repair turns that show the formal gate's feedback.

Each episode starts from the RL prompt (the reference design, no feedback). Every turn's design is scored through
every tier. If it is not correct and better than the reference, the gate's structured feedback (lint errors, formal
status and counterexample, the attempt's and the reference's PPA, the reward) goes back as the next user message, up
to --turns turns. Turn 1 of every episode is an independent one-shot sample, so the one-shot rate and the best-of-k
baseline come from the same run (``experiments/analyze_exp4.py``).

    GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local \
    python experiments/repair_sampling.py --model Qwen/Qwen3-4B --n 32 --turns 4 --out results/raw/exp4/base.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.sample_baseline import TASKS, _safe_score  # noqa: E402
from gatedrtl.llm.client import Completion, make_client  # noqa: E402
from gatedrtl.llm.prompt import PROMPT_VERSION, build_messages  # noqa: E402
from gatedrtl.rl.reward_server import _warm_ref  # noqa: E402
from gatedrtl.sweep import default_jobs  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402

BETTER = 0.005   # correct and better: formal-correct with an area reward above this (as in sample_baseline)
NO_DESIGN = "no design found: return the complete design in exactly one ```systemverilog code block"


def success(s: dict) -> bool:
    return s.get("truth") == "correct" and (s.get("reward") or 0) > BETTER


def answer_text(text: str, thinking: bool) -> str:
    """The part of a response after the reasoning. A thinking response cut off before ``</think>`` has no answer:
    a draft inside the reasoning is never scored."""
    if not thinking:
        return text
    return text.split("</think>", 1)[1] if "</think>" in text else ""


def repair_message(s: dict) -> str:
    fb = dict(s.get("feedback") or {})
    if not s.get("extracted"):
        fb = {"error": NO_DESIGN, **fb}
    return ("## Evaluation of your design\n\n```json\n" + json.dumps(fb, indent=1, default=str)[:4000] + "\n```\n\n"
            "A positive reward means the design passed the check and improved on the reference. Propose one "
            "improved design. Briefly explain the idea, then give the complete code.")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="model id as served (a LoRA module name is fine)")
    ap.add_argument("--label", default=None, help="config name in the log (default: --model)")
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--n", type=int, default=32, help="episodes per task")
    ap.add_argument("--turns", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=2048, help="per turn")
    ap.add_argument("--thinking", action="store_true", help="Qwen3 thinking mode (chat_template_kwargs)")
    ap.add_argument("--objective", default="area")
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    tasks = a.tasks.split(",")
    label = a.label or a.model
    client = make_client(a.model, timeout_s=3600)
    client.extra_body = {**getattr(client, "extra_body", {}), "chat_template_kwargs": {"enable_thinking": a.thinking}}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    for name in tasks:   # references first, one at a time: parallel first-time evaluations race on a work dir
        _warm_ref([name, {}])
    eps = []
    for name in tasks:
        t = load_task(name)
        msgs = build_messages(t, "formal", a.objective, t.reference_path.read_text(), None)
        eps += [{"task": name, "ep": i, "messages": list(msgs), "done": False} for i in range(a.n)]

    def gen(args):
        ep, turn = args
        seed = int(hashlib.sha256(f"{ep['task']}:{ep['ep']}:{turn}".encode()).hexdigest()[:8], 16)
        try:
            return client.complete(ep["messages"], temperature=a.temperature, max_tokens=a.max_tokens, seed=seed)
        except RuntimeError as e:   # e.g. the conversation outgrew the server's context: the episode ends, failed
            return Completion(text="", model=a.model, finish_reason=f"error: {e}"[:300], prompt_tokens=0,
                              completion_tokens=0, latency_s=0.0)

    with open(a.out, "w") as f, ThreadPoolExecutor(a.concurrency) as tp, \
            ProcessPoolExecutor(a.jobs or default_jobs()) as pp:
        for turn in range(1, a.turns + 1):
            active = [e for e in eps if not e["done"]]
            if not active:
                break
            comps = list(tp.map(gen, [(e, turn) for e in active]))
            answers = [answer_text(c.text, a.thinking) for c in comps]
            items = [{"task": e["task"], "gate": "formal", "objective": a.objective, "completion": x,
                      "with_feedback": True} for e, x in zip(active, answers)]
            scores = list(pp.map(_safe_score, items))
            for e, c, x, s in zip(active, comps, answers, scores):
                ok = success(s)
                f.write(json.dumps({"config": label, "model": c.model, "thinking": a.thinking, "task": e["task"],
                                    "ep": e["ep"], "turn": turn, "success": ok, "prompt_version": PROMPT_VERSION,
                                    "temperature": a.temperature, "finish_reason": c.finish_reason,
                                    "tokens": {"prompt": c.prompt_tokens, "completion": c.completion_tokens},
                                    "response": c.text, **s}, default=str) + "\n")
                e["done"] = ok or (c.finish_reason or "").startswith("error")
                e["messages"] += [{"role": "assistant", "content": x or "(no answer: the response hit the length "
                                                                       "limit)"},
                                  {"role": "user", "content": repair_message(s)}]
            f.flush()
            print(f"[exp4] {label} turn {turn}: {len(active)} episodes, {sum(map(success, scores))} successes",
                  flush=True)


if __name__ == "__main__":
    main()
