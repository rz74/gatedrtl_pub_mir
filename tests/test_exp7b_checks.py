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
