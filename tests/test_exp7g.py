from collections import Counter

import pytest

from experiments import exp7d, exp7f, exp7g as study
from gatedrtl.fsm import orbit


def test_frozen_split_and_order(tmp_path):
    assert study.fingerprint() == "5f52d72cf2f6b0ad4638a4f09e5277f2c594f77c42b69348a2597b70675d9c75"
    train, test = study.tasks()
    used = set(exp7f.previous())
    used.update(orbit(p.task.pattern) for p in (*exp7f.demos("diverse").values(), *exp7f.problems()))
    new = {orbit(p.task.pattern) for p in train+test}
    assert len(train) == len(test) == 96 and len(new) == 192 and new.isdisjoint(used)
    assert all(len(p.task.pattern) == 13 for p in train)
    assert Counter(len(p.task.pattern) for p in test) == {10: 8, 11: 8, 12: 16, 13: 48, 14: 16}
    for split in (train, test):
        for n in {len(p.task.pattern) for p in split}:
            groups = Counter((p.task.pattern[0], exp7d.overlap(p.task.pattern))
                             for p in split if len(p.task.pattern) == n)
            assert len(groups) == 4 and len(set(groups.values())) == 1
    path = tmp_path/"demos.jsonl"
    study.export(path)
    assert study.sha(path) == "d22c9cf47e3fdb8d25f5c922b90d7d6816c5d4b431f471280fa1bceac52df77e"
    assert len(list(study.controls())) == 192
    assert len({tuple(p.key for p in study.ordered(s)) for s in study.SEEDS}) == 3


def test_rollout_checks():
    rows = [dict(step=i//2, key=p.key, tokens=200, reward=int(j == 0), status="PROVEN" if not j else "FAIL")
            for i, p in enumerate(study.ordered(2)) for j in range(8)]
    assert study.validate_scores(rows, 2)["mixed"] == 96
    for bad in (rows[:-1], rows[::-1], [dict(rows[0], status="ERROR")]+rows[1:],
                [dict(rows[0], reward=0)]+rows[1:]):
        with pytest.raises(ValueError):
            study.validate_scores(bad, 2)
    with pytest.raises(ValueError):
        study.validate_scores(rows, 3)


def test_matched_schedule_and_routing():
    plan = list(study.schedule())
    assert len(plan) == 6912 and len({m["sample_seed"] for _, m in plan}) == 768
    for i in range(0, len(plan), 288):
        block = plan[i:i+288]
        assert {m["adapter_id"] for _, m in block} == set(range(1, 10))
        for j in range(32):
            assert len({(p.key, m["sample_seed"], m["draw"]) for p, m in block[j::32]}) == 1
        for j in range(0, 288, 32):
            assert len({m["arm"] for _, m in block[j:j+32]}) == 1
        for p, m in block:
            assert list(study.ARMS)[m["adapter_id"]-1] == m["arm"]


def test_hierarchical_decisions():
    rows = [dict(m, text="", tokens=10, prompt_tokens=210, reward=0, status="NO_CODE", finish="stop")
            for _, m in study.schedule()]
    assert study.report(rows, rows)["primary"]["second"]["decision"] == "not tested"

    def add_successes(method):
        for row, (p, _) in zip(rows, study.schedule(), strict=True):
            if p.split == "primary" and row["arm"].startswith(method) and row["draw"] == 0:
                row.update(text=p.task.example(), rtl_hash=p.key, reward=1, status="PROVEN",
                           all_vectors=True, context={"target": True})

    add_successes("grpo")
    result = study.report(rows, rows)["primary"]
    for name in ("first", "second"):
        assert result[name]["decision"] == "supported"
        assert result[name]["proof_delta"] == .125 and result[name]["p_one_sided"] == 2**-48
    add_successes("sft")
    assert study.report(rows, rows)["primary"]["second"]["decision"] == "not supported"
    for r in rows:
        if r["arm"] == "frozen_3" and r["split"] == "primary" and r["draw"] == 0:
            r.update(status="UNKNOWN")
    result = study.report(rows, rows)["primary"]
    assert result["first"]["decision"] == "inconclusive" and result["second"]["decision"] == "not tested"
    for bad in (rows[:-1], rows[::-1], [dict(rows[0], status="ERROR")]+rows[1:]):
        with pytest.raises(ValueError):
            study.report(bad, bad)
