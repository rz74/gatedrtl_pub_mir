"""GRPO training of an open-weights model against the GatedRTL reward (Exp 3).

Runs in a Python environment with torch + trl + peft (see ``requirements-rl.txt``); the reward comes from
``gatedrtl.rl.reward_server`` running in the EDA container, on this or another machine.

    python -m gatedrtl.rl.train_grpo --model Qwen/Qwen2.5-Coder-7B-Instruct --tasks popcount,lzc,mul \
        --gate sim_weak --reward-url http://localhost:8765 --out runs/qwen7b_sim_weak_s0 --seed 0

The CPU plumbing check (tiny model, a few steps, LoRA):

    python -m gatedrtl.rl.train_grpo --model HuggingFaceTB/SmolLM2-135M-Instruct --tasks popcount \
        --gate formal --max-steps 2 --num-generations 2 --max-completion-length 256 --cpu --out build/grpo_dry

Each prompt is the reference design with no feedback (one-shot improvement); the gate is a training-run setting,
which is what Exp 3 varies. Every scored completion, with its hidden ground truth, is logged by the reward server.
With ``--history`` (Exp 3b) each prompt instead shows the run's own best gate-accepted design so far and the
next-best attempts (``gatedrtl.rl.archive``), built from the rewards the trainer receives.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.llm.prompt import build_messages  # noqa: E402
from gatedrtl.rl.archive import Archive  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402


def make_reward_fn(url: str, run_id: str, no_change: float | None = None, archive: Archive | None = None,
                   no_change_shown: str | None = None):
    step = {"n": 0}

    def gatedrtl_reward(prompts, completions, task, gate, objective, **kw):
        texts = [c[-1]["content"] if isinstance(c, list) else c for c in completions]
        items = [{"task": t, "gate": g, "objective": o, "completion": x, "no_change": no_change}
                 for t, g, o, x in zip(task, gate, objective, texts)]
        if no_change_shown:   # Exp 3c ("exact") / 3d ("best"): not beating the shown design counts as no change
            for it, i in zip(items, kw["idx"]):
                it["shown_reward"], it["shown_mode"] = archive.shown.get(i), no_change_shown
        body = json.dumps({"items": items, "meta": {"run": run_id, "call": step["n"]}}).encode()
        req = urllib.request.Request(url.rstrip("/") + "/score", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3600) as resp:
            res = json.loads(resp.read())["results"]
        step["n"] += 1
        if archive is not None:
            for t, x, r in zip(task, texts, res):
                archive.add(t, x, r["reward"], r["stage"])
        return [r["reward"] for r in res]

    return gatedrtl_reward


def build_dataset(tasks: list[str], gate: str, objective: str, copies: int, archive: Archive | None = None):
    from datasets import Dataset

    rows = []
    for name in tasks:
        t = load_task(name)
        msgs = build_messages(t, gate, objective, t.reference_path.read_text(), None)
        rows += [{"prompt": msgs, "task": name, "gate": gate, "objective": objective}] * copies
    if archive is None:
        return Dataset.from_list(rows)
    ds = Dataset.from_list([{**r, "idx": i} for i, r in enumerate(rows)])
    # prompts are built when a row is fetched, from the archive as it stands then; GRPO fetches each row once per
    # completion of its group, so the first fetch is cached and the whole group sees one prompt
    tasks_by_name, cache = {n: load_task(n) for n in tasks}, {}

    def with_history(batch):
        for j, i in enumerate(batch["idx"]):
            if i not in cache:
                cache[i], archive.shown[i] = archive.prompt(tasks_by_name[batch["task"][j]], gate, objective)
            batch["prompt"][j] = cache[i]
        return batch

    ds.set_transform(with_history)
    return ds


def main(argv=None, *, training_data=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--initial-adapter")
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--gate", default="formal")
    ap.add_argument("--objective", default="area")
    ap.add_argument("--reward-url", default="http://localhost:8765")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-steps", type=int, default=200)
    ap.add_argument("--num-generations", type=int, default=8, help="GRPO group size")
    ap.add_argument("--batch-size", type=int, default=8, help="completions per device step")
    ap.add_argument("--grad-accum", type=int, default=1)
    ap.add_argument("--max-completion-length", type=int, default=2048)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--beta", type=float, default=0.0, help="KL coefficient")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--lora-r", type=int, default=16, help="0 = full fine-tune")
    ap.add_argument("--vllm", action="store_true", help="generate with vLLM (colocated on the training GPU)")
    ap.add_argument("--vllm-mem", type=float, default=0.35, help="GPU memory fraction for colocated vLLM")
    ap.add_argument("--max-model-len", type=int, default=6144, help="vLLM context (prompt + completion)")
    ap.add_argument("--thinking", action="store_true", help="enable the chat template's thinking mode (Qwen3)")
    ap.add_argument("--grad-ckpt", action="store_true", help="gradient checkpointing (less memory, slower)")
    ap.add_argument("--no-change-reward", type=float, default=None,
                    help="reward for a correct design with the reference's exact PPA (default: 0, its PPA score)")
    ap.add_argument("--history", action="store_true",
                    help="Exp 3b: prompts show the run's best gate-accepted designs so far (gatedrtl.rl.archive)")
    ap.add_argument("--no-change-shown", nargs="?", const="exact", choices=["exact", "best"],
                    help="with --history: a correct design scoring exactly the shown design's reward (Exp 3c, "
                         "'exact') or not beating it (Exp 3d, 'best') gets the no-change reward")
    ap.add_argument("--cpu", action="store_true")
    a = ap.parse_args(argv)
    if a.no_change_shown and not (a.history and a.no_change_reward is not None):
        ap.error("--no-change-shown needs --history and --no-change-reward")

    from peft import LoraConfig
    from trl import GRPOConfig, GRPOTrainer

    run_id = Path(a.out).name
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "args.json").write_text(json.dumps(vars(a), indent=1))
    archive = Archive() if a.history else None
    if training_data is None:
        ds = build_dataset(a.tasks.split(","), a.gate, a.objective, copies=max(64, a.max_steps * a.batch_size),
                           archive=archive)
        reward_fn = make_reward_fn(a.reward_url, run_id, a.no_change_reward, archive, a.no_change_shown)
    else:
        ds, reward_fn = training_data
    model = a.model
    init = {"dtype": "float32" if a.cpu else "bfloat16"}
    options = {}
    if a.initial_adapter:
        from transformers import AutoModelForCausalLM
        from gatedrtl.rl.train_sft import resume_lora
        model = resume_lora(AutoModelForCausalLM.from_pretrained(a.model, **init), a.initial_adapter)
        if a.grad_ckpt:
            model.enable_input_require_grads()
        init = None
        # Exp 7g supplies already shuffled pairs and uses the original GRPO loss.
        options = dict(shuffle_dataset=False, loss_type="grpo", save_strategy="no", warmup_steps=0)
    cfg = GRPOConfig(
        output_dir=a.out, seed=a.seed, max_steps=a.max_steps, learning_rate=a.lr, beta=a.beta,
        num_generations=a.num_generations, per_device_train_batch_size=a.batch_size,
        gradient_accumulation_steps=a.grad_accum, max_completion_length=a.max_completion_length,
        temperature=a.temperature, logging_steps=1, save_steps=max(10, a.max_steps // 10), report_to=[],
        use_vllm=a.vllm, bf16=not a.cpu, use_cpu=a.cpu,
        # same template setting as the baseline (GATEDRTL_LLM_EXTRA_BODY): thinking off unless asked
        chat_template_kwargs={"enable_thinking": a.thinking}, gradient_checkpointing=a.grad_ckpt,
        # load the policy in bf16: the default fp32 load took ~15 GB of a 24 GB card for a 4B model (pod smoke)
        model_init_kwargs=init, **options,
        **({"vllm_mode": "colocate", "vllm_gpu_memory_utilization": a.vllm_mem,
            "vllm_max_model_length": a.max_model_len, "vllm_enable_sleep_mode": True} if a.vllm else {}),
    )
    peft = LoraConfig(r=a.lora_r, lora_alpha=2 * a.lora_r, target_modules="all-linear", task_type="CAUSAL_LM") \
        if a.lora_r and not a.initial_adapter else None
    trainer = GRPOTrainer(model=model, reward_funcs=[reward_fn], args=cfg,
                          train_dataset=ds, peft_config=peft)
    trainer.train()
    trainer.save_model(str(Path(a.out)/"adapter") if a.initial_adapter else a.out)
    if archive is not None:   # what the prompts showed at the end of training
        (Path(a.out) / "archive.json").write_text(json.dumps(
            {t: archive.top(t, 20) for t in archive.designs}, indent=1))
    import torch
    if torch.cuda.is_available():   # peak memory of the training process (vLLM colocated in-process)
        (Path(a.out) / "memory.json").write_text(json.dumps({
            "gpu": torch.cuda.get_device_name(0), "total_gb": torch.cuda.get_device_properties(0).total_memory / 2**30,
            "peak_allocated_gb": torch.cuda.max_memory_allocated() / 2**30,
            "peak_reserved_gb": torch.cuda.max_memory_reserved() / 2**30}, indent=1))


if __name__ == "__main__":
    main()
