"""Unit tests for the Exp 3b prompt archive (search history built from the trainer's own rewards)."""

from gatedrtl.rl.archive import Archive, idea
from gatedrtl.task import load_task


def _completion(body: str, text: str = "Idea: share the adder.") -> str:
    return f"{text}\n\n```systemverilog\nmodule popcount; {body} endmodule\n```\n"


def test_archive_keeps_only_accepted_ppa_scored_designs():
    a = Archive()
    a.add("popcount", _completion("a"), 0.2, "ppa")
    a.add("popcount", _completion("b"), -1.0, "no_change")    # a copy of the reference is not a new design
    a.add("popcount", _completion("c"), -2.0, "gate")         # rejected by the gate
    a.add("popcount", "no code here", 0.5, "ppa")             # nothing to extract
    a.add("popcount", _completion("a\n  // same design, other comment\n"), 0.1, "ppa")   # duplicate, lower reward
    top = a.top("popcount", 5)
    assert [e["reward"] for e in top] == [0.2] and "module popcount; a" in top[0]["rtl"]
    assert top[0]["idea"] == "Idea: share the adder."


def test_prompt_shows_best_design_only_when_it_beats_the_reference():
    t = load_task("popcount")
    a = Archive()
    plain = a.messages(t, "formal", "area")[-1]["content"]
    assert t.reference_path.read_text().strip() in plain and "Earlier attempts" not in plain
    a.add("popcount", _completion("worse"), -0.3, "ppa")
    worse = a.messages(t, "formal", "area")[-1]["content"]
    assert t.reference_path.read_text().strip() in worse and "reward -0.300" in worse
    a.add("popcount", _completion("better", "Use a carry-save tree."), 0.25, "ppa")
    best = a.messages(t, "formal", "area")[-1]["content"]
    assert "module popcount; better endmodule" in best and '"reward_of_current_design": 0.25' in best
    assert "reward -0.300" in best and "carry-save" not in best.split("Earlier attempts")[1]


def test_idea_is_one_bounded_line_before_the_code():
    assert idea("<think>secret</think>First line.\nSecond.\n```sv\nmodule m; endmodule\n```") == "First line. Second."
    assert len(idea("x" * 1000)) == 203 and idea("```sv\nmodule m; endmodule\n```") == "(no explanation)"


def test_prompt_reports_the_shown_designs_reward():
    t = load_task("popcount")
    a = Archive()
    assert a.prompt(t, "formal", "area")[1] is None                 # reference shown
    a.add("popcount", _completion("worse"), -0.3, "ppa")
    assert a.prompt(t, "formal", "area")[1] is None                 # still the reference: nothing beats it
    a.add("popcount", _completion("better"), 0.25, "ppa")
    msgs, shown = a.prompt(t, "formal", "area")
    assert shown == 0.25 and msgs == a.messages(t, "formal", "area")


def test_no_change_shown_only_rescores_exact_matches_of_the_shown_reward():
    from gatedrtl.rl.reward_server import no_change_shown
    item = {"no_change": -1.0, "shown_reward": 0.25}
    assert no_change_shown({"total": 0.25, "stage": "ppa"}, item) == {"total": -1.0, "stage": "no_change_shown"}
    assert no_change_shown({"total": 0.3, "stage": "ppa"}, item)["total"] == 0.3        # an improvement
    assert no_change_shown({"total": 0.1, "stage": "ppa"}, item)["total"] == 0.1        # worse, still scored
    assert no_change_shown({"total": -2.0, "stage": "gate"}, item)["stage"] == "gate"
    assert no_change_shown({"total": 0.25, "stage": "ppa"}, {"no_change": -1.0})["total"] == 0.25  # reference shown


def test_no_change_best_rescores_everything_that_does_not_beat_the_shown_best():
    from gatedrtl.rl.reward_server import no_change_shown
    item = {"no_change": -1.0, "shown_reward": 0.25, "shown_mode": "best"}
    assert no_change_shown({"total": 0.25, "stage": "ppa"}, item)["stage"] == "no_change_shown"
    assert no_change_shown({"total": 0.2, "stage": "ppa"}, item) == {"total": -1.0, "stage": "no_change_shown"}
    assert no_change_shown({"total": -0.4, "stage": "ppa"}, item)["total"] == -1.0
    assert no_change_shown({"total": 0.3, "stage": "ppa"}, item)["total"] == 0.3        # a new best
    assert no_change_shown({"total": -2.0, "stage": "gate"}, item)["total"] == -2.0
