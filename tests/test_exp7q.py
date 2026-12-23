import hashlib
import json
from collections import Counter, defaultdict

import pytest

from experiments import exp7d, exp7o, exp7p, exp7q as q
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import orbit


def test_held_rule_never_enters_training():
    assert q.fingerprint() == "caa5724ac253980a050245f8d67797d4311871629d3f5cf4bfeaef5d62dbd863"
    for method, sha in [("repeat", "9bb5562d4401f68d7f05a40449e56699241142e1a0a594d91870a5c37fc570bc"), ("three", "5e794ab752571bd862553889215f0f23e5da167c569cffc1a6071c3175dbff08")]:
        data = q.demos(method)
        assert hashlib.sha256(data.encode()).hexdigest() == sha
        assert len(q.training(method)) == 144
        for i, (p, r) in enumerate(zip(q.training(method), map(json.loads, data.splitlines()), strict=True)):
            word = exp7o.targets()[i//3].task.pattern
            held = exp7p.StallDetector(word, rule=q.HELD)
            assert p.task.pattern == word
            assert p.task.rule == ("hold_clear" if method == "repeat" else q.SEEN[i%3])
            assert p.task.rule != q.HELD and held.behavior() not in r["messages"][0]["content"]
            assert r["messages"][:-1] == q.prompt_parts(p, dict(condition=p.task.rule))[0]
            assert r["messages"][-1]["content"] == f"```sv\n{p.task.example()}```"
            assert held.example() not in r["messages"][-1]["content"]


def test_new_targets_and_matched_blocks():
    seen = {orbit(p.task.pattern) for p in exp7p.patterns()+exp7o.targets()}
    strata = Counter()
    for p in q.patterns():
        word = p.task.pattern
        assert orbit(word) not in seen
        seen.add(orbit(word))
        strata[len(word), word[0], exp7d.overlap(word)] += 1
    assert len(strata) == 8 and set(strata.values()) == {6}
    groups = defaultdict(set)
    plan = list(q.schedule())
    assert len(plan) == 13824
    for i, (p, m) in enumerate(plan):
        assert m["arm"] == plan[i//32*32][1]["arm"]
        assert list(q.ARMS)[m["adapter_id"]-1] == m["arm"]
        groups[p.task.pattern, m["sample_seed"], m["draw"]].add((m["arm"], p.task.rule))
    assert len(groups) == 384 and all(len(v) == 36 for v in groups.values())


def test_joint_criterion_requires_more_than_the_held_behavior():
    rows = []
    for p, m in q.schedule():
        good = p.task.rule != q.HELD or m["arm"].startswith("three")
        rtl = p.task.example() if good else ""
        r = dict(m, text=rtl, tokens=180, finish="stop", prompt_tokens=q.prompt_size(p, m["condition"]),
                 status="PROVEN" if good else "NO_CODE", reward=int(good), all_vectors=good,
                 context={"stall": good}, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                 behavior=p.task.rule if good else "unclassified", directed=p.task.rule if good else None)
        rows.append(r)
    result = q.report(rows, rows)
    assert result["primary"] == "met"
    for v in result["splits"].values():
        assert v["joint"]["three"]["all_four"] == 576
        assert v["conditions"][q.HELD]["three_minus"]["repeat"]["p_one_sided"] == 2**-24
    for r in rows:
        if r["arm"].startswith("three") and r["condition"] == "hold_keep":
            r.update(text="", reward=0, status="NO_CODE", behavior="unclassified", directed=None)
    assert q.report(rows, rows)["primary"] == "missed"
    for r in rows:
        if r["arm"] == "repeat_2" and r["condition"] == q.HELD and r["draw"] == 0:
            rtl = "module detector; endmodule"
            r.update(text=rtl, status="TIMEOUT", rtl_hash=Candidate.from_text(rtl).rtl_hash)
    assert q.report(rows, rows)["primary"] == "inconclusive"
    with pytest.raises(ValueError):
        q.report(rows[:-1], rows)


def test_fit_requires_paired_start_and_exact_examples(tmp_path):
    args = dict(model=q.REVISION, seed=2, lr=2e-5, thinking=False, cpu=False, lora_r=16, epochs=1,
                max_len=2048, grad_accum=2, adapter_only=True, limit=0, loss_chunk=0,
                initial_adapter='starts/paired_2/adapter')
    (tmp_path/'args.json').write_text(json.dumps(args))
    (tmp_path/'summary.json').write_text(json.dumps(dict(examples=144, used=144, steps=72, tasks=['rule_mix'])))
    (tmp_path/'train_log.jsonl').write_text(''.join(json.dumps(dict(epoch=0, step=i, loss=.1))+'\n' for i in range(72)))
    (tmp_path/'demos.jsonl').write_text(q.demos("three"))
    assert exp7o.training_check(tmp_path, "three", 2, plan=q.PLAN)["mean_loss"] == pytest.approx(.1)
    with pytest.raises(ValueError):
        exp7o.training_check(tmp_path, "repeat", 2, plan=q.PLAN)
    args.update(initial_adapter="starts/sft_2/adapter")
    (tmp_path/'args.json').write_text(json.dumps(args))
    with pytest.raises(ValueError):
        exp7o.training_check(tmp_path, "three", 2, plan=q.PLAN)


def test_conversion_error_needs_both_witnesses_and_cannot_score():
    row = dict(detail=q.exp7b_recover.ERROR, rtl_hash="example", reward=0)
    witness = dict(started=[0, 1], actual=[0, 0], expected=[0, 1])
    retry = dict(cex=witness, bmc_cex=witness, status="FAIL", rtl_hash="example", reward=0)
    check = dict(behavior="unclassified", shiftx=retry)
    assert q.diagnosed(row, check)
    assert not q.diagnosed(row, dict(check, shiftx={}))
    assert not q.diagnosed(dict(row, reward=1), check)
    assert not q.diagnosed(dict(row, rtl_hash="other"), check)
    assert not q.diagnosed(row, dict(check, behavior="flush_keep"))
    for key in ("cex", "bmc_cex"):
        altered = {**retry, key: dict(witness, started=[0, 0])}
        assert not q.diagnosed(row, dict(check, shiftx=altered))
