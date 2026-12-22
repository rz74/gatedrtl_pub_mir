"""Paired experiment on providing a valid sequential shell, with no transition logic."""
import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from experiments.exp7 import describe, read
from gatedrtl.fsm import Detector, Problem, digest, messages, orbit, suite
from gatedrtl.rl.fsm import GROUP, MAX_TOKENS, REVISION, score, weights

ARMS = ("control", "skeleton")
DECIDED = {"PROVEN", "FAIL"}


def shell(t):
    pause = " else if (!valid) begin\n      hit <= 1'b0;\n    end" if t.enabled else ""
    return f"""{t.header}
  // Declare your state here.
  always_ff @(posedge clk) begin
    if (rst) begin
      hit <= 1'b0;
      // Reset your state here.
    end{pause} else begin
      // Update your state and hit here.
    end
  end
endmodule"""


def prompt(p, arm):
    msg = messages(p.task)
    if arm == "skeleton":
        msg[0]["content"] += ("\nComplete this skeleton. Replace the comments with your logic and "
                              "return the entire module.\n```sv\n" + shell(p.task) + "\n```")
    elif arm != "control":
        raise ValueError("unknown arm")
    return msg


@lru_cache
def problems():
    used = {orbit(p.task.pattern) for p in suite() if isinstance(p.task, Detector)}
    result = []
    for n in range(8, 12):
        words = [f"{i:0{n}b}" for i in range(2**n)]
        count = 0
        for word in sorted(words, key=lambda w: digest(["exp7b", w])):
            if orbit(word) in used:
                continue
            used.add(orbit(word))
            for enabled in (False, True):
                cell = ("valid" if enabled else "plain") + ("_short" if n <= 9 else "_long")
                result.append(Problem("paired", cell, Detector(word, enabled)))
            count += 1
            if count == 12:
                break
        if count != 12:
            raise ValueError("insufficient fresh patterns")
    return tuple(result)


@lru_cache
def fingerprint():
    return digest([[p.record(), prompt(p, "skeleton")] for p in problems()])


def schedule():
    # Both versions of a draw occur in one batch. Alternate which one goes first.
    for p in problems():
        for i in range(GROUP):
            seed = int(digest(["exp7b", p.key, i])[:8], 16) % 2**31
            for arm in (ARMS if i % 2 == 0 else ARMS[::-1]):
                yield p, dict(manifest=fingerprint(), arm=arm, key=p.key, cell=p.cell, revision=REVISION,
                              draw=i, seed=0, sample_seed=seed, temperature=1.0, cap=MAX_TOKENS)


def sample(path, jobs, *, schedule=schedule, prompt=prompt):
    from vllm import LLM, SamplingParams

    if path.exists():
        raise FileExistsError(path)
    plan = list(schedule())
    model = LLM(model=weights(), dtype="bfloat16", max_model_len=2048, seed=0,
                enable_lora=True, max_lora_rank=16, generation_config="vllm")
    tok = model.get_tokenizer()

    def scored(pair):
        (p, meta), result = pair
        out = result.outputs[0]
        return dict(meta, tokens=len(out.token_ids), prompt_tokens=len(result.prompt_token_ids),
                    finish=out.finish_reason, text=out.text, **score(p.task, out.text))

    with path.open("x") as f, ThreadPoolExecutor(jobs) as pool:
        for start in range(0, len(plan), 64):
            batch = plan[start:start+64]
            prompts = [tok.apply_chat_template(prompt(p, m["arm"]), tokenize=False, add_generation_prompt=True,
                                               enable_thinking=False) for p, m in batch]
            params = [SamplingParams(temperature=m["temperature"], top_p=1.0, top_k=-1,
                                     seed=m["sample_seed"], max_tokens=m["cap"]) for _, m in batch]
            outputs = model.generate(prompts, params)
            for row in pool.map(scored, zip(batch, outputs, strict=True)):
                print(json.dumps(row), file=f, flush=True)


def sign_flip(deltas):
    """Exact one-sided paired permutation tail. Flip both protocols together within a pattern."""
    dist = Counter({0: 1})
    for d in deltas:
        new = Counter()
        for x, n in dist.items():
            new[x+d] += n
            new[x-d] += n
        dist = new
    obs = sum(deltas)
    return sum(n for x, n in dist.items() if x >= obs) / sum(dist.values())


def summary(rows):
    stats = describe(rows)
    stats["reached"] = sum(r["status"] in DECIDED for r in rows)
    stats["prompt_tokens"] = sum(r["prompt_tokens"] for r in rows)
    return stats


def analyze(rows, *, schedule=schedule, arms=ARMS):
    by_word = Counter()
    reach = Counter()
    for r, (p, m) in zip(rows, schedule(), strict=True):
        if any(r.get(k) != v for k, v in m.items()):
            raise ValueError("unexpected draw or metadata")
        if (r["status"] not in DECIDED | {"REJECTED", "NO_CODE", "UNKNOWN", "TIMEOUT"}
                or r["reward"] != int(r["status"] == "PROVEN") or r["finish"] not in {"length", "stop"}
                or not 0 <= r["tokens"] <= MAX_TOKENS or not 0 < r["prompt_tokens"] <= 2048-MAX_TOKENS):
            raise ValueError("invalid result or infrastructure failure")
        sign = 1 if r["arm"] == arms[1] else -1
        by_word[p.task.pattern] += sign * r["reward"]
        reach[p.task.pattern] += sign * (r["status"] in DECIDED)
    result = {}
    for arm in arms:
        subset = [r for r in rows if r["arm"] == arm]
        cells = sorted({r["cell"] for r in subset})
        result[arm] = dict(overall=summary(subset), cells={
            c: summary([r for r in subset if r["cell"] == c]) for c in cells})
    p = sign_flip(list(by_word.values()))
    n = len(rows)//2
    inconclusive = any(result[a]["overall"]["unresolved"] > .02 for a in arms)
    result["paired"] = dict(patterns=len(by_word), proof_delta=sum(by_word.values())/n, p_one_sided=p,
                            reach_delta=sum(reach.values())/n,
                            decision="inconclusive" if inconclusive else
                            "supported" if p < .05 and sum(by_word.values()) > 0 else "not supported")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sample", "analyze"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    if args.mode == "sample":
        sample(args.path, args.jobs)
    else:
        print(json.dumps(analyze(read(args.path)), indent=2))
