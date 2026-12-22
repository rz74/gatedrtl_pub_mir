"""Supervised warm start for Exp 3f/3g: LoRA fine-tune on search-found improvements, then merge into the base.

The data is ``experiments/export_sft.py`` output: chat messages whose last turn is the improved design. Loss is on that
turn only. The merged model is a plain checkpoint, so ``train_grpo`` and ``vllm serve`` load it like the base model.

    python -m gatedrtl.rl.train_sft --model Qwen/Qwen3-4B --data build/sft/warm_all.jsonl --out runs/sft_all_s1 --seed 1

The plumbing check on CPU:

    python -m gatedrtl.rl.train_sft --model HuggingFaceTB/SmolLM2-135M-Instruct --data build/sft/warm_all.jsonl \
        --limit 4 --cpu --out build/sft_dry
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def encode(tok, messages: list[dict], max_len: int, thinking: bool = False) -> tuple[list[int], list[int]] | None:
    """Token ids and labels (-100 on the prompt). The answer follows the generation prompt the model is sampled
    after (thinking off by default; with ``thinking`` the target is the raw completion, reasoning included, as
    sampled with thinking on) and ends with the template's end-of-turn token."""
    prompt = tok.apply_chat_template(messages[:-1], add_generation_prompt=True, tokenize=False,
                                     enable_thinking=thinking)
    end = "<|im_end|>" if "<|im_end|>" in tok.get_vocab() else tok.eos_token
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    c = tok(messages[-1]["content"] + end, add_special_tokens=False)["input_ids"]
    if len(p) + len(c) > max_len:
        return None
    return p + c, [-100] * len(p) + c


def chunked_loss(model, ids: list[int], labels: list[int], dev: str, chunk: int):
    """Mean next-token cross-entropy over the labelled positions, the same value as the model's own loss, but the
    logits exist one chunk at a time (each chunk is checkpointed and recomputed in backward)."""
    import torch
    from torch.utils.checkpoint import checkpoint
    h = model(input_ids=torch.tensor([ids], device=dev), output_hidden_states=True,
              logits_to_keep=1).hidden_states[-1][0]
    tgt = torch.tensor(labels[1:] + [-100], device=dev)
    pos = (tgt != -100).nonzero().squeeze(1)
    head = model.get_output_embeddings()

    def part(hs, t):
        return torch.nn.functional.cross_entropy(head(hs).float(), t, reduction="sum")

    total = sum(checkpoint(part, h[pos[i:i + chunk]], tgt[pos[i:i + chunk]], use_reentrant=False)
                for i in range(0, len(pos), chunk))
    return total / max(1, len(pos))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=1)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--grad-accum", type=int, default=8, help="examples per optimizer step (micro-batch 1)")
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--max-len", type=int, default=4096)
    ap.add_argument("--limit", type=int, default=0, help="use only the first N examples (plumbing checks)")
    ap.add_argument("--thinking", action="store_true", help="targets are thinking-mode completions (Exp 5)")
    ap.add_argument("--loss-chunk", type=int, default=0,
                    help="compute the loss over the labelled tokens in chunks of this many, recomputing each "
                         "chunk's logits in backward (long completions: full-vocabulary logits would not fit)")
    ap.add_argument("--adapter-only", action="store_true", help="save the LoRA adapter and skip the merged model")
    ap.add_argument("--cpu", action="store_true")
    a = ap.parse_args(argv)

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_linear_schedule_with_warmup

    random.seed(a.seed)
    torch.manual_seed(a.seed)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "args.json").write_text(json.dumps(vars(a), indent=1))
    tok = AutoTokenizer.from_pretrained(a.model)
    rows = [json.loads(line) for line in open(a.data)]
    if a.limit:
        rows = rows[:a.limit]
    data = [e for e in (encode(tok, r["messages"], a.max_len, a.thinking) for r in rows) if e is not None]
    dev = "cpu" if a.cpu else "cuda"
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.float32 if a.cpu else torch.bfloat16).to(dev)
    if not a.cpu:
        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=a.lora_r, lora_alpha=2 * a.lora_r, target_modules="all-linear",
                                             task_type="CAUSAL_LM"))
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
    n_steps = max(1, a.epochs * len(data) // a.grad_accum)
    sched = get_linear_schedule_with_warmup(opt, max(1, n_steps // 20), n_steps)
    log = open(out / "train_log.jsonl", "w")
    model.train()
    step, acc, acc_loss = 0, 0, 0.0
    for ep in range(a.epochs):
        order = list(range(len(data)))
        random.shuffle(order)
        for i in order:
            ids, labels = data[i]
            if a.loss_chunk:
                loss = chunked_loss(model, ids, labels, dev, a.loss_chunk)
            else:
                loss = model(input_ids=torch.tensor([ids], device=dev), labels=torch.tensor([labels], device=dev)).loss
            (loss / a.grad_accum).backward()
            acc, acc_loss = acc + 1, acc_loss + loss.item()
            if acc == a.grad_accum:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad()
                log.write(json.dumps({"step": step, "epoch": ep, "loss": acc_loss / acc}) + "\n")
                log.flush()
                step, acc, acc_loss = step + 1, 0, 0.0
                if step >= n_steps:
                    break
    model.save_pretrained(out / "adapter")
    if not a.adapter_only:
        merged = model.merge_and_unload()
        merged.save_pretrained(out / "merged")
        tok.save_pretrained(out / "merged")
    (out / "summary.json").write_text(json.dumps({"examples": len(rows), "used": len(data), "steps": step,
                                                  "tasks": sorted({r["meta"]["task"] for r in rows})}, indent=1))


if __name__ == "__main__":
    main()
