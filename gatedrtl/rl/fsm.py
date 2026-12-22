"""Exp 7 training hook for the existing single-device TRL harness."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..fsm import fingerprint, messages, suite
from ..llm.prompt import extract_rtl, strip_thinking
from ..tiers.formal_fsm import evaluate

MODEL = "Qwen/Qwen3-1.7B"
REVISION = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
CELLS = sorted({p.cell for p in suite() if p.split == "train"})
MAX_TOKENS = 768
GROUP = 8


def weights():
    from huggingface_hub import snapshot_download
    return snapshot_download(MODEL, revision=REVISION, local_files_only=True)


def training(cell):
    items = {p.key: p for p in suite() if p.cell == cell and p.split == "train"}
    if len(items) != 96:
        raise ValueError("invalid training cell")
    return items


def score(task, text):
    answer = strip_thinking(text)
    rtl = extract_rtl(answer) if "<think>" not in answer else None
    if not rtl:
        return {"status": "NO_CODE", "reward": 0, "runtime_s": 0}
    return evaluate(task, rtl)


def reward_callback(items, out, jobs):
    def proof_reward(prompts, completions, problem_key, completion_ids, trainer_state, **kw):
        def one(args):
            key, prompt, completion, ids = args
            task = items[key].task
            if prompt != messages(task):
                raise ValueError("prompt/key mismatch")
            text = completion[-1]["content"] if isinstance(completion, list) else completion
            return dict(key=key, step=trainer_state.global_step, text=text, tokens=len(ids), **score(task, text))

        batch = zip(problem_key, prompts, completions, completion_ids, strict=True)
        with ThreadPoolExecutor(jobs) as pool:
            rows = list(pool.map(one, batch))
        with out.open("a") as f:
            for row in rows:
                print(json.dumps(row), file=f)
        if any(r["status"] == "ERROR" for r in rows):
            raise RuntimeError("formal tool error, inspect scores before proceeding")
        return [float(r["reward"]) for r in rows]

    return proof_reward


def export_sft(items, path, *, manifest=None):
    with path.open("x") as f:
        for key, p in items.items():
            text = f"```sv\n{p.task.example()}```"
            row = {"messages": messages(p.task) + [{"role": "assistant", "content": text}],
                   "meta": {"task": p.cell, "key": key, "manifest": manifest or fingerprint()}}
            print(json.dumps(row), file=f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["train", "export", "smoke"])
    ap.add_argument("cell", choices=CELLS)
    ap.add_argument("out", type=Path)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--seed", type=int, choices=[1, 2, 3], default=1)
    a = ap.parse_args()
    items = training(a.cell)
    if a.mode == "export":
        return export_sft(items, a.out)

    from datasets import Dataset
    from . import train_grpo

    a.out.mkdir(parents=True, exist_ok=False)
    smoke = a.mode == "smoke"
    model = "HuggingFaceTB/SmolLM2-135M-Instruct" if smoke else weights()
    (a.out / "study.json").write_text(json.dumps(dict(cell=a.cell, manifest=fingerprint(), mode=a.mode)))
    ds = Dataset.from_list([{"prompt": messages(p.task), "problem_key": key} for key, p in items.items()])
    fn = reward_callback(items, a.out / "scores.jsonl", a.jobs)
    args = ["--tasks", a.cell, "--model", model, "--out", str(a.out), "--seed", str(a.seed),
            "--max-steps", "1" if smoke else "96", "--num-generations", "2" if smoke else str(GROUP),
            "--batch-size", "2", "--grad-accum", "1" if smoke else "8", "--lr", "2e-5",
            "--max-completion-length", "16" if smoke else str(MAX_TOKENS)]
    args += ["--cpu"] if smoke else ["--grad-ckpt", "--vllm", "--vllm-mem", "0.45", "--max-model-len", "2048"]
    train_grpo.main(args, training_data=(ds, fn))


if __name__ == "__main__":
    main()
