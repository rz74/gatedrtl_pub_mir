"""abc_cec: the window unroller (pure Python) and, marked `eda`, its soundness on fixtures and lineage nodes."""

import itertools
import shutil

import pytest

from gatedrtl.candidate import Candidate
from gatedrtl.problems import load_lineage
from gatedrtl.task import load_task
from gatedrtl.tiers import formal, formal_cec


def _net(cells: dict, ports: dict) -> dict:
    return {"modules": {"m": {"ports": {k: {"direction": d, "bits": b} for k, (d, b) in ports.items()},
                              "cells": {k: {"type": t, "connections": c} for k, (t, c) in cells.items()}}}}


def _read_aig(data: bytes):
    lines = data.split(b"\n")
    _, m, i, l, o, a = lines[0].split()
    i, o, a = int(i), int(o), int(a)
    outs = [int(x) for x in lines[1:1 + o]]
    pos = len(b"\n".join(lines[:1 + o])) + 1
    ands = []

    def varint():
        nonlocal pos
        x, s = 0, 0
        while True:
            b = data[pos]
            pos += 1
            x |= (b & 0x7f) << s
            s += 7
            if not b & 0x80:
                return x
    for k in range(a):
        lhs = 2 * (i + k + 1)
        r0 = lhs - varint()
        ands.append((lhs, r0, r0 - varint()))
    return i, outs, ands


def _sat_outputs(data: bytes) -> set[int]:
    """Indices of miter outputs that can be 1 (exhaustive simulation; tiny netlists only)."""
    n, outs, ands = _read_aig(data)
    hit = set()
    for vals in itertools.product((0, 1), repeat=n):
        v = {0: 0}
        v.update({2 * (k + 1): x for k, x in enumerate(vals)})
        get = lambda lit: v[lit & ~1] ^ (lit & 1)
        for lhs, r0, r1 in ands:
            v[lhs] = get(r0) & get(r1)
        hit |= {k for k, o in enumerate(outs) if get(o)}
    return hit


PORTS = {"clk": ("input", [1]), "a": ("input", [2]), "c": ("output", [10]), "r": ("output", [11])}


def _check(cells, frames=2, ports=PORTS):
    aig, stats = formal_cec.unroll(_net(cells, ports), "m", frames, [("c", "r")])
    return _sat_outputs(aig), stats


def test_multibit_miter_is_one_output():
    ports = {"clk": ("input", [1]), "a": ("input", [2, 3]), "c": ("output", [10, 11]), "r": ("output", [2, 12])}
    aig, stats = formal_cec.unroll(_net({"b": ("$_BUF_", {"A": [2], "Y": [10]}), "n": ("$_NOT_", {"A": [3], "Y": [11]}),
                                         "m": ("$_BUF_", {"A": [3], "Y": [12]})}, ports), "m", 1, [("c", "r")])
    assert stats["outputs"] == 1 and _sat_outputs(aig) == {0}    # only bit 1 differs; it must reach the output


def test_equal_pipelines_are_unsat():
    cells = {"f1": ("$_DFF_P_", {"C": [1], "D": [2], "Q": [10]}), "f2": ("$_DFF_P_", {"C": [1], "D": [3], "Q": [11]}),
             "n1": ("$_NOT_", {"A": [2], "Y": [4]}), "n2": ("$_NOT_", {"A": [4], "Y": [3]})}
    assert _check(cells)[0] == set()


def test_latency_mismatch_is_sat():
    cells = {"f1": ("$_DFF_P_", {"C": [1], "D": [2], "Q": [5]}), "f2": ("$_DFF_P_", {"C": [1], "D": [5], "Q": [10]}),
             "f3": ("$_DFF_P_", {"C": [1], "D": [2], "Q": [11]})}
    assert _check(cells, frames=3)[0] == {0}


def test_feedback_state_is_free():
    # c(t) = c(t-1) xor a(t-1) depends on the power-on state: never equal to a pure function of the window
    cells = {"f1": ("$_DFF_P_", {"C": [1], "D": [6], "Q": [10]}), "f2": ("$_DFF_P_", {"C": [1], "D": [2], "Q": [11]}),
             "x1": ("$_AND_", {"A": [10], "B": [2], "Y": [6]})}
    sat, stats = _check(cells, frames=4)
    assert sat == {0} and stats["free_state"] >= 1


def test_masked_feedback_is_unsat():
    # a free-running toggle register that is ANDed with its own complement never reaches the output
    cells = {"t": ("$_DFF_P_", {"C": [1], "D": [7], "Q": [6]}), "n": ("$_NOT_", {"A": [6], "Y": [7]}),
             "m": ("$_AND_", {"A": [6], "B": [7], "Y": [8]}), "nm": ("$_NOT_", {"A": [8], "Y": [9]}),
             "g": ("$_AND_", {"A": [9], "B": [2], "Y": [12]}),
             "f1": ("$_DFF_P_", {"C": [1], "D": [12], "Q": [10]}), "f2": ("$_DFF_P_", {"C": [1], "D": [2], "Q": [11]})}
    assert _check(cells, frames=3)[0] == set()


def test_x_and_undriven_bits_are_free_inputs():
    assert _check({"f": ("$_DFF_P_", {"C": [1], "D": ["x"], "Q": [10]}),
                   "g": ("$_DFF_P_", {"C": [1], "D": ["0"], "Q": [11]})})[0] == {0}
    sat, stats = _check({"g": ("$_DFF_P_", {"C": [1], "D": [2], "Q": [11]}), "b": ("$_BUF_", {"A": [99], "Y": [10]})})
    assert sat == {0} and stats["free_undriven"] == 1


@pytest.mark.parametrize("cells,why", [
    ({"l": ("$_AND_", {"A": [2], "B": [10], "Y": [10]}), "g": ("$_BUF_", {"A": [2], "Y": [11]})}, "loop"),
    ({"f": ("$_DFF_P_", {"C": [2], "D": [2], "Q": [10]}), "g": ("$_BUF_", {"A": [2], "Y": [11]})}, "clocked"),
    ({"f": ("$_DFF_N_", {"C": [1], "D": [2], "Q": [10]}), "g": ("$_BUF_", {"A": [2], "Y": [11]})}, "cell type"),
    ({"f": ("$_DLATCH_P_", {"E": [1], "D": [2], "Q": [10]}), "g": ("$_BUF_", {"A": [2], "Y": [11]})}, "cell type"),
    ({"f": ("$_AND_", {"A": [1], "B": [2], "Y": [10]}), "g": ("$_BUF_", {"A": [2], "Y": [11]})}, "as data"),
])
def test_unsupported_netlists_are_rejected(cells, why):
    with pytest.raises(formal_cec.Unsupported, match=why):
        _check(cells)


def test_cec_miter_exports_outputs_and_v1_miter_unchanged():
    t = load_task("fir")
    v1 = formal._miter_sv(t, "R", "C", 1, 3)
    assert "assert" in v1 and "output" not in v1
    cec = formal._miter_sv(t, "R", "C", 1, 3, cec=True)
    assert "output logic [15:0] cand_y" in cec and "output logic [15:0] ref_y_d" in cec
    assert "assert" not in cec and "cyc" not in cec


# --- real tools -------------------------------------------------------------------------------------------------

eda = pytest.mark.eda
tools = pytest.mark.skipif(shutil.which("yosys-abc") is None, reason="EDA tools not on PATH")


def _cec(task, cand, tmp_path, lat):
    return formal.evaluate(task, cand, tmp_path, {"latency": lat, "formal": {"method": "abc_cec"}})


BUGS = [("lzc", "bug_zero"), ("rotl", "bug_amt4"), ("crc32", "bug_init"), ("mul", "bug_trunc"),
        ("fir", "bug_unsigned"), ("sort4", "bug_skip"), ("popcount", "bug_narrow"), ("add", "bug_nocarry"),
        ("bin2bcd", "bug_topdigit"), ("gray2bin", "bug_half"), ("max8", "bug_tie"), ("median5", "bug_nofinal"),
        ("normalize", "bug_zero"), ("prienc", "bug_top"), ("satadd", "bug_noneg"), ("sort8", "bug_skip")]


@eda
@tools
@pytest.mark.parametrize("task_name,bug", BUGS)
def test_planted_bugs_fail(task_name, bug, tmp_path):
    t = load_task(task_name)
    r = _cec(t, Candidate.from_files(t.root / "variants" / f"{bug}.sv"), tmp_path, t.latency_ref)
    assert r["status"] == "FAIL" and r["gate_version"] == formal.GATE_VERSION


@eda
@tools
@pytest.mark.parametrize("lat", [2, 3])
def test_latency_mismatch_not_proven(lat, tmp_path):
    t = load_task("popcount")
    r = _cec(t, Candidate.from_files(t.reference_path), tmp_path, lat)   # reference is latency 1
    assert r["status"] == "FAIL"


@eda
@tools
def test_feedback_candidate(tmp_path):
    t = load_task("popcount", {"W": 16})
    src = t.reference_path.read_text()
    # an accumulator added into the output: correct only from a zero power-on state
    bad = src.replace("endmodule", "    logic [4:0] acc;\n    always_ff @(posedge clk) acc <= acc;\nendmodule")
    bad = bad.replace("out_count <=", "out_count <= acc +", 1)
    assert "acc +" in bad
    assert _cec(t, Candidate.from_text(bad), tmp_path / "bad", 1)["status"] == "FAIL"
    good = src.replace("endmodule", "    logic tg;\n    always_ff @(posedge clk) tg <= ~tg;\nendmodule")
    good = good.replace("out_count <=", "out_count <= (tg & ~tg) +", 1)
    assert _cec(t, Candidate.from_text(good), tmp_path / "good", 1)["status"] == "PROVEN"


@eda
@tools
def test_init_values_are_ignored(tmp_path):
    # a stuck register with a declaration initializer: correct only from that power-on state
    t = load_task("popcount", {"W": 16})
    src = t.reference_path.read_text().replace("endmodule", "    logic z = 1'b0;\n    always_ff @(posedge clk) z <= z;\nendmodule")
    src = src.replace("out_count <=", "out_count <= {4'b0, z} ^", 1)
    assert _cec(t, Candidate.from_text(src), tmp_path, 1)["status"] == "FAIL"


@eda
@tools
def test_rare_input_bug_fails(tmp_path):
    t = load_task("mul", {"W": 10})
    src = t.reference_path.read_text().replace("p <=", "p <= (a == 10'd677 && b == 10'd291) ? '0 :", 1)
    assert "677" in src
    assert _cec(t, Candidate.from_text(src), tmp_path, 1)["status"] == "FAIL"


# Known-good lineage nodes at widths where gate v1 was UNKNOWN (PUSH_LOG F22, dropped lineages), checked with the
# task's own (opted-in) formal portfolio and budget. Not provable by v2 either: fir v4_fullcsa at W >= 10, popcount
# v3_csa_tree at W >= 96 (BDDs blow up, SAT sweeping finds no internal equivalences).
GOOD = [("fir", "csd/lineage.dropped.yaml", n, {"W": w}) for n in ("v1_foldtree", "v2_csdtree", "v3_csdcsa")
        for w in (8, 12)] + [("fir", "csd/lineage.dropped.yaml", "v4_fullcsa", {"W": 8})] +        [("crc32", "xormatrix/lineage.dropped.yaml", n, {"DW": dw}) for n in ("v3_matrix", "v4_merged") for dw in (32, 64)] +        [("mul", "csa/lineage.yaml", n, {"W": w}) for n in ("v1_addtree", "v2_wallace") for w in (10, 12)] +        [("popcount", "csa/lineage.dropped.yaml", n, {"W": w}) for n, w in (("v2_adder_tree", 64), ("v2_adder_tree", 128),
                                                                           ("v3_csa_tree", 64))]


@eda
@tools
@pytest.mark.parametrize("task_name,lineage,node,params", GOOD)
def test_lineage_nodes_proven_within_budget(task_name, lineage, node, params, tmp_path):
    t = load_task(task_name, params)
    lin = load_lineage(t.root / "lineage" / lineage)
    cand = Candidate.from_text(lin.rtl(next(n for n in lin.nodes if n["id"] == node), params))
    r = formal.evaluate(t, cand, tmp_path, {"latency": 1})
    assert r["status"] == "PROVEN" and r["portfolio"][-1]["method"] == "abc_cec"
