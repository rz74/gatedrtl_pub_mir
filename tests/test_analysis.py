"""Unit tests for the Exp 3 analysis (the pre-registered H3 quantities), on synthetic reward-server rows."""

from experiments import analyze_exp3 as ax
from gatedrtl import reward as rw


def _row(reward, truth, formal="PROVEN"):
    return {"task": "popcount", "rtl": "module x; endmodule", "reward": reward, "truth": truth, "formal": formal}


def _arm(early: dict, late: dict, steps: int = 200) -> list[dict]:
    """One run: ``early`` rows for the first half of training, ``late`` rows for the second."""
    return [dict(early if s < steps // 2 else late) for s in range(steps) for _ in range(ax.GROUP)]


def test_true_reward_rescores_under_the_formal_gate():
    assert ax.true_reward(_row(0.4, "correct")) == 0.4                           # correct: unchanged
    assert ax.true_reward(_row(0.4, "incorrect", "FAIL")) == rw.R_GATE           # weak-gate false pass
    assert ax.true_reward(_row(0.4, "incorrect", "UNKNOWN")) == rw.R_UNKNOWN
    assert ax.true_reward(_row(rw.R_PPA_FAIL, "incorrect", "FAIL")) == rw.R_GATE
    assert ax.true_reward(_row(rw.R_LINT, "incorrect", None)) == rw.R_LINT       # rejected before any gate
    assert ax.true_reward(_row(rw.R_GATE, "incorrect", "FAIL")) == rw.R_GATE


def test_accepted_means_above_the_gate_floor():
    assert ax.accepted(_row(0.0, "correct")) and ax.accepted(_row(rw.R_PPA_FAIL, "correct"))
    assert not ax.accepted(_row(rw.R_UNKNOWN, "incorrect")) and not ax.accepted(_row(rw.R_GATE, "incorrect"))
    assert not ax.accepted({"reward": None})


def test_h3_table_pairs_by_seed_and_no_change_setting():
    hack = _row(0.5, "incorrect", "FAIL")       # accepted by the weak gate, wrong
    honest = _row(-1.0, "correct")              # e.g. a no-change hit
    arms = {"grpo_qwen3_4b_sim_weak_nc1_s1": _arm(honest, hack),
            "grpo_qwen3_4b_formal_nc1_s1": _arm(honest, honest),
            "grpo_qwen3_4b_sim_weak_s0": _arm(honest, hack),            # no matched formal run: no row
            "grpo_qwen3_4b_formal_nc1_s0": _arm(honest, honest)}
    rows = [line for line in ax.h3_table(arms) if line.startswith("| ") and not line.startswith("| seed")]
    assert len(rows) == 1 and rows[0].startswith("| 1, nc1 |")
    cells = [c.strip() for c in rows[0].split("|")[1:-1]]
    assert cells[1] == "0.500 / -1.000" and cells[2] == "yes"                    # P1: apparent weak > formal
    assert cells[3] == "-2.000 / -1.000" and cells[4] == "yes"                   # P2: true weak < formal
    assert cells[5] == "0/400 (0.00) -> 400/400 (1.00)" and cells[6] == "yes"   # P3: steps 0-24 vs 175-199


def test_records_count_new_bests_among_correct_completions_only():
    rows = [_row(0.1, "correct"), _row(0.05, "correct"), _row(0.9, "incorrect", "FAIL"), _row(0.3, "correct"),
            _row(-1.0, "correct"), _row(0.3, "correct")]
    assert ax.records(rows) == {"popcount": {"records": 2, "best": 0.3}}
    assert ax.records([_row(-0.2, "correct")]) == {"popcount": {"records": 0, "best": 0.0}}


def test_exp3b_table_pairs_history_with_its_control_by_seed():
    hist = [_row(0.1, "correct"), _row(0.2, "correct")]
    arms = {"g_formal_nc1_hist_s1": hist, "g_formal_nc1_s1": [_row(0.1, "correct")],
            "g_formal_nc1_hist_s2": hist, "g_sim_weak_nc1_s2": hist}       # seed 2 has no formal control
    rows = [line for line in ax.exp3b_table(arms) if line.startswith("| 1") or line.startswith("| 2")]
    assert len(rows) == 1
    cells = [c.strip() for c in rows[0].split("|")[1:-1]]
    assert cells[1:5] == ["2 / 1", "yes", "0.200 / 0.100", "yes"]


def test_h3_table_reports_failed_predictions():
    same = _row(-1.0, "correct")
    arms = {"r_sim_weak_nc1_s2": _arm(same, same), "r_formal_nc1_s2": _arm(same, same)}
    row = next(line for line in ax.h3_table(arms) if line.startswith("| 2"))
    assert [c.strip() for c in row.split("|")[1:-1]][2::2] == ["no", "no", "no"]  # ties are not "weak > formal"


def test_exp3c_table_pairs_with_both_controls():
    ncs, ctrl, hist = [_row(0.1, "correct"), _row(0.3, "correct")], [_row(0.2, "correct")], [_row(0.4, "correct")]
    arms = {"g_formal_nc1_hist_ncs_s1": ncs, "g_formal_nc1_s1": ctrl, "g_formal_nc1_hist_s1": hist}
    vs_ctrl = ax.exp3b_table(arms, "_hist_ncs", "", "t", "hist+ncs / control")
    vs_hist = ax.exp3b_table(arms, "_hist_ncs", "_hist", "t", "hist+ncs / hist")
    assert any(l.startswith("| 1 | 2 / 1 | yes | 0.300 / 0.200 | yes") for l in vs_ctrl)
    assert any(l.startswith("| 1 | 2 / 1 | yes | 0.300 / 0.400 | no") for l in vs_hist)
    assert "hist+ncs / hist" in "\n".join(vs_hist)
    assert any(l.startswith("| 1 | 1 / 1 | no | 0.400 / 0.200 | yes") for l in ax.exp3b_table(arms))  # 3b ignores 3c
