import pytest

from experiments.exp7g import tasks
from experiments.exp7g_diagnostics import paired_counts, summarize
from gatedrtl.candidate import Candidate


def test_paired_counts_cluster_by_pattern():
    rows = [dict(arm=f"{method}_{seed}", split="primary", key=i, reward=reward)
            for i, pairs in enumerate([[(0, 1), (1, 0)], [(1, 0), (0, 0)], [(0, 1), (0, 1)]])
            for seed, pair in enumerate(pairs, 2)
            for method, reward in zip(("frozen", "grpo"), pair)]
    assert paired_counts(rows, "frozen", "grpo") == dict(improved=1, tied=1, worse=1)


def test_summary_group_counts():
    p = tasks()[1][0]
    text = p.task.example()
    rows = [(dict(key=p.key, seed=seed, reward=int(i < seed), status="PROVEN" if i < seed else "NO_CODE",
                  text=text, rtl_hash=Candidate.from_text(text).rtl_hash), p)
            for seed in (2, 3, 4) for i in range(8)]
    stats = summarize(rows)
    assert stats["mixed"] == stats["solved"] == stats["groups"] == 3
    assert stats["templates"] == {"exact": 9, "no_code": 15}
    with pytest.raises(ValueError):
        summarize(rows[:-1])


def test_fixed_width_probe_requires_the_whole_template():
    from experiments.exp7g_diagnostics import fixed_thirteen
    from gatedrtl.fsm import Detector

    p = Detector("0110100110101")
    other = Detector("010000000101")
    assert fixed_thirteen(p, p.example()) == 4
    wider = p.example().replace("[3:0] filled", "[6:0] filled")
    assert fixed_thirteen(p, wider) == 7
    assert fixed_thirteen(other, wider) is None
    assert fixed_thirteen(other, wider.replace(p.pattern, other.pattern)) == 7
    assert fixed_thirteen(other, other.example()) is None
    assert fixed_thirteen(p, wider.replace(">= 12", ">= 11")) is None
