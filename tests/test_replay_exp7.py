import pytest

from experiments import exp7, replay_exp7


def test_recovery_preserves_draw_and_checks_source(monkeypatch):
    problem, meta = next(exp7.schedule(None, "pilot", 0))
    original = dict(text="the original answer", tokens=16, finish="stop")
    row = dict(meta, **original, status="ERROR", reward=0, rtl_hash="hash")

    def verify(task, text):
        assert task == problem.task and text == original["text"]
        return dict(status="PROVEN", reward=1, rtl_hash="hash")

    monkeypatch.setattr(replay_exp7, "score", verify)
    new = replay_exp7.replay_one((row, (problem, meta)))
    assert new == dict(meta, **original, status="PROVEN", reward=1, rtl_hash="hash")
    assert row["status"] == "ERROR"
    with pytest.raises(ValueError, match="RTL changed"):
        replay_exp7.replay_one((dict(row, rtl_hash="other"), (problem, meta)))
    with pytest.raises(ValueError, match="metadata"):
        replay_exp7.replay_one((dict(row, draw=7), (problem, meta)))
