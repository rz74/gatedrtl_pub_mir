import pytest

from experiments.exp7e_diagnostics import template_class
from gatedrtl.fsm import Detector


def test_literal_classes_do_not_repair_anything():
    task = Detector("1001100010")
    rtl = task.example()
    words = {"1001100011"}
    assert template_class(task, rtl, words) == "exact"
    for replacement, label in [
        ("1001100011", "different_training_word"),
        ("100110001", "wrong_digit_count"),
        ("0001100010", "different_other_word"),
    ]:
        assert template_class(task, rtl.replace(task.pattern, replacement), words) == label
    assert template_class(task, rtl.replace("history", "bits"), words) == "other"


def test_word_copied_into_wrong_width():
    from experiments.exp7e_diagnostics import width_class

    task = Detector("0100110100")
    other = Detector("00100110100").example().replace("'b0", "'b")
    assert width_class(task, other) == "correct_digits_wrong_training_template_width"
    assert width_class(task, task.example()) == "correct_digits_and_width"
    assert width_class(task, task.example().replace("0100110100", "0100110101")) == "different_digits"
    assert width_class(task, "// == 10'b0100110100") == "no_unique_binary_equality"


@pytest.mark.eda
def test_narrow_history_with_wide_comparison():
    from experiments.exp7e_crosscheck import check
    task = Detector("101010")
    text = task.example().replace("[5:0] history", "[4:0] history").replace("6'b101010", "10'b101010")
    assert check((task, text)) == (128, 1024)
