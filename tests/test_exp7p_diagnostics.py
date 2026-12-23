import pytest

from experiments import exp7p as study
from experiments import exp7p_diagnostics as diag
from gatedrtl.fsm import Detector


def test_four_sources_require_the_same_template_and_exact_output_edit():
    word = "101"
    template = Detector(word, enabled=True).example()
    cases = []
    for rule in study.RULES:
        rtl = template if rule.endswith("clear") else template.replace("!valid) hit <= 0", "!valid) hit <= hit")
        label = "hold_" + rule.split("_")[1]
        row = dict(text=rtl, condition=rule, seed=2, draw=0, status="PROVEN" if rule == label else "FAIL")
        cases.append((word, row, dict(behavior=label)))
    assert diag.counts(cases)["output_edit_only"] == 1
    with pytest.raises(ValueError, match="incomplete"):
        diag.counts(cases[1:])
    cases[-1][2]["behavior"] = "flush_keep"
    with pytest.raises(ValueError, match="confirming proof"):
        diag.counts(cases)
    cases[-1][1].update(text=study.StallDetector(word, rule="flush_keep").example(), status="PROVEN")
    assert diag.counts(cases)["output_edit_only"] == 0
    assert diag.match(word, template.replace("filled", "count")) is None
