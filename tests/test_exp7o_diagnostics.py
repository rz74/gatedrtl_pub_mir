import pytest

from experiments.exp7o_diagnostics import match
from gatedrtl.fsm import Detector


@pytest.mark.parametrize("enabled", [True, False])
def test_supervised_template_is_specific_to_rule_and_word(enabled):
    task = Detector("001101001011", enabled)
    rtl = task.example()
    assert match(task, rtl.replace("  ", " ")) == "exact"
    assert match(task, rtl.replace("[3:0] filled", "[7:0] filled")) == "counter_width_only"
    assert match(task, rtl.replace("filled < 12", "filled < 13")) == "other"
    assert match(Detector(task.pattern, not enabled), rtl) == "other"
    assert match(Detector("1" + task.pattern[1:], enabled), rtl) == "other"
