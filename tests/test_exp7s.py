from collections import Counter, defaultdict
from types import SimpleNamespace

import pytest

from experiments import exp7d, exp7g, exp7o, exp7p, exp7q, exp7r, exp7s as s
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import messages, orbit
from gatedrtl.rl.fsm import reward_callback


def test_training_manifest_actions_and_evaluation_exclusion(tmp_path):
    assert s.fit_manifest() == "f191f5b7905d9db0a47e51e27ca7c2525b4b3b4c5b6c9305149eb8c98e0c977b"
    assert s.fingerprint() == "2a38dc5122133e3e725cd87262f9a434ee4a50cdf61954c2764c30aae81062c0"
    train, test = s.tasks()
    assert len(train) == len({p.key for p in train}) == 96
    assert len(test) == 192
    path = tmp_path/"demos.jsonl"
    exp7g.export(path, s.FIT)
    assert exp7g.sha(path) == s.FIT.demo_sha
    words = {p.task.pattern: p for p in exp7o.targets()}
    seen = defaultdict(set)
    strata = Counter()
    for p, row in zip(train, s.read(path), strict=True):
        t = p.task
        assert t.rule in exp7q.SEEN and t.rule != s.HELD
        canonical = exp7p.variant(words[t.pattern], t.rule)
        prompt, prefix = exp7r.prompt_parts(canonical, dict(condition=t.style))
        assert not prefix and prompt == row["messages"][:-1] == messages(t)
        assert t.reference() == canonical.task.reference()
        assert row["messages"][-1]["content"] == f"```sv\n{canonical.task.example()}```"
        seen[t.pattern, t.style].add(t.rule)
        strata[len(t.pattern), t.pattern[0], t.style, t.rule] += 1
    assert len(seen) == 32 and all(v == set(exp7q.SEEN) for v in seen.values())
    assert len(strata) == 48 and set(strata.values()) == {2}
    prior = exp7p.prior_orbits(exp7p.patterns()+exp7q.patterns()+exp7r.patterns())
    counts = Counter()
    for p in test[::4]:
        w = p.task.pattern
        assert orbit(w) not in prior
        prior.add(orbit(w))
        counts[len(w), w[0], exp7d.overlap(w)] += 1
    assert len(counts) == 8 and set(counts.values()) == {6}


def test_ordered_training_and_wrong_instruction_rejected(tmp_path):
    for seed in s.SEEDS:
        order = exp7g.ordered(seed, s.FIT)
        rows = [dict(key=p.key, step=j//2, reward=0, tokens=3, status="NO_CODE")
                for j, p in enumerate(order) for _ in range(s.GROUP)]
        assert exp7g.validate_scores(rows, seed, s.FIT)["mixed"] == 0
        with pytest.raises(ValueError):
            exp7g.validate_scores(rows[::-1], seed, s.FIT)
    p = next(p for p in order if p.task.style == "both")
    fn = reward_callback({p.key: p}, tmp_path/"scores.jsonl", 1)
    wrong = exp7p.StallDetector(p.task.pattern, rule=p.task.rule)
    with pytest.raises(ValueError, match="prompt/key mismatch"):
        fn([messages(wrong)], ["empty"], [p.key], [[1]], SimpleNamespace(global_step=0))


def test_decisions_separate_three_seen_from_withheld():
    rows, matched, first = [], defaultdict(set), Counter()
    arm = None
    for i, (p, m) in enumerate(s.schedule()):
        if i%32 == 0:
            arm = m["arm"]
            first[arm, p.split, m["rule"], m["condition"]] += 1
        assert m["arm"] == arm == list(s.ARMS)[m["adapter_id"]-1]
        assert m["rule"] == p.task.rule and p.key == m["key"]
        matched[p.task.pattern, m["sample_seed"], m["draw"]].add((arm, m["rule"], m["condition"]))
        good = m["condition"] == "both" and (arm.startswith("grpo") or
                                            (arm.startswith("sft") and m["rule"] != s.HELD))
        rtl = p.task.example() if good else ""
        rows.append(dict(m, text=rtl, tokens=175, finish="stop", prompt_tokens=s.prompt_size(p, m["condition"]),
                         status="PROVEN" if good else "NO_CODE", reward=int(good), all_vectors=good,
                         context={"stall": good}, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                         behavior=p.task.rule if good else "unclassified", directed=p.task.rule if good else None))
    assert len(rows) == 27648 and len(matched) == 384 and all(len(v) == 72 for v in matched.values())
    assert len(first) == 144 and set(first.values()) == {6}
    result = s.report(rows, rows)
    assert result["primary"]["sft_minus_frozen"] == dict(seen="supported", held="not supported")
    assert result["primary"]["grpo_minus_sft"] == dict(seen="not supported", held="supported")
    assert result["primary"]["grpo_minus_frozen"] == dict(seen="supported", held="supported")
    for d in result["results"]["both"].values():
        assert d["methods"]["grpo"]["four"] == 576
        assert d["comparisons"]["grpo_minus_sft"]["held"]["p_one_sided"] == 2**-24
    for d in result["results"]["original"].values():
        assert "decision" not in d["comparisons"]["grpo_minus_frozen"]["held"]
