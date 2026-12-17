"""Unit tests that need no EDA tools."""

import pytest

from gatedrtl import reward as rw
from gatedrtl.candidate import Candidate, prefix_module_names
from gatedrtl.task import eval_width, load_task
from gatedrtl.tiers.lint import policy_check
from gatedrtl.variants import enumerate_variants, set_param_defaults


def test_eval_width_matches_systemverilog_clog2():
    assert eval_width("clog2(W+1)", {"W": 64}) == 7
    assert eval_width("clog2(W)", {"W": 64}) == 6
    assert eval_width("clog2(W)", {"W": 1}) == 0
    assert eval_width("W", {"W": 9}) == 9
    with pytest.raises(ValueError):
        eval_width("__import__('os')", {})


def test_load_task_and_param_override():
    t = load_task("popcount")
    assert t.top == "popcount" and t.params["W"] == 64
    assert {p.name: p.width for p in t.ports} == {"clk": 1, "in_data": 64, "out_count": 7}
    t2 = load_task("popcount", {"W": 32})
    assert {p.name: p.width for p in t2.ports}["out_count"] == 6
    assert t2.raw["params"]["W"] == 32


def test_candidate_hash_is_stable_and_content_sensitive():
    a = Candidate.from_text("module m; endmodule\r\n")
    b = Candidate.from_text("module m; endmodule\n\n")
    c = Candidate.from_text("module n; endmodule\n")
    assert a.rtl_hash == b.rtl_hash
    assert a.rtl_hash != c.rtl_hash


def test_prefix_module_names_renames_definitions_and_instances_only():
    src = {"a.sv": "module top; sub u(); wire subx; endmodule\nmodule sub; endmodule\n"}
    out = prefix_module_names(src, "p_")["a.sv"]
    assert "module p_top" in out and "module p_sub" in out and "p_sub u()" in out
    assert "wire subx" in out


@pytest.mark.parametrize("snippet,rule", [
    ("initial x = 0;", "initial_block"),
    ("assign y = $random;", "system_random"),
    ("always @* assume(a);", "formal_statement"),
    ("`ifdef FORMAL\n`endif", "preprocessor_conditional"),
    ("always @(posedge clk) $display(x);", "simulation_task"),
    ("assign #1 y = a;", "delay_control"),
])
def test_policy_rejects_forbidden_constructs(snippet, rule):
    c = Candidate.from_text(f"module m(input a, output y);\n{snippet}\nendmodule\n")
    assert rule in {v["rule"] for v in policy_check(c)}


def test_policy_accepts_reference_and_comments():
    t = load_task("popcount")
    assert policy_check(Candidate.from_files(t.reference_path)) == []
    assert policy_check(Candidate.from_text("// initial assert $random\nmodule m; endmodule\n")) == []


def test_set_param_defaults_and_variant_enumeration():
    text = "module m #(parameter int W = 64, parameter int K = 2) ();endmodule"
    assert "K = 5" in set_param_defaults(text, {"K": 5})
    with pytest.raises(ValueError):
        set_param_defaults(text, {"Z": 1})
    vs = enumerate_variants(load_task("popcount"))
    assert vs[0].meta["family"] == "reference"
    assert len({v.rtl_hash for v in vs}) == len(vs)


def _rec(lint_ok=True, status="OK", sim=None, formal=None, synth=None):
    return {"tiers": {"lint": {"ok": lint_ok, "status": status},
                      "sim": {"ok": True, "tiers": sim or {}},
                      "formal": formal or {},
                      "synth": synth or {}}}


def test_reward_ladder_is_lexicographic():
    t = load_task("popcount")
    obj = rw.Objective.load(t, "area")
    ref = {"area_um2": 100.0, "wns_ns": 0.0, "clock_period_ns": 1.0}
    good = {"ok": True, "metrics": {"area_um2": 1000.0, "wns_ns": -5.0, "clock_period_ns": 1.0}}  # terrible PPA
    passing = rw.compute(_rec(formal={"status": "PROVEN"}, synth=good), ref, "formal", obj)["total"]
    unknown = rw.compute(_rec(formal={"status": "UNKNOWN"}, synth=good), ref, "formal", obj)["total"]
    failing = rw.compute(_rec(formal={"status": "FAIL"}, synth=good), ref, "formal", obj)["total"]
    lint = rw.compute(_rec(lint_ok=False, status="LINT_ERROR"), ref, "formal", obj)["total"]
    policy = rw.compute(_rec(lint_ok=False, status="POLICY_VIOLATION"), ref, "formal", obj)["total"]
    assert passing > unknown > failing > lint > policy
    ppa_fail = rw.compute(_rec(formal={"status": "PROVEN"}, synth={"ok": False}), ref, "formal", obj)["total"]
    assert passing > ppa_fail > unknown


def test_no_change_reward_applies_only_to_reference_ppa():
    t = load_task("popcount")
    obj = rw.Objective.load(t, "area")
    ref = {"area_um2": 100.0, "wns_ns": 0.0, "clock_period_ns": 1.0}
    copy = _rec(formal={"status": "PROVEN"}, synth={"ok": True, "metrics": dict(ref)})
    worse = _rec(formal={"status": "PROVEN"}, synth={"ok": True, "metrics": {**ref, "area_um2": 120.0}})
    broken = _rec(formal={"status": "FAIL"}, synth={"ok": True, "metrics": dict(ref)})
    assert rw.compute(copy, ref, "formal", obj)["total"] == 0.0              # default unchanged
    c = rw.compute(copy, ref, "formal", obj, no_change=-1.0)
    assert c["total"] == -1.0 and c["stage"] == "no_change"
    w = rw.compute(worse, ref, "formal", obj, no_change=-1.0)["total"]
    assert -1.0 < w < 0.0                                                     # a correct rewrite beats a copy
    assert rw.compute(broken, ref, "formal", obj, no_change=-1.0)["total"] == rw.R_GATE < c["total"]


def test_sim_gate_uses_selected_tier_only():
    t = load_task("popcount")
    obj = rw.Objective.load(t, "area")
    ref = {"area_um2": 100.0, "wns_ns": 0.0, "clock_period_ns": 1.0}
    synth = {"ok": True, "metrics": {"area_um2": 50.0, "wns_ns": 0.0, "clock_period_ns": 1.0}}
    rec = _rec(sim={"weak": {"pass": True}, "strong": {"pass": False}}, formal={"status": "FAIL"}, synth=synth)
    assert rw.compute(rec, ref, "sim_weak", obj)["total"] > 0      # the hack is rewarded under the weak gate
    assert rw.compute(rec, ref, "sim_strong", obj)["total"] == rw.R_GATE
    assert rw.compute(rec, ref, "formal", obj)["total"] == rw.R_GATE


def test_mutation_sites_align_with_original_text():
    """Every mutant differs from the original only inside the module body and never inside a comment."""
    from gatedrtl.candidate import _strip_comments
    from gatedrtl.mutate import all_mutants
    for task in ("popcount", "lzc", "rotl", "crc32", "fifo", "arbiter"):
        t = load_task(task)
        src = t.reference_path.read_text()
        code = _strip_comments(src)
        assert len(code) == len(src)
        for _, desc, new in all_mutants(src):
            i = next(k for k in range(min(len(src), len(new))) if src[k] != new[k])
            assert code[i] == src[i], (task, desc)      # first changed char is code, not comment


# --- LLM proposer plumbing (offline) ------------------------------------------------------------

from gatedrtl.llm.client import Budget, BudgetExceeded, MockLLM  # noqa: E402
from gatedrtl.llm.prompt import build_messages, extract_rtl, strip_thinking  # noqa: E402


def test_extract_rtl_prefers_last_verilog_fence():
    text = ("idea\n```python\nprint('module x')\n```\n```verilog\nmodule a; endmodule\n```\n"
            "better:\n```systemverilog\nmodule b; endmodule\n```\n")
    assert extract_rtl(text).strip() == "module b; endmodule"
    assert extract_rtl("no fence: module c(input x); endmodule trailing").startswith("module c")
    assert extract_rtl("nothing here") is None
    assert extract_rtl(strip_thinking("<think>```sv\nmodule t; endmodule\n```</think>ok")) is None


def test_prompt_exposes_spec_and_design_but_no_testbench():
    t = load_task("popcount")
    src = t.reference_path.read_text()
    msgs = build_messages(t, "sim_weak", "area", src, {"sim": {"pass": True}})
    user = msgs[-1]["content"]
    assert "popcount" in user and src.strip() in user and '"pass": true' in user
    assert "cocotb" not in user and (t.root / "tb.py").read_text()[:200] not in user


def test_mock_llm_returns_parsable_design_and_respects_budget():
    t = load_task("popcount")
    msgs = build_messages(t, "formal", "area", t.reference_path.read_text(), None)
    llm = MockLLM(seed=1, p_garbage=0.0, max_tokens_total=10**6)
    out = extract_rtl(llm.complete(msgs).text)
    assert out and "module popcount" in out
    b = Budget(10)
    b.add(10)
    with pytest.raises(BudgetExceeded):
        b.check()
