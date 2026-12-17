"""Exp 5 search control (experiments/search_control.py, experiments/control_sft_data.py): pure-Python parts."""

import json
import math

from experiments import control_sft_data as csd
from experiments import search_control as sc
from experiments.repair_sampling import answer_text
from gatedrtl.llm.prompt import extract_rtl
from gatedrtl.problems import MIN_STEP, problem_messages

PROBS = {p["problem_id"]: p for p in map(json.loads, open("problems/v2/visible.jsonl", encoding="utf-8"))}
TRAIN = sorted(pid for pid, p in PROBS.items() if p["split"] == "train")
EVAL = sorted(pid for pid, p in PROBS.items() if p["split"] == "eval")


def _metrics(p, factor):
    """Metrics with adp = start adp / factor (area scaled, same slack)."""
    s = p["start_metrics"]
    return {**s, "area_um2": s["area_um2"] / factor}


def _row(p, h, factor, formal="PROVEN", kind="child"):
    return {"kind": kind, "gen": 1, "seed": 0, "rtl_hash": h, "formal": formal, "synth": _metrics(p, factor),
            "rtl": {"x.sv": f"module m; // {h}\nendmodule\n"}, "meta": {"mutations": [{"op": "constant"}]}}


def test_gain_and_precheck_match_the_success_definition():
    p = PROBS[TRAIN[0]]
    assert math.isclose(sc.gain_vs_start(_metrics(p, 1.5), p["start_metrics"]), math.log(1.5))
    assert sc.gain_vs_start(None, p["start_metrics"]) is None
    assert sc.candidate_success(_row(p, "a", 1.5), p)[0]
    assert not sc.candidate_success(_row(p, "a", 1.5, formal="FAIL"), p)[0]
    assert not sc.candidate_success(_row(p, "a", math.exp(MIN_STEP / 2)), p)[0]   # below MIN_STEP
    assert not sc.candidate_success(_row(p, "a", 0.8), p)[0]                      # worse


def test_collect_keeps_one_per_hash_and_skips_the_start():
    p = PROBS[TRAIN[0]]
    rows = [_row(p, "s", 1.0, kind="seed"), _row(p, "a", 1.3), _row(p, "a", 1.3), _row(p, "b", 0.9),
            _row(p, "c", 1.1, formal="UNKNOWN"), {"kind": "generation", "gen": 1}]
    imps = sc.collect(p, rows)
    assert [i["rtl_hash"] for i in imps] == ["a"] and imps[0]["problem_id"] == p["problem_id"]
    rejected = sc.collect(p, rows, confirm=lambda item: {"success": False})
    assert rejected == []
    seen = []
    sc.collect(p, rows, confirm=lambda item: seen.append(item) or {"success": True, "gain": 0.26})
    assert extract_rtl(seen[0]["answer"]).startswith("module m;")


def test_search_args_budget_and_rng_are_per_problem():
    p = PROBS[TRAIN[0]]
    a = sc.search_args(p, 100, 8, 6, 3, 2, "x.jsonl")
    assert a.generations == 13 and a.lam == 8 and a.gate == "formal" and a.objective == "adp" and a.seed == 3
    assert a.param == [f"{k}={v}" for k, v in sorted(p["params"].items())]
    assert sc.rng_key(p, 0) != sc.rng_key(PROBS[TRAIN[1]], 0) != sc.rng_key(p, 1)


def _imp(pid, h, gain, rtl="module m; endmodule"):
    return {"problem_id": pid, "rtl_hash": h, "gain": gain, "rtl": rtl, "latency": 1, "seed": 0, "gen": 2}


def test_select_dedupes_caps_and_drops_eval():
    t, e = TRAIN[0], EVAL[0]
    imps = [_imp(t, "a", 0.1), _imp(t, "a", 0.3), _imp(t, "b", 0.2), _imp(t, "c", 0.05), _imp(t, "d", 0.01),
            _imp(e, "z", 0.5)]
    ch = csd.select(imps, PROBS, cap=2)
    assert list(ch) == [t] and [r["rtl_hash"] for r in ch[t]] == ["a", "b"] and ch[t][0]["gain"] == 0.3


def test_subsample_round_robin_by_rank():
    ch = {TRAIN[0]: [_imp(TRAIN[0], f"a{i}", 1 - i / 10) for i in range(4)],
          TRAIN[1]: [_imp(TRAIN[1], "b0", 0.5)],
          TRAIN[2]: [_imp(TRAIN[2], f"c{i}", 1 - i / 10) for i in range(3)]}
    sub = csd.subsample(ch, 4, seed=0)
    assert sum(map(len, sub.values())) == 4
    assert all(sub[pid][0] == ch[pid][0] for pid in ch)   # every problem's best kept first
    assert sum(map(len, csd.subsample(ch, 100, 0).values())) == 8
    assert csd.subsample(ch, 5, 1) == csd.subsample(ch, 5, 1)


def test_rows_match_the_ei_format():
    pid = TRAIN[0]
    rtl = PROBS[pid]["start_rtl"]
    out = csd.rows({pid: [_imp(pid, "a", 0.2, rtl)]}, PROBS)
    msgs = out[0]["messages"]
    assert msgs[:-1] == problem_messages(PROBS[pid]) and msgs[-1]["role"] == "assistant"
    content = msgs[-1]["content"]
    assert content.startswith("<think>\n\n</think>\n\n")
    # as problem_sampling scores a thinking-mode completion: the answer after </think>, its last code block
    assert extract_rtl(answer_text(content, True)).rstrip() == rtl.rstrip()
    assert out[0]["meta"]["task"] == PROBS[pid]["task"] and out[0]["meta"]["problem_id"] == pid
    plain = csd.rows({pid: [_imp(pid, "a", 0.2, rtl)]}, PROBS, think_block=False)
    assert "<think>" not in plain[0]["messages"][-1]["content"]
