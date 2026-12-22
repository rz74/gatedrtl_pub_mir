import json
import sys
from collections import Counter
from types import SimpleNamespace

import pytest

from experiments import exp7b, exp7c, exp7d, exp7e
from gatedrtl.fsm import Detector, messages, orbit, suite


def test_split_and_schedule():
    assert exp7e.fingerprint() == "9179d959c8defa62b137997e7c13e19b44c22fec5d83a2053d732785b0d0fffb"
    prev = {orbit(p.task.pattern) for p in (*suite(), *exp7b.problems(), *exp7c.problems(), *exp7d.problems())
            if isinstance(p.task, Detector)}
    items = exp7e.problems()
    assert Counter(p.split for p in items) == {"seen": 8, "fresh": 48, "longer": 16, "shorter": 16}
    assert len({orbit(p.task.pattern) for p in items}) == 88
    assert all((p.split == "seen") == (p.key in exp7e.training(exp7e.CELL)) for p in items)
    for p in items:
        if p.split != "seen":
            assert orbit(p.task.pattern) not in prev
    plan = list(exp7e.schedule())
    assert len(plan) == 1408 and len({m["sample_seed"] for p, m in plan}) == 704
    for i in range(0, len(plan), 64):
        for (p, a), (q, b) in zip(plan[i:i+32], plan[i+32:i+64], strict=True):
            assert p == q and dict(a, arm=b["arm"], adapter_id=b["adapter_id"]) == b
            assert (a["arm"], b["arm"]) == (exp7e.ARMS if i//64 % 2 == 0 else exp7e.ARMS[::-1])


def test_frozen_export_and_training_checks(tmp_path):
    demos = tmp_path/"demos.jsonl"
    exp7e.export(demos)
    rows = exp7e.read(demos)
    assert len(rows) == 96
    for row, p in zip(rows, exp7e.training(exp7e.CELL).values(), strict=True):
        assert row["messages"][:-1] == messages(p.task)
        assert row["messages"][-1]["content"] == f"```sv\n{p.task.example()}```"
    folder = tmp_path/"train"
    folder.mkdir()
    config = dict(seed=1, epochs=3, lr=1e-4, grad_accum=8, lora_r=16, max_len=2048,
                  thinking=False, limit=0, cpu=False, adapter_only=True, model=exp7e.REVISION)
    (folder/"args.json").write_text(json.dumps(config))
    summary = dict(examples=96, used=96, steps=36, tasks=[exp7e.CELL])
    (folder/"summary.json").write_text(json.dumps(summary))
    (folder/"train_log.jsonl").write_text("".join(
        json.dumps(dict(step=i, epoch=i//12, loss=1.0))+"\n" for i in range(36)))
    assert exp7e.training_check(folder) == [1.0]*3
    (folder/"summary.json").write_text(json.dumps(dict(summary, used=95)))
    with pytest.raises(ValueError, match="coverage"):
        exp7e.training_check(folder)


def test_analysis_excludes_recall_and_length_probes():
    rows = [dict(m, text="", tokens=12, prompt_tokens=200, reward=0, status="NO_CODE", finish="stop")
            for _, m in exp7e.schedule()]

    def prove_several(split):
        for r, (p, _) in zip(rows, exp7e.schedule(), strict=True):
            if r["arm"] == "sft" and r["split"] == split and r["draw"] == 0:
                r.update(status="PROVEN", reward=1, text=p.task.example(), all_vectors=True,
                         rtl_hash=exp7e.Candidate.from_text(p.task.example()).rtl_hash, context={"target": True})

    for split in ("seen", "shorter", "longer"):
        prove_several(split)
    result = exp7e.report(rows, rows)
    assert result["primary"]["decision"] == "not supported"
    assert result["seen"]["sft"]["overall"]["seen_source"] == 8
    prove_several("fresh")
    result = exp7e.report(rows, rows)
    assert result["primary"]["decision"] == "supported"
    assert result["primary"]["proof_delta"] == .125 and result["primary"]["p_one_sided"] == 2**-48
    assert result["fresh"]["sft"]["overall"]["same_template"] == 48
    assert result["fresh"]["sft"]["overall"]["seen_source"] == 0
    for bad in (rows[:-1], rows[::-1], [dict(rows[0], status="ERROR")] + rows[1:]):
        with pytest.raises(ValueError):
            exp7e.report(bad, bad)


def test_mock_model_adapter_routing(monkeypatch, tmp_path):
    plan = iter(exp7e.schedule())

    class FakeModel:
        def __init__(self, **kwargs):
            assert kwargs["enable_lora"] and kwargs["max_lora_rank"] == 16

        def get_tokenizer(self):
            return self

        def apply_chat_template(self, msg, **kwargs):
            assert not kwargs["enable_thinking"]
            return msg

        def generate(self, prompts, params, lora_request):
            assert len(prompts) == len(params) == 32
            results = []
            for msg, param in zip(prompts, params):
                p, m = next(plan)
                assert msg == messages(p.task)
                assert param.seed == m["sample_seed"] and param.max_tokens == 768
                assert (lora_request is not None) == (m["arm"] == "sft")
                out = SimpleNamespace(text="empty", token_ids=[1], finish_reason="stop")
                results.append(SimpleNamespace(outputs=[out], prompt_token_ids=[1, 2], lora_request=lora_request))
            return results

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=FakeModel, SamplingParams=SimpleNamespace))
    monkeypatch.setitem(sys.modules, "vllm.lora.request", SimpleNamespace(LoRARequest=lambda name, idx, path: SimpleNamespace(lora_int_id=idx, lora_name=name)))
    monkeypatch.setattr(exp7e, "weights", lambda: "mock")
    monkeypatch.setattr(exp7e, "training_check", lambda folder: None)
    path = tmp_path/"draws.jsonl"
    exp7e.sample(path, 2)
    assert next(plan, None) is None
    result = exp7e.verify(path, tmp_path/"verified", 2)
    assert result["fresh"]["base"]["overall"]["status"] == {"NO_CODE": 384}
