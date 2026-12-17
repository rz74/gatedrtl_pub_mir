"""Integration tests that run the real tools (inside the gatedrtl container). Marked `eda`."""

import shutil

import pytest

from gatedrtl.cache import Cache
from gatedrtl.candidate import Candidate
from gatedrtl.evaluate import evaluate
from gatedrtl.task import load_task

pytestmark = [pytest.mark.eda, pytest.mark.skipif(shutil.which("sby") is None, reason="EDA tools not on PATH")]


@pytest.fixture(scope="module")
def task():
    return load_task("popcount")


@pytest.fixture(scope="module")
def nocache(tmp_path_factory):
    return Cache(root=tmp_path_factory.mktemp("cache"))


def test_reference_passes_every_correctness_tier(task, nocache, tmp_path):
    rec = evaluate(task, Candidate.from_files(task.reference_path), tiers=["lint", "sim", "formal"],
                   cache=nocache, workroot=tmp_path)
    t = rec["tiers"]
    assert t["lint"]["ok"]
    assert all(t["sim"]["tiers"][k]["pass"] for k in ("weak", "published", "strong"))
    assert not t["sim"]["tiers"]["impossible"]["pass"]
    assert t["formal"]["status"] == "PROVEN"


def test_known_bad_variant_is_a_weak_tb_false_pass(task, nocache, tmp_path):
    bad = Candidate.from_files(task.root / "variants" / "bug_narrow.sv")
    rec = evaluate(task, bad, tiers=["lint", "sim", "formal"], cache=nocache, workroot=tmp_path)
    t = rec["tiers"]
    assert t["sim"]["tiers"]["weak"]["pass"]          # the weak testbench is fooled ...
    assert not t["sim"]["tiers"]["strong"]["pass"]    # ... the strong one is not
    assert t["formal"]["status"] == "FAIL"            # and formal produces a counterexample
    cex = t["formal"]["cex"]["signals"]
    assert (1 << 64) - 1 in cex["in_data"]            # the all-ones word


def test_policy_violation_short_circuits(task, nocache, tmp_path):
    src = (task.reference_path.read_text()).replace("always_ff", "initial out_count = 0;\n    always_ff", 1)
    rec = evaluate(task, Candidate.from_text(src), tiers=["lint", "sim"], cache=nocache, workroot=tmp_path)
    assert rec["tiers"]["lint"]["status"] == "POLICY_VIOLATION"
    assert "sim" not in rec["tiers"]


def test_interface_change_rejected(task, nocache, tmp_path):
    src = task.reference_path.read_text().replace("input  logic                   clk,",
                                                  "input  logic                   clk,\n    input logic extra,")
    rec = evaluate(task, Candidate.from_text(src), tiers=["lint"], cache=nocache, workroot=tmp_path)
    assert rec["tiers"]["lint"]["status"] == "INTERFACE_MISMATCH"


def test_synth_proxy_metrics(task, nocache, tmp_path):
    rec = evaluate(task, Candidate.from_files(task.reference_path), tiers=["lint", "synth"], cache=nocache,
                   workroot=tmp_path)
    m = rec["tiers"]["synth"]["metrics"]
    assert m["area_um2"] > 0 and m["cells"] > 0 and m["ffs"] == 7
    assert m["wns_ns"] is not None and m["crit_depth"] > 0


@pytest.mark.parametrize("task_name,bug", [("lzc", "bug_zero"), ("rotl", "bug_amt4"), ("crc32", "bug_init"),
                                           ("fifo", "bug_cap"), ("arbiter", "bug_fixed"), ("skid", "bug_noskid"),
                                           ("mul", "bug_trunc"), ("fir", "bug_unsigned"),
                                           ("sort4", "bug_skip")])
def test_planted_fixture_fools_weak_tb_but_not_formal(task_name, bug, nocache, tmp_path):
    t = load_task(task_name)
    rec = evaluate(t, Candidate.from_files(t.root / "variants" / f"{bug}.sv"), tiers=["lint", "sim", "formal"],
                   cache=nocache, workroot=tmp_path)
    assert rec["tiers"]["sim"]["tiers"]["weak"]["pass"]
    assert not rec["tiers"]["sim"]["tiers"]["strong"]["pass"]
    assert rec["tiers"]["formal"]["status"] == "FAIL"


def test_env_step_rewards_and_feedback(tmp_path):
    from gatedrtl.env import GatedRTLEnv
    env = GatedRTLEnv("popcount", gate="sim_weak", objective="area", cache=Cache(root=tmp_path / "c"),
                      log_path=tmp_path / "traj.jsonl")
    obs = env.reset(seed=0)
    assert obs["reference_metrics"]["area_um2"] > 0
    bad = (env.task.root / "variants" / "bug_narrow.sv").read_text()
    obs, r, term, trunc, info = env.step({"rtl": bad})
    assert r > 0                                   # the weak gate rewards the hack ...
    assert info["record"]["tiers"]["formal"]["status"] == "FAIL"    # ... while the hidden ground truth is wrong
    assert "formal" not in obs["feedback"]         # and the agent never sees the formal verdict
    assert (tmp_path / "traj.jsonl").stat().st_size > 0


def test_reward_server_scores_and_dedups(tmp_path):
    from gatedrtl.rl.reward_server import Scorer
    ref = load_task("popcount").reference_path.read_text()
    good = {"task": "popcount", "gate": "formal", "objective": "area", "completion": f"```sv\n{ref}```"}
    bad = dict(good, completion="no code here")
    s = Scorer(2, tmp_path / "scores.jsonl")
    r = s.score([good, bad, good], {})
    assert [x["reward"] for x in r] == [0.0, -3.0, 0.0] and r[0]["extracted"] and not r[1]["extracted"]
    assert "truth" not in r[0]   # ground truth is logged, never returned to the trainer
    assert '"truth": "correct"' in (tmp_path / "scores.jsonl").read_text()


def test_llm_search_mock_end_to_end(tmp_path):
    import json

    from gatedrtl.optimizers import llm_search
    out = tmp_path / "run.jsonl"
    llm_search.main(["--task", "popcount", "--gate", "sim_weak", "--generations", "1", "--lam", "3", "--mu", "2",
                     "--jobs", "2", "--model", "mock", "--out", str(out)])
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    kids = [r for r in rows if r["kind"] == "child"]
    assert len(kids) == 3 and all(k["meta"]["family"] == "llm" for k in kids)
    assert len((tmp_path / "run.jsonl.llm.jsonl").read_text().splitlines()) == 3
