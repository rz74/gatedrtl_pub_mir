import json
from collections import Counter, defaultdict

import pytest

from experiments import exp7d, exp7p, exp7q, exp7r, exp7s, exp7t as t
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import orbit


def test_balance_and_exact_single_slot_replacement():
    assert t.fingerprint() == "19514b4d7a8afd4ba1667e7edd08d74dd6e5c0441d772bfa2c9cf5b36b55bfcb"
    control = t.training("all")
    assert len({p.key for p, _ in control}) == len(control) == 192
    for method in t.METHODS:
        counts = Counter()
        changes = Counter()
        words = defaultdict(set)
        for (p, style), (base, c), line in zip(t.training(method), control, t.demos(method).splitlines(), strict=True):
            assert p.task.pattern == base.task.pattern and style == c
            if base.task.rule != method:
                assert p == base
            else:
                changes[p.task.pattern] += 1
            assert p.task.rule != method
            words[p.task.pattern].add(p.task.rule)
            counts[style, p.task.rule] += 1
            row = json.loads(line)
            assert row["meta"] == dict(task="rule_mix", key=p.key)
            assert row["messages"][:-1] == t.prompt_parts(p, dict(condition=style))[0]
            assert row["messages"][-1]["content"] == f"```sv\n{p.task.example()}```"
        assert len(words) == 48 and all(v == set(t.RULES)-{method} for v in words.values())
        assert sum(changes.values()) == len(changes) == (0 if method == "all" else 48)
        assert set(counts.values()) == ({12} if method == "all" else {16})
        assert {c for c, r in counts} == set(exp7r.STYLES)
    with pytest.raises(ValueError):
        t.training("invalid")


def test_fresh_targets_order_and_matched_seeds():
    prior = exp7p.prior_orbits(exp7p.patterns()+exp7q.patterns()+exp7r.patterns()+exp7s.tasks()[1])
    quota = Counter()
    for p in t.patterns():
        w = p.task.pattern
        assert orbit(w) not in prior
        prior.add(orbit(w))
        quota[len(w), w[0], exp7d.overlap(w)] += 1
    assert len(quota) == 8 and set(quota.values()) == {6}
    matched, first = defaultdict(set), Counter()
    for i, (p, m) in enumerate(t.schedule()):
        if i % 32 == 0:
            arm = m["arm"]
            first[arm, p.split, m["rule"], m["condition"]] += 1
        assert arm == m["arm"] == list(t.ARMS)[m["adapter_id"]-1]
        assert p.task.rule == m["rule"] and p.key == m["key"]
        matched[p.task.pattern, m["draw"], m["sample_seed"]].add((arm, m["rule"], m["condition"]))
    assert i+1 == 46080 and len(matched) == 384 and all(len(v) == 120 for v in matched.values())
    assert len(first) == 240 and set(first.values()) == {6}


def test_rotation_decisions_and_behavior_labels():
    rows = []
    for p, m in t.schedule():
        method, seed = t.ARMS[m["arm"]]
        good = m["condition"] == "both" and (method != p.task.rule)
        if p.task.rule == "hold_keep" and seed == 3:
            good = method == "hold_keep"
        rtl = p.task.example() if good else ""
        rows.append(dict(m, text=rtl, tokens=175, finish="stop", prompt_tokens=t.prompt_size(p, m["condition"]),
                         status="PROVEN" if good else "NO_CODE", reward=int(good), all_vectors=good,
                         context={"stall": good}, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                         behavior=p.task.rule if good else "unclassified", directed=p.task.rule if good else None))
    a = t.report(rows, rows)
    for r in t.RULES:
        assert a["primary"]["original"][r] == "not supported"
        assert a["primary"]["both"][r] == ("not supported" if r == "hold_keep" else "supported")
        labels = t.errors(dict(zip(t.RULES, (1, 2, 3, 4))), r)
        assert labels["both"] == t.RULES.index(r)+1
    assert t.errors(dict(zip(t.RULES, (1, 2, 3, 4))), "flush_keep") == dict(
        both=4, history_only=3, hit_only=2, neither=1)
    for z in a["results"]["both"].values():
        assert z["all_minus_omit"]["flush_keep"]["p_one_sided"] == 2**-24
        assert z["methods"]["hold_keep"]["seen"] == 576
        assert z["methods"]["all"]["four"] == 384
    with pytest.raises(ValueError):
        t.report(rows[:-1], rows)


def test_supplement_keeps_oracle_and_rejects_unexpected_diagnostics(tmp_path, monkeypatch):
    from experiments import exp7t_audit as audit
    from gatedrtl.util import RunResult

    task = exp7p.StallDetector("101", rule="hold_keep")
    job = task, task.example()
    with pytest.raises(ValueError, match="disagrees"):
        audit.streams.check(job, expected_stream=exp7p.expected_stream, simulate=lambda wd: "0")
    monkeypatch.setattr(audit, "run", lambda *a, **kw: RunResult(1, "other error", 0., 0., False))
    with pytest.raises(ValueError, match="diagnostic"):
        audit.simulate_late(tmp_path)
    monkeypatch.setattr(audit, "LATE", Candidate.from_text(job[1]).rtl_hash)
    with pytest.raises(ValueError, match="unexpected use"):
        audit.check(job)
