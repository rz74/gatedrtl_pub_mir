from experiments.exp7f_diagnostics import classify
from gatedrtl.fsm import Detector


def test_distinguishes_width_from_digits():
    task = Detector("001001000111")
    other = Detector("1"*13).example()
    assert classify(task, task.example().replace(" ", "")) == "exact"
    assert classify(task, other) == "wrong_width_and_digits"
    assert classify(task, task.example().replace(task.pattern, "1"*12)) == "wrong_digits"
    assert classify(task, other.replace("1"*13, task.pattern)) == "copied_digits_in_13_bit_template"
    assert classify(task, task.example().replace("filled", "count")) == "other"


def test_solved_counts_preserve_seed_groups():
    from experiments.exp7f import schedule
    from experiments.exp7f_diagnostics import diagnostics
    from gatedrtl.candidate import Candidate

    rows = []
    first = next(schedule())[0]
    for p, m in schedule():
        row = dict(m, status="NO_CODE", reward=0)
        if p == first and m["arm"].startswith("diverse") and m["draw"] == 0:
            text = p.task.example()
            row.update(status="PROVEN", reward=1, text=text, rtl_hash=Candidate.from_text(text).rtl_hash)
        rows.append(row)
    out = diagnostics(rows)
    assert out["patterns_solved"]["interpolation"]["diverse"] == {"any_seed": 1, "all_seeds": 1}
    assert out["proofs_by_first_bit"]["diverse_3"]["plain_12"] == {first.task.pattern[0]: 1}
    assert out["templates"]["diverse_2"]["plain_12"] == {"exact": 1, "no_code": 255}
