from collections import Counter

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j as study
from gatedrtl.fsm import messages, orbit


def test_fresh_balanced_prefixes():
    assert study.fingerprint() == "224859de9bf76f3b6480a89ae2491d685d912062431d5d5af6203f11b3865984"
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(), exp7i.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    counts = Counter()
    for p in study.problems():
        word = p.task.pattern
        assert orbit(word) not in used
        used.add(orbit(word))
        counts[len(word), word[0], exp7d.overlap(word)] += 1
        plain_size = exp7i.prompt_size(p, "plain")
        full = exp7i.prompt_parts(p, {"condition": "prefix"})[1]
        for c, expected, extra in zip(study.CONDITIONS, (full.split("  logic")[0], full.split(" history;")[0], full),
                                      (17, 25, 27), strict=True):
            assert study.prompt_parts(p, dict(condition=c)) == (messages(p.task), expected)
            assert study.prompt_size(p, c) == plain_size + extra
    assert counts == {(n, b, overlap): 6 for n in (12, 14) for b in "01" for overlap in (True, False)}


def test_schedule_and_comparisons():
    plan = list(study.schedule())
    assert len(plan) == 10368 and len({m["sample_seed"] for p, m in plan}) == 384
    for i in range(0, len(plan), 864):
        block = plan[i:i+864]
        for j in range(32):
            matched = block[j::32]
            assert len({(p.key, m["draw"], m["sample_seed"]) for p, m in matched}) == 1
            assert {(m["arm"], m["condition"]) for p, m in matched} == {
                (a, c) for a in study.ARMS for c in study.CONDITIONS}
    rows = [dict(m, text=study.prompt_parts(p, m)[1], tokens=1, prompt_tokens=study.prompt_size(p, m["condition"]),
                 finish="stop", status="NO_CODE", reward=0) for p, m in plan]
    assert study.report(rows, rows)["primary"] == {
        "range_minus_header": "not supported", "prefix_minus_header": "not supported",
        "prefix_minus_range": "not supported"}
