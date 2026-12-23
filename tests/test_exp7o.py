import hashlib
import json
from collections import Counter, defaultdict

import pytest

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k, exp7l, exp7m, exp7n, exp7o as o
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import orbit


def test_training_slots_fresh_tasks_and_manifest():
    assert o.fingerprint() == "83718751f554c669ebfe682bc901854e8b44c2441a26168886381211047a93a2"
    assert len({p.key for p in o.targets()}) == 48
    assert {p.key for p in o.targets()} <= {p.key for p in exp7l.tasks()[0]}
    for method, sha in [('repeat', '6383a6778f3ac93ad9949797a3e44c3ca57280722711feacbb538c355349d962'),
                        ('paired', '6d8fd15974fc47eb1b0b4b572243b8caa06fa86d816141f539f4060cd886eb63')]:
        assert hashlib.sha256(o.demos(method).encode()).hexdigest() == sha
        assert len(o.training(method)) == 96
        for i, (p, r) in enumerate(zip(o.training(method), map(json.loads, o.demos(method).splitlines()), strict=True)):
            assert p.task.pattern == o.targets()[i//2].task.pattern
            assert p.task.enabled == (method == 'paired' and i%2 == 1)
            assert r["messages"][:-1] == exp7m.prompt_parts(p, dict(condition="english"))[0]
            assert r["messages"][-1]["content"] == f"```sv\n{p.task.example()}```"
    assert Counter(len(p.task.pattern) for p in o.targets()) == {10: 16, 11: 16, 13: 16}
    seen = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks(),
                  exp7m.problems(), exp7n.patterns()):
        seen.update(orbit(p.task.pattern) for p in group)
    strata = Counter()
    for p in o.patterns():
        word = p.task.pattern
        assert orbit(word) not in seen
        seen.add(orbit(word))
        strata[len(word), word[0], exp7d.overlap(word)] += 1
    assert strata == {(n, b, v): 6 for n in (12, 14) for b in '01' for v in [True, False]}


def test_separate_transfer_and_retention_decisions():
    rows = []
    groups = defaultdict(set)
    first = Counter()
    for i, (p, m) in enumerate(o.schedule()):
        assert p.key == m["key"] and p.task.enabled == (m["condition"] == "valid")
        assert m["adapter_id"] == list(o.ARMS).index(m["arm"])+1
        groups[p.task.pattern, m["draw"], m["sample_seed"]].add((m["arm"], m["condition"]))
        if i%64 == 0:
            first[m["arm"], p.split, m["condition"]] += 1
        r = dict(m, status="NO_CODE", text="", reward=0, tokens=5, finish="stop",
                 prompt_tokens=o.prompt_size(p, m["condition"]))
        if (not p.task.enabled or m["arm"].startswith("paired")) and not (
                m["arm"] == "paired_3" and not p.task.enabled and p.split == "interpolation" and m["draw"] == 0):
            rtl = p.task.example()
            r.update(text=rtl, rtl_hash=Candidate.from_text(rtl).rtl_hash, status="PROVEN", reward=1,
                     all_vectors=True, context={"target": True}, transitions=dict.fromkeys(exp7n.PROBES, True))
        rows.append(r)
    assert len(rows) == 6912 and len(groups) == 384 and all(len(v) == 18 for v in groups.values())
    assert len(first) == 36 and set(first.values()) == {3}
    data = o.report(rows, rows)
    assert data["primary"] == {"paired_minus_frozen": "supported", "paired_minus_repeat": "supported"}
    assert data["reliability"] == {"paired": "met", "repeat": "missed", "frozen": "missed"}
    assert data["retention"] == {"interpolation": "missed", "extrapolation": "met"}
    for r in rows:
        if r["arm"] == "frozen_2" and r["split"] == "extrapolation" and r["draw"] == 0:
            r.update(reward=0, status="TIMEOUT", text="module detector; endmodule",
                     rtl_hash=Candidate.from_text("module detector; endmodule").rtl_hash)
    data = o.report(rows, rows)
    assert data["primary"]["paired_minus_frozen"] == "inconclusive"
    assert data["retention"]["extrapolation"] == "inconclusive"
    with pytest.raises(ValueError):
        o.report(rows, rows[::-1])


def test_fit_control_cannot_switch_arms(tmp_path):
    config = dict(model=o.REVISION, seed=2, lr=2e-5, thinking=False, cpu=False, lora_r=16, epochs=1,
                  max_len=2048, grad_accum=2, adapter_only=True, limit=0, loss_chunk=0,
                  initial_adapter='starts/sft_2/adapter')
    (tmp_path/'args.json').write_text(json.dumps(config))
    (tmp_path/'summary.json').write_text(json.dumps(dict(examples=96, used=96, steps=48, tasks=['rule_mix'])))
    (tmp_path/'train_log.jsonl').write_text(''.join(json.dumps(dict(epoch=0, step=i, loss=.1))+'\n' for i in range(48)))
    (tmp_path/'demos.jsonl').write_text(o.demos('paired'))
    assert o.training_check(tmp_path, 'paired', 2)['mean_loss'] == pytest.approx(.1)
    for arm, seed in [('repeat', 2), ('paired', 3)]:
        with pytest.raises(ValueError):
            o.training_check(tmp_path, arm, seed)
