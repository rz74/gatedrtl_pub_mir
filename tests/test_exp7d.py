from collections import Counter

import pytest

from experiments import exp7b, exp7c, exp7d
from experiments.exp7d_audit import filled
from gatedrtl.fsm import Detector, orbit, suite


def test_fresh_balanced_patterns_and_scaffold():
    assert exp7d.fingerprint() == "37f26ad9d277bc49901899e799643d626aebe541d73771ccf956d9034b14c787"
    used = {orbit(p.task.pattern) for p in (*suite(), *exp7b.problems(), *exp7c.problems())
            if isinstance(p.task, Detector)}
    fresh = exp7d.problems()
    words = {p.task.pattern for p in fresh}
    groups = {orbit(w) for w in words}
    assert len(fresh) == 96 and len(words) == len(groups) == 48 and not used.intersection(groups)
    counts = Counter((len(w), w[0], exp7d.overlap(w)) for w in words)
    assert len(counts) == 8 and set(counts.values()) == {6}
    for p in fresh:
        t = p.task
        assert exp7d.prompt(p, "skeleton") == exp7b.prompt(p, "skeleton")
        scaffold = exp7d.scaffold(t)
        assert scaffold.count(exp7d.TODO) == 1 and t.pattern not in scaffold
        assert f"logic [{len(t.pattern)-1}:0] history;" in scaffold
        assert scaffold.count("history <=") == 1 and "filled <= filled + 1'b1" in scaffold
        assert exp7d.prompt(p, "state")[0]["content"].replace(scaffold, exp7b.shell(t)) == (
            exp7d.prompt(p, "skeleton")[0]["content"])


def test_paired_decision_and_strata():
    plan = list(exp7d.schedule())
    assert len(plan) == 1536 and len({m["sample_seed"] for p, m in plan}) == 768
    for (p, a), (q, b) in zip(plan[::2], plan[1::2]):
        assert p == q and dict(a, arm=b["arm"]) == b
        assert (a["arm"], b["arm"]) == (exp7d.ARMS if a["draw"] % 2 == 0 else exp7d.ARMS[::-1])
    rows = [dict(m, status="NO_CODE", reward=0, tokens=10, prompt_tokens=200, finish="stop") for p, m in plan]
    metrics = exp7d.report(rows, rows)
    assert metrics["paired"]["decision"] == "not supported"
    assert all(r["n"] == 384 for r in metrics["state"]["leading_bit"].values())
    for r in rows:
        if r["arm"] == "state" and r["draw"] == 0:
            r.update(status="PROVEN", rtl_hash="synthetic", reward=1)
    paired = exp7d.analyze(rows)["paired"]
    assert paired["proof_delta"] == .125 and paired["p_one_sided"] == 2**-48
    assert paired["decision"] == "supported"
    for bad in (rows[:-1], [dict(rows[0], arm="timing")] + rows[1:], [dict(rows[0], status="ERROR")] + rows[1:]):
        with pytest.raises(ValueError):
            exp7d.analyze(bad)


@pytest.mark.eda
@pytest.mark.parametrize("enabled", [True, False])
def test_fill_is_necessary_for_leading_zero(enabled):
    p, meta = next((p, m) for p, m in exp7d.schedule()
                   if p.task.enabled == enabled and m["arm"] == "state" and p.task.pattern[0] == "0")
    for text, status in ((exp7d.scaffold(p.task), "FAIL"), (filled(p.task), "PROVEN"),
                         (filled(p.task, False), "FAIL")):
        scored = exp7b.score(p.task, text)
        assert scored["status"] == status
        if status == "PROVEN":
            row = dict(meta, text=text, tokens=140, finish="stop", **scored)
            _, check = exp7d.check_one((row, (p, meta)))
            assert check["all_vectors"] and all(check["context"].values())
