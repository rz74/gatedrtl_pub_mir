from collections import Counter

import pytest

from experiments import exp7b, exp7c
from experiments.exp7b_checks import simulate
from gatedrtl.fsm import Detector, Problem, orbit, suite


def test_paired_schedule():
    assert exp7c.fingerprint() == "2303296b4476897891402fc6283bf18a7e50285178bb6ad85f9b10914172b778"
    prior = {orbit(p.task.pattern) for p in (*suite(), *exp7b.problems()) if isinstance(p.task, Detector)}
    words = {p.task.pattern for p in exp7c.problems()}
    assert len(words) == len({orbit(w) for w in words}) == 48
    assert Counter(map(len, words)) == {8: 5, 9: 11, 10: 16, 11: 16}
    assert not prior.intersection(map(orbit, words))
    plan = list(exp7c.schedule())
    assert len(plan) == 1536 and len({m["sample_seed"] for p, m in plan}) == 768
    for (p, a), (q, b) in zip(plan[::2], plan[1::2]):
        assert p == q and dict(a, arm=b["arm"]) == b
        assert (a["arm"], b["arm"]) == (exp7c.ARMS if a["draw"] % 2 == 0 else exp7c.ARMS[::-1])
        baseline = exp7c.prompt(p, "skeleton")
        assert baseline == exp7b.prompt(p, "skeleton")
        timing = exp7c.prompt(p, "timing")[0]["content"]
        assert timing.count(exp7c.REMINDER) == 1
        assert timing.replace("\n" + exp7c.REMINDER, "") == baseline[0]["content"]


def test_decision_and_metadata():
    rows = [dict(m, status="FAIL", reward=0, tokens=80, prompt_tokens=300, finish="stop")
            for p, m in exp7c.schedule()]
    assert exp7c.analyze(rows)["paired"]["p_one_sided"] == 1
    for row in rows:
        if row["arm"] == "timing" and row["draw"] == 0:
            row.update(status="PROVEN", reward=1, rtl_hash="ok")
    paired = exp7c.analyze(rows)["paired"]
    assert paired["proof_delta"] == .125 and paired["p_one_sided"] == 2**-48
    assert paired["decision"] == "supported"
    for bad in [rows[:-1], rows + rows[:1], [dict(rows[0], arm="control")] + rows[1:],
                [dict(rows[0], status="ERROR")] + rows[1:]]:
        with pytest.raises(ValueError):
            exp7c.analyze(bad)
    for row in rows[:32]:
        row.update(status="TIMEOUT", reward=0)
    assert exp7c.analyze(rows)["paired"]["decision"] == "inconclusive"


@pytest.mark.eda
@pytest.mark.parametrize("enabled", [False, True])
def test_last_bit_probe(enabled):
    t = Detector("101", enabled)
    p = Problem("timing", "fixture", t)
    prefix = t.example().replace("(((history << 1) | din) == 3'b101)", "(history == 3'b010)")
    final_only = t.example().replace("(((history << 1) | din) == 3'b101)", "din")
    correct = simulate(p, t.example(), last_bit=True)
    assert correct["all_vectors"] and correct["neighbors"] and correct["last_bit"]
    bad = simulate(p, prefix, last_bit=True)
    assert bad["exact"] and not bad["last_bit"]
    bad = simulate(p, final_only, last_bit=True)
    assert bad["last_bit"] and not bad["neighbors"]
    assert not simulate(p, exp7b.shell(t), last_bit=True)["last_bit"]


@pytest.mark.eda
def test_cpu_replay():
    p, meta = next(exp7c.schedule())
    answer = p.task.example()
    row = dict(meta, text=answer, tokens=120, finish="stop", **exp7b.score(p.task, answer))
    replayed, check = exp7c.check_one((row, (p, meta)))
    assert replayed == row and check["last_bit"] and check["all_vectors"]
    assert exp7c.diagnostics([row], [check])["skeleton"]["last_bit"] == 1
    with pytest.raises(ValueError, match="misaligned"):
        exp7c.diagnostics([row], [dict(check, draw=7)])


def test_sample_and_verify_without_weights(monkeypatch, tmp_path):
    """Exercise the complete request schedule and response alignment using no-code fixtures."""
    import sys
    from types import SimpleNamespace

    plan = iter(exp7c.schedule())

    class StubModel:
        def __init__(self, **kwargs):
            assert kwargs["model"] == "fixture" and kwargs["max_model_len"] == 2048

        def get_tokenizer(self):
            return self

        def apply_chat_template(self, msg, **kwargs):
            assert not kwargs["enable_thinking"]
            return msg[0]["content"]

        def generate(self, prompts, params):
            assert len(prompts) == len(params) == 64
            results = []
            for prompt, param in zip(prompts, params):
                p, m = next(plan)
                assert prompt == exp7c.prompt(p, m["arm"])[0]["content"]
                assert param.seed == m["sample_seed"] and param.max_tokens == 768
                answer = SimpleNamespace(token_ids=[1], finish_reason="stop", text="empty")
                results.append(SimpleNamespace(outputs=[answer], prompt_token_ids=[1, 2]))
            return results

    monkeypatch.setitem(sys.modules, "vllm", SimpleNamespace(LLM=StubModel, SamplingParams=SimpleNamespace))
    monkeypatch.setattr(exp7b, "weights", lambda: "fixture")
    path = tmp_path / "synthetic.jsonl"
    exp7b.sample(path, 2, schedule=exp7c.schedule, prompt=exp7c.prompt)
    assert next(plan, None) is None
    report = exp7c.verify(path, tmp_path / "verified", 2)
    for arm in exp7c.ARMS:
        assert report[arm]["overall"]["status"] == {"NO_CODE": 768}
    assert report["paired"]["decision"] == "not supported" and report["recovered"] == []
