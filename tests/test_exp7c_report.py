import pytest

from experiments.exp7c_report import PROBES, paired_counts


def test_paired_counts_alternating_order():
    rows, checks = [], []
    for draw, arms in enumerate([("skeleton", "timing"), ("timing", "skeleton")]):
        for arm in arms:
            reached = not (draw and arm == "timing")
            row = dict(key="task", draw=draw, arm=arm, status="FAIL" if reached else "NO_CODE")
            rows.append(row)
            flags = {k: k == "exact" or (k == "last_bit" and arm == "timing") for k in PROBES}
            checks.append(dict(row, **flags) if reached else row)
    table = paired_counts(rows, checks)
    assert table["decisive"] == table["exact"] == {"both": 1, "skeleton": 1}
    assert table["last_bit"] == {"timing": 1, "neither": 1}
    assert table["all_vectors"] == {"neither": 2}
    with pytest.raises(ValueError, match="misaligned"):
        paired_counts(rows, checks[::-1])
    checks[0]["all_vectors"] = True
    with pytest.raises(ValueError, match="inconsistent"):
        paired_counts(rows, checks)


def test_aggregate_output_excludes_response_and_detects_changed_report(tmp_path):
    import json

    from experiments.exp7c import analyze, diagnostics, schedule
    from experiments.exp7c_report import report

    rows = [dict(m, status="NO_CODE", reward=0, finish="stop", prompt_tokens=300, tokens=1,
                 text="example_response") for _, m in schedule()]
    checks = [{k: r[k] for k in ("key", "arm", "draw", "status")} for r in rows]
    for name, records in (("draws", rows), ("checks", checks)):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    result = dict(analyze(rows), diagnostics=diagnostics(rows, checks), recovered=[])
    path = tmp_path / "report.json"
    path.write_text(json.dumps(result))
    published = report(tmp_path, True)
    assert published["paired_counts"]["decisive"] == {"neither": 768}
    assert "example_response" not in json.dumps(published)
    result["paired"]["proof_delta"] = .5
    path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="analysis changed"):
        report(tmp_path)


@pytest.mark.eda
def test_context_checks_distinguish_history_width():
    from experiments.exp7c_report import context_checks
    from gatedrtl.fsm import Detector

    task = Detector("101", True)
    assert all(context_checks(task, task.example()).values())
    wide = task.example().replace("[2:0] history", "[3:0] history").replace("3'b101", "4'b0101")
    assert context_checks(task, wide) == dict(target=True, after_zero=True, after_one=False, drop_first=True)
