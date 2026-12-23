from collections import Counter

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k as study
from gatedrtl.fsm import messages, orbit


def test_only_the_user_message_varies():
    assert study.fingerprint() == "6a06c5bb3cc6ed792543314ec2fa88847e6077b96b1691825806c45950306551"
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    counts = Counter()
    for p in study.problems():
        word = p.task.pattern
        assert orbit(word) not in used
        used.add(orbit(word))
        counts[len(word), word[0], exp7d.overlap(word)] += 1
        plain = messages(p.task)[0]["content"]
        sentence = f"The target pattern is {len(word)} bits long."
        for c in study.CONDITIONS:
            user, prefix = study.prompt_parts(p, dict(condition=c))
            assert prefix == "" and len(user) == 1 and user[0]["role"] == "user"
            text = user[0]["content"]
            assert text.count(word) == 1
            if c == "plain":
                assert text == plain
            elif c == "before":
                assert sentence + "\n" + p.task.behavior() in text
                assert text.replace(sentence + "\n", "") == plain
            elif c == "after":
                assert text == plain + "\n" + sentence
            elif c == "literal":
                assert f"{len(word)}'b{word}" in text and text.replace(f"{len(word)}'b", "") == plain
    assert counts == {(n, bit, overlap): 8 for n in (12, 14) for bit in "01" for overlap in (True, False)}


def test_balanced_four_way_schedule_and_analysis():
    plan = list(study.schedule())
    assert len(plan) == 18432 and len({m["sample_seed"] for p, m in plan}) == 512
    for i in range(0, len(plan), 1152):
        block = plan[i:i+1152]
        for j in range(32):
            matched = block[j::32]
            assert len({(p.key, m["draw"], m["sample_seed"]) for p, m in matched}) == 1
            assert {(m["arm"], m["condition"]) for p, m in matched} == {
                (a, c) for a in study.ARMS for c in study.CONDITIONS}
    for arm in study.ARMS:
        for split in exp7h.HELD:
            order = [m["condition"] for p, m in plan[::32] if m["arm"] == arm and p.split == split]
            for i in range(4):
                assert Counter(order[i::4]) == {c: 2 for c in study.CONDITIONS}
    rows = [dict(m, text="", tokens=1, prompt_tokens=study.prompt_size(p, m["condition"]),
                 finish="stop", status="NO_CODE", reward=0) for p, m in plan]
    assert sum(r["prompt_tokens"] for r in rows) == 3958272
    assert study.report(rows, rows)["primary"] == {k: "not supported" for k in (
        "before_minus_after", "before_minus_plain", "literal_minus_plain", "literal_minus_before")}
