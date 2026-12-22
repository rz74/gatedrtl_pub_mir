import pytest

from gatedrtl.fsm import Detector, messages
from gatedrtl.tiers import formal_fsm as gate

T = Detector("101")


def test_prompt_and_pattern():
    for bad in ("", "2", "11\n", "1" * 33):
        with pytest.raises(ValueError):
            Detector(bad)
    text = messages(T)[0]["content"]
    assert "101" in text and "rst" in text and "overlapping" in text
    assert "always" not in text and "endmodule" not in text


@pytest.mark.parametrize("extra", ["assume(0);", "(* blackbox *)", "initial hit=0;", "`include \"env.sv\"",
                                   "module gold; endmodule", "assign hit=miter.expected;", "hit='x;"])
def test_policy(extra):
    assert gate.evaluate(T, T.example().replace("endmodule", extra + "\nendmodule"))["status"] == "REJECTED"


@pytest.mark.parametrize("status", ["ERROR", "TIMEOUT", "UNKNOWN", "BOUNDED_PASS", "FAIL", "REJECTED"])
def test_fail_closed(monkeypatch, status):
    monkeypatch.setattr(gate, "_check", lambda *args: (status, "injected"))
    assert gate.evaluate(T, T.example())["reward"] == 0


@pytest.mark.eda
@pytest.mark.parametrize("p", ["0", "1", "0000", "101", "01010", "10111011001"])
def test_independent_shift_register(p):
    t = Detector(p)
    r = gate.evaluate(t, t.example())
    assert r["status"] == "PROVEN" and r["reward"] == 1, r


@pytest.mark.eda
def test_overlap_and_bounded():
    # 10101 must produce two hits. The mutant restarts on a match.
    bad = T.reference().replace("gold", "detector").replace("q <= 2'd1; hit <= 1'b1", "q <= 2'd0; hit <= 1'b1")
    r = gate.evaluate(T, bad, depth=5)
    assert r["status"] == "BOUNDED_PASS" and r["reward"] == 0, r
    r = gate.evaluate(T, bad)
    assert r["status"] == "FAIL" and r["reward"] == 0 and r["cex"]["reset"][0] == 1, r


@pytest.mark.eda
@pytest.mark.parametrize("old,new", [
    ("if (rst)", "if (1'b0)"),  # missing reset
    ("((history << 1) | din) ==", "history =="),  # one edge late
    ("hit <= 0", "hit <= 1"),  # first reset output
    ("3'b101", "3'b110"),
    ("hit <= 0", "hit <= (filled == 3)"),  # reset after activity
])
def test_counterexamples(old, new):
    r = gate.evaluate(T, T.example().replace(old, new))
    assert r["status"] == "FAIL" and r["reward"] == 0, r


@pytest.mark.eda
@pytest.mark.parametrize("old,new", [
    ("posedge", "negedge"), ("posedge clk", "posedge clk or posedge rst"),
    ("posedge clk", "posedge din"), ("filled;", "filled = 0;"),
    ("input logic clk", "input logic extra, clk"), ("history << 1", "history << clk"),
    ("endmodule", "assign rst = 0; endmodule"),
])
def test_reject_unsupported_circuits(old, new):
    r = gate.evaluate(T, T.example().replace(old, new))
    assert r["status"] == "REJECTED", r


@pytest.mark.eda
def test_recurrent_reset_and_feedthrough():
    # Combinational rst gating loses a valid hit as soon as the next reset is presented.
    t = Detector("1")
    rtl = t.header + """
      logic q;
      always_ff @(posedge clk) q <= rst ? 0 : din;
      assign hit = q && !rst;
    endmodule"""
    r = gate.evaluate(t, rtl)
    assert r["status"] == "FAIL" and 1 in r["cex"]["reset"][2:], r


def test_manifest_isolation():
    from collections import Counter
    from gatedrtl.fsm import fingerprint, orbit, suite

    rows = suite()
    assert fingerprint() == "6e3c952dde15f67937adc1c1a96dba210f47f90dd630e349b8fa2b720d110eb2"
    assert len({r.key for r in rows}) == len({messages(r.task)[0]["content"] for r in rows}) == 768
    assert Counter(r.split for r in rows) == dict(train=384, cal=96, test=192, extra=64, transfer=32)
    owners = {}
    for r in rows:
        assert (r.split == "transfer") != isinstance(r.task, Detector)
        if isinstance(r.task, Detector):
            key = orbit(r.task.pattern)
            assert owners.setdefault(key, r.split) == r.split
    assert len(owners) == 368


def test_oracle():
    from experiments.fsm_oracle import oracle
    from gatedrtl.fsm import Counter

    seq = [(0, int(b), 1) for b in "10101"]
    assert list(oracle(T, seq)) == [0, 0, 1, 0, 1]
    assert list(oracle(Detector("101", True), seq[:3] + [(0, 0, 0)] + seq[3:])) == [0, 0, 1, 0, 0, 1]
    assert list(oracle(Counter(2, 2), [(0, int(b), 1) for b in "11100"])) == [0, 1, 1, 0, 0]


@pytest.mark.eda
def test_transfer_and_valid():
    from gatedrtl.fsm import Counter

    for t in (Counter(5, 3), Detector("001", True)):
        assert gate.evaluate(t, t.example())["status"] == "PROVEN"
    assert gate.evaluate(t, t.example().replace("!valid", "1'b0"))["status"] == "FAIL"


@pytest.mark.eda
@pytest.mark.parametrize("p, enabled", [("00011101", False), ("1010101010", True), ("1100011001111", False)])
def test_explicit_transition_tables(p, enabled):
    # Ordinary case statements can be converted to memory reads by Yosys proc_rom.
    t = Detector(p, enabled)
    rtl = t.reference().replace("gold", "detector")
    assert gate.evaluate(t, rtl)["status"] == "PROVEN"


@pytest.mark.eda
def test_output_witness_reconstruction():
    # The final nonblocking assignment overrides even reset, leaving hit unconstrained.
    t = Detector("0110110101100")
    rtl = t.example().replace("  end\nendmodule", "    hit <= hit;\n  end\nendmodule")
    assert "hit <= hit" in rtl
    r = gate.evaluate(t, rtl)
    assert r["status"] == "FAIL" and r["reward"] == 0
    assert gate._lost_output_witness(r["original_error"])
    c = r["cex"]
    assert c["reset"][0] == 1 and c["started"][0] == 0
    assert any(s == 1 and a == 1 and e == 0 for s, a, e in zip(c["started"], c["actual"], c["expected"]))


def test_output_recovery_fails_closed(monkeypatch):
    detail = ("Yosys witness signal mismatch for actual[0]: signal not found in design\n"
              "ERROR: engine_0: Could not determine aigsmt status.\n"
              "engine_0 (abc pdr) returned FAIL\nDONE (ERROR, rc=16)")
    attempts = []
    monkeypatch.setattr(gate, "_confirm_failure", lambda *args: attempts.append(1))
    for d, depth in [(detail, 24), (detail.replace("actual", "other"), None),
                     (detail.replace("FAIL", "UNKNOWN"), None), (detail, None)]:
        monkeypatch.setattr(gate, "_check", lambda *args: ("ERROR", d))
        r = gate.evaluate(T, T.example(), depth=depth)
        assert r["status"] == "ERROR" and r["reward"] == 0
    assert attempts == [1]


def test_no_recovery_without_two_failures_and_binary_mismatch(tmp_path, monkeypatch):
    from types import SimpleNamespace

    (tmp_path/"fsm.sby").write_text("mode prove\nabc pdr\n")
    a = "engine_0 (abc pdr) returned FAIL\nDONE (FAIL, rc=2)"
    b = "engine_0 (smtbmc yices) returned FAIL for basecase\nDONE (FAIL, rc=2)"
    passed = "DONE (PASS, rc=0)"
    trace = tmp_path/"smt_retry/engine_0/trace.vcd"
    trace.parent.mkdir(parents=True)
    trace.touch()
    for first, second, actual in [(passed, b, 1), (a, passed, 1), (a, b, None), (a, b, 0)]:
        messages = iter([first, second])

        def fake_run(*args, **kwargs):
            text = next(messages)
            return SimpleNamespace(stdout=text, timed_out=False, returncode=0 if text == passed else 2)

        monkeypatch.setattr(gate, "run", fake_run)
        monkeypatch.setattr(gate.vcd, "parse", lambda path: {
            "m.reset": [1, 0], "m.started": [0, 1], "m.actual": [1, actual], "m.expected": [0, 0]})
        assert gate._confirm_failure(tmp_path, 10) is None
