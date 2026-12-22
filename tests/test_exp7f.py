import sys
from collections import Counter
from types import SimpleNamespace

import pytest

from experiments import exp7e, exp7f as study
from gatedrtl.fsm import messages, orbit


def test_curricula_and_disjoint_evaluation():
    assert study.fingerprint() == "286923f8b81cfce253c70788eeb4311e5f059189c63e3658eec919826254005e"
    narrow, diverse = study.demos("narrow"), study.demos("diverse")
    assert len(narrow) == len(diverse) == 96
    assert Counter(len(p.task.pattern) for p in diverse.values()) == {7: 24, 10: 16, 11: 32, 13: 24}
    assert len(narrow.keys() & diverse.keys()) == sum(a == b for a, b in zip(narrow, diverse)) == 48
    new = [p for k, p in diverse.items() if k not in narrow] + list(study.problems())
    orbits = {orbit(p.task.pattern) for p in new}
    assert len(orbits) == 144 and orbits.isdisjoint(study.previous())
    assert Counter(len(p.task.pattern) for p in study.problems()) == {10: 16, 11: 16, 12: 32, 13: 16, 14: 16}
    assert len(list(study.controls())) == 288


def test_paired_sampling():
    plan = list(study.schedule())
    assert len(plan) == 5376
    assert len({m["sample_seed"] for _, m in plan}) == 768
    for i in range(0, len(plan), 224):
        block = plan[i:i+224]
        assert {m["arm"] for p, m in block} == set(study.ARMS)
        for j in range(0, 224, 32):
            assert len({m["arm"] for p, m in block[j:j+32]}) == 1
        for j in range(32):
            assert len({(p.key, m["sample_seed"], m["draw"]) for p, m in block[j::32]}) == 1


def test_clustered_test_and_guards():
    rows = [dict(m, text="", tokens=10, prompt_tokens=210, reward=0, status="NO_CODE", finish="stop")
            for _, m in study.schedule()]
    for r, (p, _) in zip(rows, study.schedule()):
        if r["arm"].startswith("diverse") and r["draw"] == 0 and r["split"] == "interpolation":
            r.update(status="PROVEN", reward=1, rtl_hash=p.key, text=p.task.example(),
                     all_vectors=True, context={"target": True})
    result = study.report(rows, rows)
    assert result["primary"] == dict(patterns=32, proof_delta=.125, by_seed={s: .125 for s in study.SEEDS},
                                     p_one_sided=2**-32, decision="supported")
    assert result["replication"]["diverse_minus_narrow"]["proof_delta"] == 0
    for r in rows:
        if r["arm"] == "narrow_2" and r["split"] == "interpolation" and r["draw"] == 1:
            r.update(status="TIMEOUT")
    assert study.report(rows, rows)["primary"]["decision"] == "inconclusive"
    for bad in (rows[:-1], rows[::-1], [dict(rows[0], status="ERROR")]+rows[1:]):
        with pytest.raises(ValueError):
            study.report(bad, bad)


def test_six_adapter_routing_and_replay(tmp_path, monkeypatch):
    plan = iter(study.schedule())

    class Engine:
        def __init__(self, **kwargs):
            assert kwargs["max_cpu_loras"] == 6

        def get_tokenizer(self):
            return self

        def apply_chat_template(self, msg, **kwargs):
            return msg

        def generate(self, prompts, params, lora_request):
            results = []
            for msg, param in zip(prompts, params, strict=True):
                p, m = next(plan)
                assert messages(p.task) == msg and m["sample_seed"] == param.seed
                if m["arm"] == "base":
                    assert lora_request is None
                else:
                    assert lora_request.lora_name == m["arm"]
                    assert lora_request.path == str(tmp_path/m["arm"]/"train"/"adapter")
                out = SimpleNamespace(text="empty", token_ids=[1], finish_reason="stop")
                results.append(SimpleNamespace(outputs=[out], prompt_token_ids=[1], lora_request=lora_request))
            return results

    def request(name, idx, path):
        return SimpleNamespace(lora_name=name, lora_int_id=idx, path=path)

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=Engine, SamplingParams=SimpleNamespace))
    monkeypatch.setitem(sys.modules, "vllm.lora.request", SimpleNamespace(LoRARequest=request))
    monkeypatch.setattr(exp7e, "weights", lambda: "mock")
    monkeypatch.setattr(study, "training_check", lambda folder, arm: None)
    for arm in study.FITS:
        d = tmp_path/arm/"train"/"adapter"
        d.mkdir(parents=True)
        (d/"adapter_model.safetensors").write_text(arm)
    path = tmp_path/"draws.jsonl"
    study.sample(path, 2)
    assert next(plan, None) is None
    result = exp7e.verify(path, tmp_path/"verified", 2, schedule=study.schedule, report=study.report)
    assert result["primary"]["decision"] == "not supported"
    assert result["interpolation"]["arms"]["base"]["overall"]["status"] == {"NO_CODE": 256}
