import sys
from collections import Counter
from types import SimpleNamespace

import pytest

from experiments import exp7d, exp7e, exp7f, exp7g, exp7h, exp7i as study
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import messages, orbit


def test_new_patterns_and_prompts():
    assert study.fingerprint() == "5941bbbfc15196d8b05d8d99c68dcdb7bf32ff5bd1e6fa084a601291a729d741"
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks()):
        used.update(orbit(p.task.pattern) for p in group)
    counts = Counter()
    for p in study.problems():
        word = p.task.pattern
        assert orbit(word) not in used
        used.add(orbit(word))
        counts[len(word), word[0], exp7d.overlap(word)] += 1
        plain = messages(p.task)
        assert study.prompt_parts(p, dict(condition="plain")) == (plain, "")
        hint, prefix = study.prompt_parts(p, dict(condition="length"))
        assert not prefix
        assert hint[0]["content"] == plain[0]["content"] + f"\nThe target pattern is {len(word)} bits long."
        chat, prefix = study.prompt_parts(p, dict(condition="prefix"))
        assert chat == plain and prefix == f"```sv\n{p.task.header}\n  logic [{len(word)-1}:0] history;\n"
    assert counts == {(n, b, overlap): 6 for n in (12, 14) for b in "01" for overlap in (True, False)}


def test_balanced_schedule():
    plan = list(study.schedule())
    assert len(plan) == 10368 and len({m["sample_seed"] for p, m in plan}) == 384
    for i in range(0, len(plan), 864):
        block = plan[i:i+864]
        for j in range(32):
            matched = block[j::32]
            assert len({(p.key, m["draw"], m["sample_seed"]) for p, m in matched}) == 1
            assert {(m["arm"], m["condition"]) for p, m in matched} == {
                (a, c) for a in study.ARMS for c in study.CONDITIONS}
        for p, m in block:
            assert list(study.ARMS)[m["adapter_id"]-1] == m["arm"]
    for arm in study.ARMS:
        for split in exp7h.HELD:
            order = [m["condition"] for p, m in plan[::32] if m["arm"] == arm and p.split == split]
            assert Counter(order[::3]) == {c: 2 for c in study.CONDITIONS}


def test_hash_guard(tmp_path):
    folder = tmp_path/next(iter(study.ARMS))/"adapter"
    folder.mkdir(parents=True)
    for name in study.FILES:
        (folder/name).write_text("wrong")
    with pytest.raises(ValueError, match="changed checkpoint"):
        study.folders(tmp_path)


def test_three_paired_tests_and_fail_closed():
    rows = []
    for p, m in study.schedule():
        c = m["condition"]
        row = dict(m, text=study.prompt_parts(p, m)[1], tokens=1, prompt_tokens=study.prompt_size(p, c),
                   finish="stop", status="NO_CODE", reward=0)
        if m["arm"].startswith("grpo") and m["draw"] < {"plain": 0, "length": 1, "prefix": 2}[c]:
            rtl = p.task.example()
            row.update(text=f"```sv\n{rtl}```", status="PROVEN", reward=1, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                       context={"target": True}, all_vectors=True)
        rows.append(row)
    data = study.report(rows, rows)
    assert len(data["primary"]) == 3 and set(data["primary"].values()) == {"supported"}
    assert "decision" not in data["by_method"]["sft"]["interpolation"]["comparisons"]["prefix_minus_plain"]
    for split in data["by_method"]["grpo"].values():
        assert split["comparisons"]["length_minus_plain"]["proof_delta"] == .125
        assert split["comparisons"]["prefix_minus_length"]["p_one_sided"] == 2**-24
        assert split["conditions"]["prefix"]["proven_history_width"] == {"same": 144}
    for r in rows:
        if r["split"] == "extrapolation" and r["condition"] == "length" and r["reward"]:
            r.update(status="FAIL", reward=0)
    assert study.report(rows, rows)["primary"]["length_minus_plain"] == "not supported"
    for r in rows:
        if r["arm"] == "grpo_3" and r["split"] == "interpolation" and r["condition"] == "length" and r["draw"] == 0:
            r.update(status="TIMEOUT", reward=0)
    assert study.report(rows, rows)["primary"] == {
        "length_minus_plain": "inconclusive", "prefix_minus_length": "inconclusive", "prefix_minus_plain": "supported"}
    for changes in (dict(prompt_tokens=1), dict(status="ERROR"), dict(reward=1), dict(adapter_id=9)):
        with pytest.raises(ValueError):
            study.report([dict(rows[0], **changes)]+rows[1:], rows)
    with pytest.raises(ValueError):
        study.report(rows, [dict(rows[0], condition="prefix")]+rows[1:])
    with pytest.raises(ValueError):
        study.report(rows[:-1], rows[:-1])


def test_all_requests_with_mock_engine_and_replay(monkeypatch, tmp_path):
    expected = iter(study.schedule())

    class Engine:
        def __init__(self, **kwargs):
            assert kwargs["max_cpu_loras"] == 9

        def get_tokenizer(self):
            return self

        def apply_chat_template(self, chat, **kwargs):
            assert kwargs == dict(tokenize=False, add_generation_prompt=True, enable_thinking=False)
            return chat[0]["content"] + "\n"

        def generate(self, prompts, params, lora_request):
            outputs = []
            for prompt, param in zip(prompts, params, strict=True):
                p, m = next(expected)
                chat, prefix = study.prompt_parts(p, m)
                assert prompt == self.apply_chat_template(chat, tokenize=False, add_generation_prompt=True,
                                                          enable_thinking=False) + prefix
                assert lora_request.lora_name == m["arm"] and lora_request.lora_int_id == m["adapter_id"]
                assert param.seed == m["sample_seed"] and param.max_tokens == 768
                out = SimpleNamespace(text="empty", token_ids=[1], finish_reason="stop")
                ids = [1]*study.prompt_size(p, m["condition"])
                outputs.append(SimpleNamespace(outputs=[out], prompt_token_ids=ids, lora_request=lora_request))
            return outputs

    def request(name, idx, path):
        assert path == str(tmp_path/name/"adapter")
        return SimpleNamespace(lora_name=name, lora_int_id=idx)

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=Engine, SamplingParams=SimpleNamespace))
    monkeypatch.setitem(sys.modules, "vllm.lora.request", SimpleNamespace(LoRARequest=request))
    monkeypatch.setattr(exp7e, "weights", lambda: "mock")
    monkeypatch.setattr(study, "folders", lambda root, hashes: {a: root/a for a in study.ARMS})
    path = tmp_path/"draws.jsonl"
    study.sample(path, tmp_path, 2)
    assert next(expected, None) is None
    result = exp7e.verify(path, tmp_path/"verified", 2, schedule=study.schedule, report=study.report)
    assert set(result["primary"].values()) == {"not supported"}
    for r, (p, m) in zip(study.read(path), study.schedule(), strict=True):
        assert r["text"] == study.prompt_parts(p, m)[1] + "empty"
