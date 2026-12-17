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
