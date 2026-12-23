import pytest

from experiments import exp7i, exp7i_diagnostics as audit


@pytest.mark.parametrize("literal, label", [
    ("4'b0110", "exact"), ("3'b0110", "exact"), ("4'B1110", "flipped_first"),
    ("4'b10110", "prepended_one"), ("3'b110", "dropped_first"), ("4'b0001", "other"),
    ("4'b01102", "unmatched"), ("4'b01x0", "unmatched"), ("4'b0110 | 1'b1", "unmatched"),
])
def test_literal_diagnostics(literal, label):
    assert audit.digits("0110", f"/* 4'b0011 */ x == {literal} // 4'b1010") == label


def test_width_and_template_counts_do_not_grant_credit(monkeypatch):
    p = exp7i.problems()[0]
    rtl = p.task.example()
    rows = [dict(arm="grpo_2", condition="prefix", text=text, status=status, reward=int(status == "PROVEN"))
            for text, status in [(rtl, "PROVEN"), (rtl.replace("[3:0] filled", "[4:0] filled"), "PROVEN"),
                                 (rtl, "FAIL"), ("", "NO_CODE")]]
    monkeypatch.setattr(exp7i, "schedule", lambda: iter([(p, {})]*len(rows)))
    stats = audit.summarize(rows)["grpo"][12]["prefix"][p.task.pattern[0]]
    assert stats["digits"] == {"exact": 3, "no_code": 1}
    assert stats["history"] == {"12": 3, "no_code": 1}
    assert stats["totals"] == dict(draws=4, proven=2, exact_template_proofs=1, flexible_counter_proofs=2)


def test_study_specific_adapter_mapping(monkeypatch):
    from experiments import exp7l
    p = exp7l.tasks()[1][0]
    monkeypatch.setattr(exp7l, "schedule", lambda: iter([(p, {})]))
    row = dict(arm="plain_sft_2", condition="literal", text=p.task.example(), status="PROVEN", reward=1)
    stats = audit.summarize([row], exp7l)["plain_sft"][12]["literal"][p.task.pattern[0]]
    assert stats["totals"]["proven"] == 1
