from collections import Counter
from itertools import product

import pytest

from experiments import exp7r, exp7t, exp7u as u


def test_counterbalanced_schedule_and_anchors():
    assert list(u.CHECKPOINTS) == list(u.ARMS)
    assert u.fingerprint() == "5a9e0ff2293b81cab639c89035c0eab2ab795cea5e22da9ff14ab98154d295cb"
    assert Counter(map(len, u.repeats())) == {12: 2, 14: 2}
    plan = iter(u.schedule())
    anchors = []
    for p, m in exp7t.schedule():
        q, n = next(plan)
        assert p == q and n == dict(m, manifest=u.fingerprint(), condition=u.NEW[m["condition"]])
        assert u.prompt_size(q, n["condition"]) == u.prompt_size(p, m["condition"])
        if p.task.pattern in u.repeats():
            anchors.append((p, dict(m, manifest=u.fingerprint())))
    assert len(anchors) == 3840 and anchors == list(plan)
    for p in exp7t.problems():
        for c in u.NEW.values():
            chat, prefix = u.prompt_parts(p, dict(condition=c))
            assert not prefix and exp7r.sentence(p.task.rule, c) in chat[0]["content"]


def test_signed_paired_contrasts():
    x = {k: 1 for k in product(range(24), u.SEEDS, range(8), u.RULES)}
    y = dict.fromkeys(x, 0)
    assert u.compare(x, y, int, False)["p_two_sided"] == 2**-23
    assert u.compare(y, x, int, False)["decision"] == "lower"
    assert u.compare(x, x, int, False)["decision"] == "not supported"
    assert u.compare(x, y, int, True)["decision"] == "inconclusive"
    other = {k: -1 if k[1] == 2 else 1 for k in x}
    assert u.compare(other, y, int, False)["decision"] == "not supported"
    y.pop(next(iter(y)))
    with pytest.raises(ValueError, match="missing"):
        u.compare(x, y, int, False)


def test_factorial_join_excludes_repeats():
    def synthetic(plan):
        data = {}
        for p, m in plan:
            style = m["condition"]
            r = m["rule"]
            actual = u.RULES[u.RULES.index(r) ^ {"original": 0, "reversed": 2, "paraphrase": 1, "both": 3}[style]]
            key = (m["arm"], p.key, m["sample_seed"], style)
            data[key] = (dict(m, status="PROVEN" if r == actual else "FAIL", reward=int(r == actual), text=actual),
                         {"behavior": actual})
        return data
    old, new = synthetic(exp7t.schedule()), synthetic(u.schedule())
    result = u.factorial(old, new)
    assert set(result["anchors"].values()) == {3840}
    for cell in result["factorial"].values():
        assert cell["joint"] == {"n": 4608, "all_formats": 0}
        assert cell["effects"]["hit_minus_history"]["order"] == 1
        assert cell["effects"]["hit_minus_history"]["vocabulary"] == -1
        assert cell["effects"]["proof"]["order"] == -.5
    next(iter(new.values()))[0]["seed"] = -1
    with pytest.raises(ValueError, match="misaligned"):
        u.factorial(old, new)


def test_supplement_is_limited_to_known_sources_and_task(monkeypatch):
    from experiments import exp7u_audit as audit
    from gatedrtl.candidate import Candidate

    task = exp7t.problems()[0].task
    rtl = task.example()
    monkeypatch.setattr(audit.exp7p, "crosscheck", lambda job: "original")
    assert audit.check((task, rtl)) == "original"
    monkeypatch.setattr(audit, "LATE", {Candidate.from_text(rtl).rtl_hash})
    with pytest.raises(ValueError, match="unexpected task"):
        audit.check((task, rtl))
