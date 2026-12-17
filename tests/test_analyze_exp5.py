"""Unit tests for the Exp 5 analysis (stratified permutation test, sign test, Holm, Wilcoxon, memorization), on
synthetic scored rows."""

import json
import random

import pytest

from experiments import analyze_exp5 as a5


def _rows(arm, pid, seed, outcomes, tokens=1000, gain=0.1, latency=1, metrics=None):
    return [{"arm": arm, "problem_id": pid, "seed": str(seed), "sample": i, "success": bool(ok), "gain": gain if ok
             else None, "status": "PROVEN" if ok else "FAIL", "latency": latency, "metrics": metrics,
             "tokens": {"completion": tokens}, "finish_reason": "stop"} for i, ok in enumerate(outcomes)]


def _arm(arm, rate, rng, problems=10, seeds=3, n=8):
    return [r for p in range(problems) for s in range(seeds)
            for r in _rows(arm, f"p{p}", s, [rng.random() < rate for _ in range(n)])]


def test_clear_gain_is_significant_and_identical_arms_are_not():
    rng = random.Random(1)
    t, b = _arm("t", 0.5, rng), _arm("b", 0.1, rng)
    res = a5.stratified_test(a5.strata_counts(t, b), n_perm=10000)
    assert res["p_perm"] < 0.01 and res["p_exact"] < 0.01 and res["strata"] == 30
    null = [{**r, "arm": "n"} for r in b]          # same outcomes as base: observed = null expectation
    res0 = a5.stratified_test(a5.strata_counts(null, b), n_perm=10000)
    assert res0["p_perm"] > 0.3 and res0["p_exact"] > 0.3
    assert abs(res0["p_perm"] - res0["p_exact"]) < 0.03


def test_stratification_protects_against_unequal_sample_counts():
    """Same rate within each problem, but the trained arm has most samples on the easy problem: pooling across
    problems makes it look better, the stratified test does not."""
    t = _rows("t", "easy", 0, [1] * 36 + [0] * 4) + _rows("t", "hard", 0, [0] * 10)
    b = _rows("b", "easy", 0, [1] * 9 + [0] * 1) + _rows("b", "hard", 0, [0] * 40)
    pooled = a5.stratified_test(a5.strata_counts(t, b, key=lambda r: 0), n_perm=10000)
    strat = a5.stratified_test(a5.strata_counts(t, b), n_perm=10000)
    assert pooled["p_exact"] < 1e-6 and pooled["p_perm"] < 1e-3
    assert strat["p_exact"] > 0.3 and strat["p_perm"] > 0.3


def test_small_exact_cases_sign_test_and_holm():
    one = a5.stratified_test([(2, 2, 2, 0)], n_perm=20000)    # hypergeometric(4, 2, 2): P(X = 2) = 1/6
    assert one["p_exact"] == pytest.approx(1 / 6) and abs(one["p_perm"] - 1 / 6) < 0.01
    assert a5.sign_test(5, 1) == pytest.approx(7 / 64)
    assert a5.sign_test(0, 0) == 1.0 and a5.sign_test(3, 0) == pytest.approx(1 / 8)
    assert a5.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert a5.holm([0.5, 0.001]) == pytest.approx([0.5, 0.002])


def test_wilcoxon_exact():
    w = a5.wilcoxon_greater([1, 2, 3, 4, 5, 0], [0, 0, 0, 0, 0, 0])   # one zero dropped, all 5 positive
    assert w["n"] == 5 and w["w_plus"] == 15 and w["p"] == pytest.approx(1 / 32)
    w = a5.wilcoxon_greater([1, 1, 0], [0, 0, 1])                      # |d| all tied: midrank 2, W+ = 4 of 6
    assert w["p"] == pytest.approx(4 / 8)
    if "p_scipy" in a5.wilcoxon_greater([1, 2, 3, 4, 5], [0] * 5):
        assert a5.wilcoxon_greater([1, 2, 3, 4, 5], [0] * 5)["p_scipy"] == pytest.approx(1 / 32)


def _problem_files(tmp_path):
    m1, m2 = {"area_um2": 100.0, "wns_ns": -0.2}, {"area_um2": 80.0, "wns_ns": -0.1}
    hid = [{"problem_id": "a1", "lineage": "A", "split": "train", "start": "n1", "headroom": 0.2,
            "nodes": [{"id": "n1", "latency": 1, "metrics": m1}, {"id": "n2", "latency": 1, "metrics": m2}]},
           {"problem_id": "a2", "lineage": "A", "split": "eval", "start": "n1", "headroom": 0.2,
            "nodes": [{"id": "n1", "latency": 2, "metrics": m1}, {"id": "n2", "latency": 2, "metrics": m2}]},
           {"problem_id": "b1", "lineage": "B", "split": "eval", "start": "n1", "headroom": 0.05,
            "nodes": [{"id": "n1", "latency": 1, "metrics": m1}]}]
    vis = [{"problem_id": h["problem_id"], "task": h["lineage"].lower(), "split": h["split"]} for h in hid]
    for name, rows in (("visible.jsonl", vis), ("hidden.jsonl", hid)):
        (tmp_path / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
    return tmp_path / "visible.jsonl", tmp_path / "hidden.jsonl", m2


def test_groups_and_memorization(tmp_path):
    vis, hid, m2 = _problem_files(tmp_path)
    info = a5.problem_info(str(vis), str(hid))
    assert {p: i["group"] for p, i in info.items()} == {"a1": "train", "a2": "near", "b1": "far"}
    assert info["a2"]["start_latency"] == 2
    rows = (_rows("t", "a2", 0, [1], gain=0.1, latency=2, metrics=m2)                       # matches node n2
            + _rows("t", "a2", 0, [1], gain=0.3, latency=3, metrics={"area_um2": 70.0, "wns_ns": -0.1})  # beats
            + _rows("t", "b1", 0, [1, 0], gain=0.1, latency=1, metrics={**m2, "area_um2": 80.0 + 1e-6}))  # beats
    m = a5.memorization(rows, info)
    assert (m["successes"], m["match_node"], m["beats_best"]) == (3, 1, 2)
    assert m["latency"] == {"1": 1, "2": 1, "3": 1}
    s = a5.summarize([r for r in rows if r["problem_id"] == "a2"], info)
    assert s["same_latency_success_rate"] == pytest.approx(0.5) and s["problems_solved"] == 1


def test_cli_end_to_end(tmp_path):
    vis, hid, m2 = _problem_files(tmp_path)
    for seed in (1, 2):
        for arm, ok, tok in (("r3", [1, 1, 0, 0], 500), ("r0", [1, 0, 0, 0], 1000)):
            d = tmp_path / f"ei_s{seed}"
            d.mkdir(exist_ok=True)
            rows = [{k: v for k, v in r.items() if k not in ("arm", "seed")}
                    for p in ("a1", "a2", "b1") for r in _rows(arm, p, 0, ok, tokens=tok, metrics=m2)]
            (d / f"{arm}_eval.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    md, js = tmp_path / "r.md", tmp_path / "r.json"
    a5.main([f"--arm=ei={tmp_path}/ei_s*/r3_eval.jsonl", f"--arm=base={tmp_path}/ei_s*/r0_eval.jsonl",
             "--primary", "ei,base", "--secondary", "base,ei", "--problems", str(vis), "--hidden", str(hid),
             "--md", str(md), "--json", str(js)])
    res = json.loads(js.read_text())
    assert res["groups"] == ["near", "far"]
    assert res["H5a"]["pooled"]["a"] == [4, 8] and res["H5a"]["pooled"]["strata"] == 2
    assert set(res["H5a"]["per_seed"]) == {"1", "2"} and len(res["holm"]) == 4   # + same-latency success
    assert any("same-latency" in h["test"] for h in res["holm"]) and res["H5a"]["seeds_a_ge_b"][1] == 2
    assert res["H5a"]["solved"]["problems"] == 2      # paired per (problem, seed), not pooled over seeds
    assert res["token_matched"]["subsampled"] == "b"
    assert "H5a (primary)" in md.read_text() and "Far transfer" in md.read_text()
