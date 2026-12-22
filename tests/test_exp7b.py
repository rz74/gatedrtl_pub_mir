import pytest

from experiments import exp7b as study
from gatedrtl.fsm import Detector, messages, orbit, suite


def test_fresh_pairs():
    assert study.fingerprint() == "04b34c63c802dd9c7416c0b7fedc80a53a3dae78234129d8b4a2408cc5855845"
    old = {orbit(r.task.pattern) for r in suite() if isinstance(r.task, Detector)}
    fresh = {orbit(r.task.pattern) for r in study.problems()}
    assert len(fresh) == 48 and old.isdisjoint(fresh)
    plan = list(study.schedule())
    assert len(plan) == 1536 and len({m["sample_seed"] for p, m in plan}) == 768
    for (p, a), (q, b) in zip(plan[::2], plan[1::2]):
        assert p == q and a["arm"] != b["arm"] and dict(a, arm=b["arm"]) == b
        plain = study.prompt(p, "control")
        assert plain == messages(p.task)
        assert study.prompt(p, "skeleton")[0]["content"].startswith(plain[0]["content"])
        assert p.task.pattern not in study.shell(p.task)


def test_analysis():
    assert study.sign_flip([1, 1, 0]) == .25
    assert study.sign_flip([0]*48) == 1
    rows = [dict(m, status="FAIL", reward=0, tokens=100, prompt_tokens=200, finish="stop")
            for p, m in study.schedule()]
    assert study.analyze(rows)["paired"]["decision"] == "not supported"
    for r in rows:
        if r["arm"] == "skeleton" and r["draw"] == 0:
            r.update(status="PROVEN", reward=1, rtl_hash="h")
    result = study.analyze(rows)
    assert result["paired"]["decision"] == "supported"
    assert result["paired"]["proof_delta"] == .125
    assert result["paired"]["p_one_sided"] == 2**-48
    assert result["skeleton"]["overall"]["mixed"] == 1
    for invalid in (rows[:-1], rows + rows[:1], [rows[1]] + rows[1:], [dict(rows[0], status="ERROR")] + rows[1:]):
        with pytest.raises(ValueError):
            study.analyze(invalid)


@pytest.mark.eda
@pytest.mark.parametrize("enabled", [True, False])
def test_supplied_shell_is_legal_but_incomplete(enabled):
    t = Detector("101", enabled)
    shell = study.shell(t)
    assert study.score(t, shell)["status"] == "FAIL"
    completed = (shell.replace("// Declare your state here.", "logic [1:0] q;")
                 .replace("// Reset your state here.", "q <= 0;")
                 .replace("// Update your state and hit here.", "q <= {q[0], din}; hit <= {q, din} == 3'b101;"))
    assert study.score(t, completed)["status"] == "PROVEN"
