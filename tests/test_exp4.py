"""Unit tests for the Exp 4 sampling diagnostic (repair turns vs one-shot sampling), on synthetic rows."""

from experiments import analyze_exp4 as a4
from experiments import repair_sampling as rs


def _rows(config, task, outcomes):
    """``outcomes``: per episode, the success flag of each turn it ran (an episode stops at its first success)."""
    return [{"config": config, "task": task, "ep": e, "turn": k + 1, "success": ok, "truth": "correct" if ok else
             "incorrect", "tokens": {"completion": 100}, "finish_reason": "stop"}
            for e, turns in enumerate(outcomes) for k, ok in enumerate(turns)]


def test_answer_text_drops_reasoning_and_cut_off_thinking():
    assert rs.answer_text("<think>module a; endmodule</think>final", True) == "final"
    assert rs.answer_text("<think>module a; endmodule", True) == ""      # cut off: the draft is never scored
    assert rs.answer_text("plain", False) == "plain"


def test_success_needs_correct_and_better():
    assert rs.success({"truth": "correct", "reward": 0.1})
    assert not rs.success({"truth": "correct", "reward": 0.0}) and not rs.success({"truth": "incorrect", "reward": 1})


def test_repair_message_flags_a_missing_design():
    assert rs.NO_DESIGN in rs.repair_message({"extracted": False, "feedback": {"lint": {}}})
    assert rs.NO_DESIGN not in rs.repair_message({"extracted": True, "feedback": {"reward": -2.0}})


def test_summary_baseline_and_repair_decision():
    # 10 episodes: one one-shot hit; 6 more succeed at turn 2 under repair
    rows = _rows("base", "lzc", [[True]] + [[False, True]] * 6 + [[False] * 4] * 3)
    s = a4.summarize(rows)
    assert (s["episodes"], s["hits1"], s["S"][1], s["S"][2], s["S"][4]) == (10, 1, 1, 7, 7)
    assert abs(s["B"][4] - (1 - 0.9 ** 4)) < 1e-12
    assert s["p_repair"] < 0.05
    none = a4.summarize(_rows("base", "lzc", [[True]] + [[False] * 4] * 9))
    assert none["p_repair"] > 0.05


def test_binomial_and_fisher_tails():
    assert a4.binom_sf(0, 5, 0.3) == 1.0 and abs(a4.binom_sf(5, 5, 0.5) - 1 / 32) < 1e-12
    assert a4.fisher_greater(5, 5, 0, 5) < 0.01 and a4.fisher_greater(0, 5, 5, 5) == 1.0


def test_report_compares_configs_with_base():
    rows = _rows("base", "lzc", [[False] * 4] * 10) + _rows("think", "lzc", [[True]] * 8 + [[False] * 4] * 2)
    text = a4.report({"base": [r for r in rows if r["config"] == "base"],
                      "think": [r for r in rows if r["config"] == "think"]})
    assert "| think | 8/10 / 0/10 |" in text
