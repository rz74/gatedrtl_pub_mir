from experiments import exp7p, exp7q, exp7q_diagnostics as diag


def test_composition_match_requires_both_actions():
    task = exp7p.StallDetector("1011", rule=exp7q.HELD)
    source = task.example()
    assert diag.matches(task, f"```sv\n{source}\n```")
    assert diag.matches(task, source.replace("  ", " "))
    assert not diag.matches(task, source.replace("filled", "counter"))
    assert diag.held_form(task, source) == "explicit"
    assert diag.held_form(task, source.replace("hit <= hit;", "")) == "implicit"
    assert diag.held_form(task, source.replace("hit <= hit;", "hit <= 0;")) == "other"
    for rule in exp7q.SEEN:
        assert not diag.matches(task, exp7p.StallDetector(task.pattern, rule=rule).example())
