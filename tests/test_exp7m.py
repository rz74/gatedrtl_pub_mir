from collections import Counter

import pytest

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k, exp7l, exp7m as study
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import messages, orbit


def test_frozen_variants_and_checkpoints():
    assert study.fingerprint() == "36621b653f60d9e5c67524e8758e5aba64d420c25f9bd2b660a73716f2974e11"
    assert len(set(h[0] for h in study.CHECKPOINTS.values())) == 9
    for arm, (method, _) in study.ARMS.items():
        assert (study.CHECKPOINTS[arm] == exp7i.CHECKPOINTS[arm]) == (method == "frozen")
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks()):
        used.update(orbit(p.task.pattern) for p in group)
    counts = Counter()
    for p in study.problems():
        w = p.task.pattern
        assert orbit(w) not in used
        used.add(orbit(w))
        counts[len(w), w[0], exp7d.overlap(w)] += 1
        original = messages(p.task)[0]["content"]
        for c, replacement in zip(study.CONDITIONS, [f"{len(w)}'b{w}", f"{len(w)}'B{w}",
                                                      f"the {len(w)}-bit pattern {w}"], strict=True):
            chat, prefix = study.prompt_parts(p, dict(condition=c))
            assert not prefix and chat == [dict(role="user", content=original.replace(w, replacement))]
            assert chat[0]["content"].count(w) == 1
    assert counts == {(n, b, v): 6 for n in (12, 14) for b in "01" for v in (True, False)}


def test_transfer_claims_are_separate_and_require_both_lengths():
    plan = list(study.schedule())
    assert len(plan) == 10368 and len({m["sample_seed"] for p, m in plan}) == 384
    rows = []
    for p, m in plan:
        r = dict(m, text="", status="NO_CODE", tokens=0, reward=0, finish="stop",
                 prompt_tokens=study.prompt_size(p, m["condition"]))
        if m["draw"] == 0 and (m["arm"].startswith("sft") or (m["arm"].startswith("grpo")
                               and (m["condition"] != "english" or m["split"] == "interpolation"))):
            rtl = p.task.example()
            r.update(text=rtl, rtl_hash=Candidate.from_text(rtl).rtl_hash, status="PROVEN", reward=1,
                     context={"target": True}, all_vectors=True)
        rows.append(r)
    data = study.report(rows, rows)
    assert data["primary"] == {
        "uppercase": {"grpo_minus_frozen": "supported", "sft_minus_frozen": "supported"},
        "english": {"grpo_minus_frozen": "not supported", "sft_minus_frozen": "supported"}}
    for split in exp7h.HELD:
        assert "decision" not in data["by_input"]["literal"][split]["comparisons"]["grpo_minus_frozen"]
        assert "decision" not in data["by_input"]["english"][split]["comparisons"]["grpo_minus_sft"]
    with pytest.raises(ValueError):
        study.report(rows, rows[::-1])
