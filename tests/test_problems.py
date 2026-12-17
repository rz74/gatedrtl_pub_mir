"""Problem set from design lineages (gatedrtl.problems): no EDA tools needed."""

import json

import pytest

from gatedrtl import problems as pb
from gatedrtl.llm.prompt import build_messages
from gatedrtl.task import load_task


def _rec(area, wns=0.0, cp=0.6, formal="PROVEN"):
    return {"rtl_hash": f"h{area}", "tool_versions": {"yosys": "x"},
            "tiers": {"lint": {"ok": True, "status": "OK"}, "formal": {"status": formal, "latency": 1},
                      "synth": {"ok": True, "metrics": {"area_um2": area, "wns_ns": wns, "clock_period_ns": cp}}}}


@pytest.fixture
def lzc():
    return pb.load_lineage(pb.TASKS_DIR / "lzc/lineage/tree/lineage.yaml")


def _recs(lin, areas, **kw):
    return {n["id"]: _rec(a, **kw) for n, a in zip(lin.nodes, areas)}


def test_shipped_lineages_pass_static_checks():
    paths = pb.find_lineages()
    assert len(paths) >= 2
    for p in paths:
        assert pb.check(pb.load_lineage(p)) == [], p


def test_start_is_the_middle_node_and_hidden_fields_stay_hidden(lzc):
    inst = lzc.instances[2]                                   # W=64, eval
    v, h = pb.select(lzc, inst, _recs(lzc, [1000, 500, 300, 120, 100]))
    assert v and "rejected" not in h
    # progress over the first design: log(1000/a); the last is log(10) = 2.30, half is 1.15 -> v2 (log(3.33) = 1.20)
    assert h["start"] == "v2_blk8" and h["first"] == "v0_scan" and h["target"] == "v4_logtree"
    assert tuple(v) == pb.VISIBLE_KEYS and v["split"] == "eval" and v["params"] == {"W": 64}
    assert "parameter int W = 64" in v["start_rtl"] and "BLK = 8" in v["start_rtl"]
    blob = json.dumps(v) + json.dumps(pb.problem_messages(v))
    assert lzc.id not in blob and v["problem_id"].startswith("lzc_W64_")
    for n in lzc.nodes:                                       # no lineage notes, node ids or other designs
        assert n["change"].split(".")[0] not in blob and n["id"] not in blob
        if n["id"] != h["start"]:
            assert lzc.rtl(n, inst["params"]).strip() not in blob
    for k in ("first", "target", "headroom", "lineage", "nodes", "progress"):
        assert k not in v


def test_prompt_shows_instance_and_scores_against_the_current_design(lzc):
    v, _ = pb.select(lzc, lzc.instances[2], _recs(lzc, [1000, 500, 300, 120, 100]))
    text = pb.problem_messages(v)[1]["content"]
    assert "This problem uses W = 64" in text and "improve on the current design" in text
    assert v["start_rtl"].strip() in text and '"area_um2": 300' in text
    v32, _ = pb.select(lzc, lzc.instances[1], _recs(lzc, [1000, 500, 300, 120, 100]))
    assert "## Instance" not in pb.problem_messages(v32)[1]["content"]   # W=32 is the spec default


def test_default_prompt_is_unchanged():
    t = load_task("lzc")
    text = build_messages(t, "formal", "area", "module lzc; endmodule", None)[1]["content"]
    assert "scored by how much they improve on the reference." in text and "## Instance" not in text


def test_rejects_chains_that_do_not_verify_or_do_not_improve(lzc):
    inst = lzc.instances[0]
    r = _recs(lzc, [1000, 500, 300, 120, 100])
    r["v3_blk4"] = _rec(120, formal="FAIL")
    v, h = pb.select(lzc, inst, r)
    assert v is None and "v3_blk4" in h["rejected"]
    v, h = pb.select(lzc, inst, _recs(lzc, [1000, 500, 510, 120, 100]))
    assert v is None and "not improving" in h["rejected"]
    v, h = pb.select(lzc, inst, _recs(lzc, [1000, 975, 950, 925, 905]))     # middle too close to the best
    assert v is None and "headroom" in h["rejected"]


def test_adp_progress_orders_timing_violating_nodes(lzc):
    # all but the last violate a 0.6 ns clock: area_at_timing would flatten them, adp keeps them ordered
    r = {n["id"]: _rec(a, wns=w) for n, (a, w) in
         zip(lzc.nodes, [(1042, -3.95), (537, -1.52), (337, -0.40), (128, -0.05), (110, 0.2)])}
    v, h = pb.select(lzc, lzc.instances[1], r)
    assert v is not None
    prog = [n["progress"] for n in h["nodes"]]
    assert prog == sorted(prog) and prog[0] == 0


def test_problem_reward_is_relative_to_the_start(lzc):
    v, _ = pb.select(lzc, lzc.instances[1], _recs(lzc, [1000, 500, 300, 120, 100]))
    same = pb.problem_reward(_rec(300), v)
    better = pb.problem_reward(_rec(150), v)
    assert same["total"] == pytest.approx(0.0) and better["total"] == pytest.approx(0.6931, abs=1e-3)
    assert pb.problem_reward(_rec(300), v, no_change=-1.0)["stage"] == "no_change"


def test_adp_prompt_spells_out_scoring_and_latency(lzc):
    v, _ = pb.select(lzc, lzc.instances[2], _recs(lzc, [1000, 500, 300, 120, 100], wns=-0.1))
    text = pb.problem_messages(v)[1]["content"]
    assert v["objective"] == "adp" and "## Scoring" in text
    assert "effective period 0.700 ns, adp 210.0" in text                 # 300 um^2 x (0.6 - (-0.1)) ns
    assert "any latency in [1, 2, 3] cycles is accepted and is not scored" in text
    plain = build_messages(load_task("lzc"), "formal", "area", "module lzc; endmodule", None)[1]["content"]
    assert "## Scoring" not in plain


def test_fixed_latency_variant_prompt_and_success(lzc, monkeypatch):
    v, _ = pb.select(lzc, lzc.instances[2], _recs(lzc, [1000, 500, 300, 120, 100], wns=-0.1))
    fixed = {**v, "problem_id": v["problem_id"] + "_fixlat", "latency_allowed": [1]}
    text = pb.problem_messages(fixed)[1]["content"]
    assert "the latency must stay 1 cycle" in text and "any latency in" not in text
    from experiments import problem_sampling as ps
    rec = {"tiers": {"lint": {"ok": True}, "formal": {"status": "PROVEN", "latency": 2},
                     "synth": {"ok": True, "metrics": {**v["start_metrics"], "area_um2": 100.0}}}, "rtl_hash": "h"}
    monkeypatch.setattr(ps, "evaluate", lambda *a, **k: rec)
    ans = "```systemverilog\nmodule lzc; endmodule\n```"
    assert ps.score({"problem": v, "answer": ans})["success"]                  # free latency: re-pipelined counts
    out = ps.score({"problem": fixed, "answer": ans})
    assert not out["success"] and out["latency_rejected"]                      # fixed latency: it does not
    rec["tiers"]["formal"]["latency"] = 1
    assert ps.score({"problem": fixed, "answer": ans})["success"]


def test_ei_data_caps_repipelined_examples(monkeypatch):
    from experiments.ei_data import select
    p = {"problem_id": "a", "task": "lzc", "params": {}, "split": "train"}
    rows = [{"problem_id": "a", "success": True, "rtl_hash": f"h{i}", "gain": g, "latency": lat,
             "tokens": {"completion": 10}, "response": "r"}
            for i, (g, lat) in enumerate([(0.9, 3), (0.8, 2), (0.7, 2), (0.6, 3), (0.1, 1), (0.05, 1)])]
    import experiments.ei_data as ed
    monkeypatch.setattr(ed, "problem_messages", lambda p: [{"role": "user", "content": "x"}])
    lat = lambda out: [r["meta"]["latency"] for r in out]                     # noqa: E731
    assert lat(select(rows, {"a": p}, 4)) == [3, 2, 2, 3]
    assert lat(select(rows, {"a": p}, 4, max_repipe=2)) == [3, 2, 1, 1]
    assert lat(select(rows, {"a": p}, 4, max_repipe=0, start_latency={"a": 2})) == [2, 2, 1, 1]
