from collections import Counter, defaultdict

import pytest

from experiments import exp7d, exp7p, exp7q, exp7r as s
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import orbit


def test_fresh_words_and_exact_clauses():
    assert s.fingerprint() == "a59bf86ab064d07113ea29bfd25dc841545015ba3637d552c204f2f496e723d5"
    seen = exp7p.prior_orbits(exp7p.patterns()+exp7q.patterns())
    strata = Counter()
    for base in s.patterns():
        word = base.task.pattern
        assert orbit(word) not in seen
        seen.add(orbit(word))
        strata[len(word), word[0], exp7d.overlap(word)] += 1
    assert strata == {(n, bit, overlap): 1 if n == 13 else 6
                      for n in (12, 13, 14) for bit in "01" for overlap in (False, True)}
    for p in s.problems():
        rule = p.task.rule
        original, _ = exp7q.prompt_parts(p, dict(condition=rule))
        expected = original[0]["content"].replace(s.sentence(rule, "original"), "<stall>")
        assert expected.count("<stall>") == 1
        for c in s.STYLES:
            chat, prefix = s.prompt_parts(p, dict(condition=c))
            text = chat[0]["content"]
            assert not prefix and text.replace(s.sentence(rule, c), "<stall>") == expected
            assert (chat == original) == (c == "original")
            clause = s.sentence(rule, c)
            if c in ("paraphrase", "both"):
                history = "forget all earlier samples" if rule.startswith("flush") else "preserve all earlier samples"
                hit = "drive hit low" if rule.endswith("clear") else "retain the previous value of hit"
            else:
                history = "discard all history" if rule.startswith("flush") else "hold history"
                hit = "set hit=0" if rule.endswith("clear") else "keep hit unchanged"
            assert clause.count("ignore din") == 1
            assert (clause.index(history) < clause.index(hit)) == (c in ("original", "paraphrase"))


def test_matched_layout_and_identity():
    groups = defaultdict(set)
    first = Counter()
    refs = defaultdict(set)
    plan = list(s.schedule())
    assert len(plan) == 19968
    for i, (p, m) in enumerate(plan):
        assert p.key == m["key"] and p.task.rule == m["rule"]
        assert m["arm"] == plan[i//32*32][1]["arm"] == list(s.ARMS)[m["adapter_id"]-1]
        groups[p.task.pattern, m["draw"], m["sample_seed"]].add((m["arm"], m["rule"], m["condition"]))
        if i%s.GROUP == 0:
            refs[p.key].add(p.task.reference())
        if i%16 == 0 and p.split != "development":
            first[m["arm"], p.split, p.task.rule, m["condition"], i//16%4] += 1
    assert len(refs) == 208 and all(len(g) == 1 for g in refs.values())
    assert len(groups) == 416 and all(len(g) == 48 for g in groups.values())
    assert len(first) == 384 and set(first.values()) == {3}


def test_paired_decline_and_separate_development():
    rows = []
    for p, m in s.schedule():
        good = p.split != "development" and (m["condition"] != "both" or p.task.rule != s.HELD)
        rtl = p.task.example() if good else ""
        rows.append(dict(m, text=rtl, tokens=180, finish="stop", prompt_tokens=s.prompt_size(p, m["condition"]),
                         status="PROVEN" if good else "NO_CODE", reward=int(good), all_vectors=good,
                         context={"stall": good}, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                         behavior=p.task.rule if good else "unclassified", directed=p.task.rule if good else None))
    data = s.report(rows, rows)
    assert data["primary"] == "missed"
    assert not data["splits"]["development"]["screen"]["feasible"]
    assert data["losses"] == dict(both="supported", paraphrase="not supported", reversed="not supported")
    for split in s.exp7h.HELD:
        assert data["splits"][split]["effects"]["interaction"] == -1
        z = data["splits"][split]["styles"]
        assert z["both"]["vs_original"]["p_loss"] == 2**-24
        assert z["both"]["vs_original"]["transitions"] == {"correct_to_wrong": 576}
        assert z["reversed"]["all_four"] == 576
    for r, (p, m) in zip(rows, s.schedule(), strict=True):
        if p.split != "development" and not r["reward"]:
            rtl = p.task.example()
            r.update(text=rtl, rtl_hash=Candidate.from_text(rtl).rtl_hash, status="PROVEN", reward=1,
                     all_vectors=True, context={"stall": True}, behavior=s.HELD, directed=s.HELD)
    assert s.report(rows, rows)["primary"] == "met"
    with pytest.raises(ValueError):
        s.report(rows, rows[::-1])


@pytest.mark.eda
def test_conversion_diagnosis_never_awards_credit():
    from gatedrtl.fsm import Detector

    p, meta = next((p, m) for p, m in s.schedule() if p.task.rule == s.HELD)
    # Unfilled bits stay zero. A guarded variable select implements clear on a stall.
    rtl = Detector(p.task.pattern, enabled=True).example().replace(
        "if (!valid) hit <= 0;", "if (!valid) hit <= (filled < 12) ? history[filled] : 0;")
    row = dict(meta, text=rtl, tokens=175, finish="stop", **exp7p.score(p.task, rtl))
    assert row["status"] == "ERROR" and s.exp7b_recover.ERROR in row["detail"]
    result, check = s.check_one((row, (p, meta)))
    assert result == row and result["reward"] == 0 and check["behavior"] == "unclassified"
    assert check["supplementary_rule"] == "hold_clear" and exp7q.diagnosed(row, check)
    with pytest.raises(ValueError, match="unresolved alternative"):
        s.confirm_alternative(p.task, rtl)
