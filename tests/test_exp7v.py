from collections import Counter, defaultdict
from itertools import permutations, product

import pytest

from experiments import exp7r, exp7t, exp7v as v
from gatedrtl.candidate import Candidate


def test_exact_rotations_and_original_controls():
    assert v.fingerprint() == "9152a016534e27c7dad6751f628135102b06d248b1daac6bd97fd46090a71b21"
    assert set(v.ORDERS) == {"".join(x) for x in permutations("IHT")}
    def words(s):
        return sorted(s.replace(",", "").replace(".", "").split())

    for p in exp7t.problems():
        rule = p.task.rule
        base, _ = exp7r.prompt_parts(p, dict(condition="original"))
        old = exp7r.sentence(rule, "original")
        for order in v.ORDERS:
            sentence = v.sentence(rule, order)
            assert words(sentence) == words(old)
            prompt, prefix = v.prompt_parts(p, dict(condition=order))
            assert not prefix and prompt[0]["content"] == base[0]["content"].replace(old, sentence)
        assert v.sentence(rule, "HIT") == old
        assert v.sentence(rule, "TIH") == exp7r.sentence(rule, "reversed")
    with pytest.raises(ValueError):
        v.sentence("hold_keep", "HTT")


def test_balanced_blocks_and_sampling_seed_match():
    prior = {(m["arm"], m["key"], m["draw"]): m["sample_seed"] for _, m in exp7t.schedule()}
    positions = Counter()
    matched = defaultdict(set)
    for i, (p, m) in enumerate(v.schedule()):
        if i % 32 == 0:
            arm = m["arm"]
        method, seed = v.ARMS[arm]
        assert m["arm"] == arm == list(v.ARMS)[m["adapter_id"]-1]
        assert m["seed"] == seed and m["rule"] == p.task.rule and method in ("all", m["rule"])
        assert m["sample_seed"] == prior[arm, p.key, m["draw"]]
        positions[arm, p.split, m["rule"], m["condition"], i//16 % 6] += 1
        matched[p.key, seed, m["draw"]].add((method, m["condition"]))
    assert i+1 == 27648 and len(matched) == 2304 and all(len(s) == 12 for s in matched.values())
    assert len(positions) == 24*2*36 and set(positions.values()) == {16}


def test_signed_position_changes_and_decisions():
    def labels(values):
        return dict(zip(v.ORDERS, values, strict=True))

    first = labels(["correct", "correct", "history_only", "hit_only", "history_only", "hit_only"])
    last = labels(["history_only", "hit_only", "history_only", "hit_only", "correct", "correct"])
    assert v.contrasts(first) == dict(order=4, move_first=2, move_last=0)
    assert v.contrasts(last) == dict(order=4, move_first=0, move_last=2)
    data = dict.fromkeys(product(range(24), v.SEEDS, v.RULES, range(4)), first)
    result = v.summarize(data, False)
    assert result["order"]["change"] == 4/3 and result["order"]["p_two_sided"] == 2**-23
    assert result["move_first"]["decision"] == "positive"
    assert result["move_last"]["decision"] == "not supported"
    assert v.summarize(data, True)["order"]["decision"] == "inconclusive"
    data.pop(next(iter(data)))
    with pytest.raises(ValueError):
        v.summarize(data, False)


def test_end_to_end_actions_and_no_missing_draws():
    rows = []
    for p, m in v.schedule():
        good = m["condition"] == "HIT" or m["arm"].startswith("all_")
        rtl = p.task.example() if good else ""
        rows.append(dict(m, text=rtl, tokens=175, finish="stop", prompt_tokens=v.prompt_size(p, m["condition"]),
                         status="PROVEN" if good else "NO_CODE", reward=int(good), all_vectors=good,
                         context={"stall": good}, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                         behavior=p.task.rule if good else "unclassified", directed=p.task.rule if good else None))
    a = v.report(rows, rows)
    for z in a["results"].values():
        assert z["groups"]["control"]["correct_orders"] == {6: 1152}
        assert z["groups"]["omitted"]["correct_orders"] == {1: 1152}
        assert z["groups"]["omitted"]["orders"]["TIH"]["hold_keep"]["actions"] == {"unclassified": 288}
    assert set(a["primary"].values()) == {"not supported"}
    with pytest.raises(ValueError):
        v.report(rows[:-1], rows)
