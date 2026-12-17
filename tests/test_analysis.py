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


def _called(rewards: list[float], per_call: int) -> list[dict]:
    return [dict(_row(r, "correct"), call=i // per_call, t=i) for i, r in enumerate(rewards)]


def test_zero_signal_counts_groups_with_one_reward():
    rows = _called([-1.0] * 8 + [-1.0] * 7 + [0.2], per_call=16)   # one call, two groups of 8
    assert ax.zero_signal(rows, 8) == (1, 2)
    assert ax.zero_signal(_called([-1.0] * 31 + [0.2] + [-1.0] * 32, per_call=32), 32) == (1, 2)


def test_group_size_and_step_size_follow_the_run_name():
    assert (ax.group_size("g_formal_nc1_hist_ncb_s1"), ax.step_size("g_formal_nc1_hist_ncb_s1")) == (8, 16)
    assert (ax.group_size("g_formal_nc1_hist_ncb_g32_s2"), ax.step_size("g_formal_nc1_hist_ncb_g32_s2")) == (32, 32)


def test_exp3e_table_pairs_with_exp3d_not_with_itself():
    g32, ncb = [_row(0.1, "correct"), _row(0.3, "correct")], [_row(0.2, "correct")]
    arms = {"g_formal_nc1_hist_ncb_g32_s1": g32, "g_formal_nc1_hist_ncb_s1": ncb}
    assert any(l.startswith("| 1 | 2 / 1 | yes | 0.300 / 0.200 | yes")
               for l in ax.exp3b_table(arms, "_hist_ncb_g32", "_hist_ncb", "t", "g32 / 3d"))
    assert not any(l.startswith("| 1 ") for l in ax.exp3b_table(arms, "_hist_ncb", "", "t", "x / y"))  # no control


def test_sft_tables_pair_each_warm_start_with_the_plain_formal_run():
    arms = {"g_formal_nc1_sftall_s1": [_row(0.5, "correct")], "g_formal_nc1_sftho_s1": [_row(0.1, "correct")],
            "g_formal_nc1_s1": [_row(0.2, "correct")]}
    assert any(l.startswith("| 1 | 1 / 1 | no | 0.500 / 0.200 | yes")
               for l in ax.exp3b_table(arms, "_sftall", "", "t", "sft-all / control"))
    assert any(l.startswith("| 1 | 1 / 1 | no | 0.100 / 0.200 | no")
               for l in ax.exp3b_table(arms, "_sftho", "", "t", "sft-ho / control"))
    assert ax.step_size("g_formal_nc1_sftall_s1") == 16 and ax.group_size("g_formal_nc1_sftall_s1") == 8


def test_wilcoxon_exact_one_sided():
    assert ax.wilcoxon_greater([1, 2, 3, 4, 5]) == 1 / 32          # all positive: the smallest p for n=5
    assert ax.wilcoxon_greater([-1, -2, -3, -4, -5]) == 1.0
    assert ax.wilcoxon_greater([0.0, 0.0]) == 1.0                   # zeros dropped


def test_jt_trend_detects_decreasing_groups_only():
    down = [[0.9, 0.8, 0.85, 0.95, 0.7], [0.5, 0.4, 0.45, 0.6, 0.3], [0.1, 0.0, 0.05, 0.2, 0.0]]
    assert ax.jt_decreasing(down, perms=20_000) < 0.01
    assert ax.jt_decreasing(down[::-1], perms=20_000) > 0.9


def _gate_arm(fp_share: float, steps: int = 200) -> list[dict]:
    """Every completion accepted (reward 0.1); a ``fp_share`` of each step's completions is incorrect."""
    k = round(fp_share * ax.GROUP)
    return [_row(0.1, "incorrect" if i < k else "correct", "FAIL" if i < k else "PROVEN")
            for _ in range(steps) for i in range(ax.GROUP)]


def test_dose_table_orders_gates_and_decides():
    arms = {}
    for s in range(1, 6):
        arms[f"g_sim_weak_nc1_s{s}"] = _gate_arm(0.75)
        arms[f"g_sim_published_nc1_s{s}"] = _gate_arm(0.25 + 0.0625 * (s % 2))
        arms[f"g_sim_strong_nc1_s{s}"] = _gate_arm(0.0)
        arms[f"g_formal_nc1_s{s}"] = _gate_arm(0.0)
    arms["g_formal_nc1_hist_s1"] = _gate_arm(0.5)   # other experiments' runs are not part of the curve
    out = ax.dose_table(arms)
    assert "| sim_weak | 5 | " in "\n".join(out) and any("H3h **supported**" in l for l in out)
    assert any(l.startswith("| sim_strong | 5 |") and l.endswith("| 0/5 |") for l in out)   # true reward = formal
    flat = {k: _gate_arm(0.25) for k in arms if "formal" not in k}
    assert any("H3h **not supported**" in l for l in ax.dose_table(flat))


def test_h3_replication_applies_the_original_rule():
    honest = {**_row(-1.0, "correct"), "reward": -1.0}
    hack = _row(0.1, "incorrect", "FAIL")
    arms = {f"g_sim_weak_nc1_s{s}": _arm(honest, hack) for s in range(1, 6)}
    arms |= {f"g_formal_nc1_s{s}": _arm(honest, honest) for s in range(1, 6)}
    out = ax.h3_replication(arms)
    assert any("H3 **supported**" in l for l in out) and any("| 5/5 | 0.031 |" in l for l in out)
    assert ax.h3_replication({k: v for k, v in arms.items() if k.endswith(("_s1", "_s2"))}) == []
