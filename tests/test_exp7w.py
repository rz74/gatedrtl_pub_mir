import json
from collections import Counter, defaultdict
from itertools import product

import pytest

from experiments import exp7d, exp7p, exp7q, exp7r, exp7s, exp7t, exp7w as w
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import orbit


def test_matched_examples_and_supervision():
    assert w.fingerprint() == "13b67f60ea192b92cd5ab8acabe84c1fc8f57c2a9bdcdde8d4090eb8e8e3be42"
    for method in exp7t.METHODS:
        first, second = [f"{c}_{method}" for c in w.CURRICULA]
        fixed, aug = [w.training(m) for m in (first, second)]
        assert len(fixed) == len(aug) == 192
        assert Counter(o for _, o in fixed) == {"HIT": 96, "TIH": 96}
        assert Counter(o for _, o in aug) == dict.fromkeys(w.ORDERS, 32)
        assert set(Counter((p.task.rule, o) for p, o in aug).values()) == ({8} if method == "all" else {10, 11})
        for (p, x), (q, y), (ref, _) in zip(fixed, aug, exp7t.training(method), strict=True):
            assert p == q == ref and p.task.rule != method
            assert x.replace("I", "") == y.replace("I", "")
        for m in (first, second):
            for (p, order), line in zip(w.training(m), w.demos(m).splitlines(), strict=True):
                row = json.loads(line)
                assert row["meta"] == dict(key=p.key, task="rule_mix")
                assert row["messages"][:-1] == w.prompt_parts(p, dict(condition=order))[0]
                assert row["messages"][-1]["content"] == f"```sv\n{p.task.example()}```"
    for o in w.ORDERS:
        words = [s for s, c in w.assignments().items() if c == o]
        assert len(words) == 8 and sum(x[0] == "1" for x in words) == 4
        assert sum(exp7d.overlap(x) for x in words) == 6
        assert sorted(Counter(map(len, words)).values()) == [2, 3, 3]


def test_fresh_targets_and_balanced_inference():
    used = exp7p.prior_orbits(exp7p.patterns()+exp7q.patterns()+exp7r.patterns()+exp7s.tasks()[1]+exp7t.patterns())
    strata = Counter()
    for p in w.patterns():
        word = p.task.pattern
        assert orbit(word) not in used
        used.add(orbit(word))
        strata[len(word), word[0], exp7d.overlap(word)] += 1
    assert len(strata) == 8 and set(strata.values()) == {6}
    matched, order, first = defaultdict(set), Counter(), Counter()
    for i, (p, meta) in enumerate(w.schedule()):
        if i % 32 == 0:
            arm = meta["arm"]
        assert arm == meta["arm"] == list(w.ARMS)[meta["adapter_id"]-1]
        method, seed = w.ARMS[arm]
        curriculum, fit = method.split("_", 1)
        assert seed == meta["seed"] and fit in (p.task.rule, "all")
        matched[p.key, seed, meta["draw"], meta["sample_seed"]].add((curriculum, fit, meta["condition"]))
        order[arm, p.split, p.task.rule, meta["condition"], i//16 % 6] += 1
        if i % 192 == 0:
            first[arm, p.split, p.task.rule] += 1
    assert i+1 == 55296 and len(matched) == 2304 and all(len(x) == 24 for x in matched.values())
    assert len(order) == 48*2*36 and set(order.values()) == {16}
    assert len(first) == 48*2 and set(first.values()) == {3}


def test_no_success_for_declining_seed_or_missing_order():
    keys = list(product(range(24), w.SEEDS, w.RULES, range(4)))
    good, bad = [dict.fromkeys(w.ORDERS, v) for v in ("correct", "unclassified")]
    fixed = {k: good if k[1] == 2 else bad for k in keys}
    aug = {k: bad if k[1] == 2 else good for k in keys}
    assert w.compare(fixed, aug, False)["all_six"]["decision"] == "missed"
    assert w.compare(fixed, aug, False)["original"]["decision"] == "missed"
    assert w.compare(fixed, aug, True)["original"]["decision"] == "inconclusive"
    aug[keys[0]] = {}
    with pytest.raises(ValueError, match="missing order"):
        w.compare(fixed, aug, False)


def test_full_report_keeps_omissions_and_control_separate():
    rows = []
    for p, m in w.schedule():
        good = m["condition"] == "HIT" or (m["arm"].startswith("balanced") and "_all_" not in m["arm"])
        rtl = p.task.example() if good else ""
        rows.append(dict(m, text=rtl, tokens=175, finish="stop", prompt_tokens=w.prompt_size(p, m["condition"]),
                         status="PROVEN" if good else "NO_CODE", reward=int(good), all_vectors=good,
                         context={"stall": good}, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                         behavior=p.task.rule if good else "unclassified", directed=p.task.rule if good else None))
    a = w.report(rows, rows)
    assert a["primary"]["omitted"] == dict(all_six="met", original="met")
    assert a["primary"]["control"] == dict(all_six="missed", original="met")
    for z in a["results"]["omitted"].values():
        assert z["arms"]["balanced"]["correct_orders"]["hold_clear"] == {6: 288}
        assert z["tests"]["all_six"]["p_one_sided"] == 2**-24
    with pytest.raises(ValueError):
        w.report(rows[1:], rows)
