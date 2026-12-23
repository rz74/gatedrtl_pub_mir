from collections import Counter, defaultdict

import pytest

from experiments import exp7d, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k, exp7l, exp7m, exp7n, exp7o, exp7p as s
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import orbit


def test_same_interface_and_matched_requests():
    assert s.fingerprint() == "bd08da14b0171d9cd9040e56b6f7a8d00a2e10ba8ee5b43c725604c9e937da77"
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks(),
                  exp7m.problems(), exp7n.patterns(), exp7o.patterns()):
        used.update(orbit(p.task.pattern) for p in group)
    strata = Counter()
    for p in s.patterns():
        w = p.task.pattern
        assert orbit(w) not in used
        used.add(orbit(w))
        strata[len(w), w[0], exp7d.overlap(w)] += 1
        variants = [s.variant(p, r) for r in s.RULES]
        assert len({a.key for a in variants}) == len({a.task.reference() for a in variants}) == 4
        assert len({a.task.header for a in variants}) == 1
        texts = [s.prompt_parts(a, dict(condition=a.task.rule))[0][0]["content"] for a in variants]
        assert len(set(texts)) == 4
        assert len({t.split("valid=0,")[0] for t in texts}) == 1
        assert len({t.split("On non-reset edges with valid=1")[1] for t in texts}) == 1
    assert strata == {(n, b, v): 6 for n in (12, 14) for b in "01" for v in (False, True)}
    groups = defaultdict(set)
    order = Counter()
    plan = list(s.schedule())
    assert len(plan) == 9216
    for i, (p, m) in enumerate(plan):
        assert p.key == m["key"] and p.task.rule == m["condition"]
        assert m["arm"] == plan[i//32*32][1]["arm"]
        assert m["adapter_id"] == list(s.ARMS).index(m["arm"])+1
        groups[p.task.pattern, m["draw"], m["sample_seed"]].add((m["arm"], m["condition"]))
        if i % 16 == 0:
            order[m["arm"], p.split, m["condition"], i//16%4] += 1
    assert len(groups) == 384 and all(len(v) == 24 for v in groups.values())
    assert len(order) == 192 and set(order.values()) == {3}


@pytest.mark.eda
@pytest.mark.parametrize("requested", s.RULES)
def test_positive_and_all_wrong_rules(requested):
    p, m = next((p, m) for p, m in s.schedule() if m["condition"] == requested)
    for implemented in s.RULES:
        rtl = s.StallDetector(p.task.pattern, rule=implemented).example()
        row = dict(m, text=rtl, finish="stop", tokens=150, prompt_tokens=s.prompt_size(p, requested),
                   **s.score(p.task, rtl))
        assert row["status"] == ("PROVEN" if implemented == requested else "FAIL")
        result, c = s.check_one((row, (p, m)))
        assert result["reward"] == int(implemented == requested)
        assert c["behavior"] == implemented
    n = len(p.task.pattern)
    assert s.crosscheck((p.task, p.task.example())) == (2**(n+1), (n+4)*2**(n+1))


def test_independent_stall_oracle():
    seq = [(1, 1, 0), (0, 1, 1), (0, 0, 0), (0, 1, 1),
           (0, 1, 1), (0, 0, 0), (0, 0, 0), (1, 0, 0)]
    assert [''.join(map(str, s.oracle(s.StallDetector("11", rule=r), seq))) for r in s.RULES] == [
        "00011000", "00011110", "00001000", "00001110"]


def test_rule_sensitivity_uses_target_behavior_under_control_input():
    rows = []
    for p, m in s.schedule():
        # One draw always implements hold_keep, regardless of the prompt.
        actual = "hold_keep" if m["draw"] == 0 else p.task.rule
        rtl = s.StallDetector(p.task.pattern, rule=actual).example()
        good = actual == p.task.rule
        r = dict(m, text=rtl, tokens=100, finish="stop", rtl_hash=Candidate.from_text(rtl).rtl_hash,
                 prompt_tokens=s.prompt_size(p, m["condition"]), directed=actual, behavior=actual,
                 status="PROVEN" if good else "FAIL", reward=int(good),
                 alternative_status=None if good else "PROVEN", all_vectors=good, context={"stall_trace": good})
        rows.append(r)
    result = s.report(rows, rows)
    assert set(result["primary"].values()) == {"supported"}
    for cell in result["by_method"]["paired"].values():
        assert cell["comparisons"]["hold_keep"]["gain"] == .875
        assert cell["comparisons"]["hold_keep"]["p_one_sided"] == 2**-24
        assert cell["all_four_correct"] == 504 and cell["same_proven_rule"] == 72
    with pytest.raises(ValueError):
        s.report(rows, rows[::-1])
    rows[0]["behavior"] = "unclassified" if rows[0]["reward"] else s.DEFAULT
    with pytest.raises(ValueError):
        s.report(rows, rows)


@pytest.mark.eda
def test_nonterminating_loop_diagnosis():
    code = """module detector(input logic clk, input logic din, output logic [13:0] history);
      always_ff @(posedge clk)
        for (logic i = 0; i < 14; i++) history[i] <= din;
    endmodule"""
    assert s.infinite_loop(code)
    assert not s.infinite_loop(code.replace("logic i", "int i"))


def test_replay_stops_on_unexplained_error():
    p, m = next(s.schedule())
    r = dict(m, status="ERROR", reward=0, behavior="unclassified", detail="")
    with pytest.raises(ValueError, match="infrastructure failure"):
        s.exp7i.validate(r, r, p, m, s.DESIGN, diagnose_error=s.diagnosed_loop)
