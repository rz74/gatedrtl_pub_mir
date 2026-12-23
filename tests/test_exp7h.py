from collections import Counter
import random

import pytest

from experiments import exp7d, exp7f, exp7g, exp7h as study
from gatedrtl.fsm import orbit


def test_fresh_mixed_split(tmp_path):
    train, test = study.tasks()
    assert study.fingerprint() == "56688f555d3fafe7f9ac55af373678f9b5e9dfe261f274c0e54d5c6281300801"
    previous = (*exp7f.demos("diverse").values(), *exp7f.problems(), *exp7g.tasks()[0], *exp7g.tasks()[1])
    used = exp7f.previous() | {orbit(p.task.pattern) for p in previous}
    new = {orbit(p.task.pattern) for p in train+test}
    assert len(train) == len(test) == 96 and len(new) == 192 and new.isdisjoint(used)
    assert not {len(p.task.pattern) for p in exp7f.demos("diverse").values()} & {12, 14}
    assert Counter(len(p.task.pattern) for p in train) == {10: 32, 11: 32, 13: 32}
    assert Counter(len(p.task.pattern) for p in test) == {10: 16, 11: 16, 13: 16, 12: 24, 14: 24}
    for n in study.TRAIN:
        assert sum(exp7d.overlap(p.task.pattern) for p in train if len(p.task.pattern) == n) == 24
    for n in range(10, 15):
        strata = Counter((p.task.pattern[0], exp7d.overlap(p.task.pattern)) for p in test if len(p.task.pattern) == n)
        assert len(strata) == 4 and len(set(strata.values())) == 1
    path = tmp_path/"demos.jsonl"
    exp7g.export(path, study.DESIGN)
    assert exp7g.sha(path) == study.DESIGN.demo_sha
    assert len(list(exp7g.controls(study.DESIGN))) == 192
    for seed in study.SEEDS:
        order = [r["meta"]["key"] for r in study.read(path)]
        random.Random(seed).shuffle(order)
        assert order == [p.key for p in study.ordered(seed)]
        rows = [dict(step=i//2, key=key, tokens=100, status="FAIL", reward=0)
                for i, key in enumerate(order) for _ in range(8)]
        assert exp7g.validate_scores(rows, seed, study.DESIGN)["mixed"] == 0
        with pytest.raises(ValueError):
            exp7g.validate_scores(rows, seed)


def test_same_sampling_seeds():
    plan = list(study.schedule())
    assert len(plan) == 6912 and len({m["sample_seed"] for _, m in plan}) == 768
    for i in range(0, len(plan), 288):
        block = plan[i:i+288]
        assert {m["adapter_id"] for _, m in block} == set(range(1, 10))
        for j in range(32):
            assert len({(p.key, m["sample_seed"], m["draw"]) for p, m in block[j::32]}) == 1


def test_both_unseen_lengths_required():
    rows = [dict(m, text="", tokens=10, prompt_tokens=210, reward=0, status="NO_CODE", finish="stop")
            for _, m in study.schedule()]

    def wins(method, length):
        for r, (p, _) in zip(rows, study.schedule(), strict=True):
            if r["arm"].startswith(method) and r["draw"] == 0 and len(p.task.pattern) == length:
                r.update(text=p.task.example(), rtl_hash=p.key, reward=1, status="PROVEN",
                         all_vectors=True, context={"target": True})

    wins("grpo", 12)
    verdict = study.report(rows, rows)["primary"]
    assert verdict["first"]["decision"] == "not supported"
    assert verdict["second"]["decision"] == "not tested"
    wins("grpo", 14)
    wins("frozen", 11)
    data = study.report(rows, rows)
    assert not data["familiar"]["within_five_points"]
    assert data["primary"]["second"]["decision"] == "supported"
    for v in data["primary"]["first"]["by_length"].values():
        assert v["p_one_sided"] == 2**-24 and v["proof_delta"] == .125
    wins("sft", 14)
    assert study.report(rows, rows)["primary"]["second"]["decision"] == "not supported"
    for r in rows:
        if r["arm"] == "grpo_2" and r["split"] == "extrapolation" and r["draw"] == 1:
            r["status"] = "UNKNOWN"
    assert study.report(rows, rows)["primary"]["first"]["decision"] == "inconclusive"


def test_width_probe_checks_complete_source_and_requested_digits():
    from experiments.exp7h_diagnostics import width
    from gatedrtl.fsm import Detector
    t = Detector("010101100110")
    for n in range(10, 15):
        base = Detector("1"*n).example()
        code = base.replace("'b"+"1"*n, "'b"+t.pattern).replace("[3:0] filled", "[6:0] filled")
        assert width(t, code) == str(n)
        assert width(t, base) == "wrong_digits"
        assert width(t, code.replace("filled + 1", "filled + 2")) == "other"


def test_exploratory_prefix_ignores_the_rest_of_the_design():
    from experiments.exp7h_prefix import classify
    from gatedrtl.fsm import Detector
    t = Detector("001010011011")
    rtl = t.example()
    assert classify(t, rtl.split("history;")[0] + "history;") == "same"
    assert classify(t, rtl.replace(t.pattern, "0")) == "same"
    assert classify(t, rtl.replace("[11:0]", "[10:0]")) == "different"
    assert classify(t, rtl.replace("history", "state")) == "unmatched"
    assert classify(t, "// comment\n" + rtl) == "unmatched"
