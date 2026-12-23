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


@pytest.mark.eda
def test_wrapping_counter_replay_preserves_archived_inputs_and_outputs(tmp_path):
    from experiments.exp7b_checks import _replay_prefix, first_mismatch
    from gatedrtl.fsm import Detector
    from gatedrtl.tiers import formal_fsm as gate

    task = Detector("101011100011")
    rtl = task.example().replace("[3:0] filled", "[4:0] filled").replace("if (filled < 12) ", "")
    assert gate._check(task, rtl, tmp_path, None, 10) == ("FAIL", "abc pdr")
    # Reset, 21 zeros, then the pattern. The last two bits are outside
    # the saved prefix. The counter wraps just before the final bit.
    data = "0"*22 + task.pattern[:-2]
    prefix = dict(clk=[1, 0]*32, rst=[0]*64, reset=[1]*2 + [0]*62, started=[0]*2 + [1]*62,
                  actual=[0]*64, expected=[0]*64, din=[int(b) for b in data for _ in range(2)])
    full = _replay_prefix(tmp_path, task, prefix, (72, "miss"))
    assert first_mismatch(full) == (68, "miss")
    assert all(full[k][:64] == v for k, v in prefix.items())
    with pytest.raises(ValueError, match="cannot confirm"):
        _replay_prefix(tmp_path, task, dict(prefix, actual=[1]*64), (72, "miss"))
    with pytest.raises(ValueError, match="no failing continuation"):
        _replay_prefix(tmp_path, task, dict(prefix, din=[0]*64), (68, "miss"))
