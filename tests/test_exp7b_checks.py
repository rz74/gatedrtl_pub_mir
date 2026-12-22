import pytest

from experiments.exp7b import problems, shell
from experiments.exp7b_checks import simulate
from experiments.fsm_audit import mutants


@pytest.mark.eda
@pytest.mark.parametrize("enabled", [True, False])
def test_transition_probes(enabled):
    problem = next(p for p in problems() if p.task.enabled == enabled and "no_overlap" in dict(mutants(p.task)))
    t = problem.task
    assert simulate(problem, t.example()) == dict(exact=True, neighbors=True, all_vectors=True,
                                                 any_high=True, unknown=False)
    assert not simulate(problem, shell(t))["any_high"]
    bad = dict(mutants(t))
    assert not simulate(problem, bad["late"])["exact"]
    overlap = simulate(problem, bad["no_overlap"])
    assert overlap["neighbors"] and not overlap["all_vectors"]
    if enabled:
        assert not simulate(problem, bad["ignore_valid"])["all_vectors"]


@pytest.mark.eda
def test_counterexample_replay():
    from experiments.exp7b import schedule
    from experiments.exp7b_checks import verify
    from gatedrtl.rl.fsm import score

    problem, meta = next(schedule())
    text = shell(problem.task)
    row = dict(meta, text=text, tokens=90, finish="stop", **score(problem.task, text))
    report = verify((row, (problem, meta)))
    assert report["witness"] == "miss" and not report["exact"]
    with pytest.raises(ValueError, match="verdict changed"):
        verify((dict(row, status="PROVEN"), (problem, meta)))


@pytest.mark.eda
def test_selectivity():
    from experiments.exp7b_words import selectivity
    from gatedrtl.fsm import Detector

    t = Detector("101", True)
    assert selectivity(t, t.example()) == dict(width=3, words=8, exact_pulses=1, flipped_last=False)
    prefix = t.example().replace("(((history << 1) | din) == 3'b101)", "(history == 3'b010)")
    assert selectivity(t, prefix) == dict(width=3, words=8, exact_pulses=2, flipped_last=True)


@pytest.mark.eda
def test_late_witness_is_recovered_without_changing_reward():
    from experiments.exp7b_checks import first_mismatch, probe
    from gatedrtl.fsm import Detector, Problem
    from gatedrtl.rl.fsm import score

    task = Detector("101")
    problem = Problem("test", "long", task)
    # A late stuck-high fault. The design is correct for the first 40 active edges.
    text = task.example().replace("  always_ff", "  logic [5:0] age;\n  always_ff")
    text = text.replace("if (rst) begin", "if (rst) begin age <= 0;")
    text = text.replace("history <= (", "age <= age + 1; history <= (")
    text = text.replace("hit <= (filled", "hit <= (age == 40) || (filled")
    row = dict(arm="test", key=problem.key, draw=0, text=text, **score(task, text))
    assert row["status"] == "FAIL" and first_mismatch(row["cex"]) is None
    result = probe(row, problem, last_bit=True)
    assert result["witness"] == "false_hit" and first_mismatch(result["extended_cex"])[0] >= 64
    assert row["reward"] == 0 and "extended_cex" not in row
    with pytest.raises(ValueError, match="changed RTL"):
        probe(dict(row, text=task.example()), problem)
