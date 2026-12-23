from collections import Counter, defaultdict

import pytest

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k, exp7l, exp7m, exp7n as n
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector, messages, orbit
from gatedrtl.rl.fsm import score


def test_pairing_and_task_binding():
    assert n.fingerprint() == "854bde4b58f5a4a5ec882c088341fde27fc81824b077e9018d755f6bfddbac5e"
    assert n.CHECKPOINTS == exp7m.CHECKPOINTS
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks(), exp7m.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    strata = Counter()
    for p in n.patterns():
        w = p.task.pattern
        assert orbit(w) not in used
        used.add(orbit(w))
        strata[len(w), w[0], exp7d.overlap(w)] += 1
    assert strata == {(size, b, v): 6 for size in (12, 14) for b in "01" for v in (True, False)}
    for p in n.problems():
        w = p.task.pattern
        c = "valid" if p.task.enabled else "plain"
        chat, prefix = n.prompt_parts(p, dict(condition=c))
        assert not prefix and chat[0]["content"] == messages(p.task)[0]["content"].replace(
            w, f"the {len(w)}-bit pattern {w}")
        assert n.prompt_size(p, c) == len(w)+202+25*p.task.enabled
        with pytest.raises(ValueError):
            n.prompt_parts(p, dict(condition="plain" if p.task.enabled else "valid"))
    groups = defaultdict(set)
    order = Counter()
    plan = list(n.schedule())
    assert len(plan) == 6912
    for i, (p, m) in enumerate(plan):
        assert p.key == m["key"] and p.cell == m["cell"] and p.task.enabled == (m["condition"] == "valid")
        groups[p.task.pattern, m["draw"], m["sample_seed"]].add((m["arm"], m["condition"]))
        if i % 64 == 0:
            order[m["arm"], p.split, m["condition"]] += 1
    assert len(groups) == 384 and all(len(v) == 18 for v in groups.values())
    assert len(order) == 36 and set(order.values()) == {3}


def test_paired_analysis_requires_both_lengths_and_intact_probes():
    rows = []
    for p, m in n.schedule():
        r = dict(m, text="", tokens=1, finish="stop", prompt_tokens=n.prompt_size(p, m["condition"]),
                 status="NO_CODE", reward=0)
        if not p.task.enabled or m["arm"].startswith("sft") or (
                m["arm"].startswith("grpo") and p.split == "interpolation"):
            rtl = p.task.example()
            r.update(status="PROVEN", reward=1, text=rtl, rtl_hash=Candidate.from_text(rtl).rtl_hash,
                     all_vectors=True, context={"exact": True}, transitions=dict.fromkeys(n.PROBES, True))
        rows.append(r)
    report = n.report(rows, rows)
    assert report["primary"] == {"grpo_minus_frozen": "not supported", "sft_minus_frozen": "supported"}
    assert report["reliability"] == {"grpo": "missed", "sft": "met", "frozen": "missed"}
    a = report["by_input"]["valid"]["extrapolation"]["methods"]
    assert a["sft"]["paired"] == {"both": 576} and a["grpo"]["paired"] == {"plain_only": 576}
    assert a["sft"]["history_width"] == {"same": 576}
    with pytest.raises(ValueError):
        n.report(rows[:-1], rows[:-1])
    with pytest.raises(ValueError):
        n.report(rows, rows[::-1])
    next(r for r in rows if r["condition"] == "valid" and r["reward"])["transitions"]["hold"] = False
    with pytest.raises(ValueError, match="contradicts"):
        n.report(rows, rows)


@pytest.mark.eda
@pytest.mark.parametrize("bits", [12, 14])
def test_valid_controls_and_mutants(bits):
    p = next(p for p in n.problems() if p.task.enabled and len(p.task.pattern) == bits)
    task = p.task
    rtl = task.example()
    assert score(task, rtl)["status"] == "PROVEN"
    assert all(n.transition_checks(task, rtl).values())
    words = 2**(bits+1)
    assert n.exp7e_crosscheck.check((task, rtl)) == (words, words*(bits+4))
    for probe, bad in [
        ("hold", rtl.replace("else if (!valid) hit <= 0;", "")),
        ("suppress", rtl.replace("if (!valid) hit <= 0;", "if (!valid) hit <= hit;")),
        ("reset_invalid", rtl.replace("if (rst)", "if (rst && valid)")),
    ]:
        assert score(task, bad)["status"] == "FAIL"
        checks = n.transition_checks(task, bad)
        assert checks["continuous"] and not checks[probe]
    with pytest.raises(ValueError, match="disagrees"):
        n.exp7e_crosscheck.check((task, rtl.replace("else if (!valid) hit <= 0;", "")))
