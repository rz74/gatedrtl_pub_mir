import pytest

from experiments import exp7n, exp7n_diagnostics as audit
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector, Problem
from gatedrtl.rl.fsm import score


@pytest.mark.eda
def test_alternative_proofs_leave_original_failures_untouched():
    task = Detector("101101", True)
    p = Problem("test", "valid", task)
    branch = "else if (!valid) hit <= 0;"
    for replacement, expected in [
        ("", "every_edge"), ("else if (!valid) hit <= hit;", "retain_hit"),
        ("else if (!valid) begin history <= 0; hit <= 0; end", "other")
    ]:
        rtl = task.example().replace(branch, replacement)
        row = dict(text=rtl, **score(task, rtl))
        check = dict(transitions=exp7n.transition_checks(task, rtl))
        before = dict(row)
        assert audit.classify((row, check, p)) == expected
        assert row == before and row["reward"] == 0 and row["status"] == "FAIL"
        with pytest.raises(ValueError, match="changed"):
            audit.classify((dict(row, rtl_hash=Candidate.from_text("bad").rtl_hash), check, p))
        with pytest.raises(ValueError, match="failed gated"):
            audit.classify((dict(row, status="PROVEN"), check, p))


@pytest.mark.eda
def test_rollover_filter_catches_counter_that_only_looks_like_every_edge():
    task = Detector("100111001100", True)
    plain = task.example().replace("else if (!valid) hit <= 0;", "").replace("[3:0] filled", "[11:0] filled")
    assert audit.rollover_probe(task, plain)
    wraps = plain.replace("if (filled < 12) ", "")
    assert not audit.rollover_probe(task, wraps)
