"""Unit tests for the simulation-side trace checkers, driven by tiny Python models of correct and buggy designs."""

import random

from gatedrtl.tiers import arbiter_check, handshake_check


# ---- FIFO model ----------------------------------------------------------------------------------------------

def fifo_trace(depth=4, cycles=400, p_valid=0.6, p_ready=0.5, bug=None, seed=1):
    """Cycle model of a fall-through FIFO with the harness's source/sink behavior."""
    rng = random.Random(seed)
    store, trace, holding = [], [], None
    for c in range(cycles):
        rst = c < 2
        if rst:
            store, holding = [], None
        if holding is None and not rst and rng.random() < p_valid:
            holding = rng.getrandbits(8)
        cap = depth - 1 if bug == "cap" else depth
        in_ready = int(len(store) < cap) if not rst else 0
        out_valid = int(bool(store)) and not rst
        out_ready = int(rng.random() < p_ready)
        row = {"rst": int(rst), "in_valid": int(holding is not None), "in_ready": in_ready,
               "in_data": holding if holding is not None else 0, "out_valid": int(out_valid),
               "out_ready": out_ready, "out_data": store[0] if store else 0}
        trace.append(row)
        if not rst:
            popped = out_valid and (out_ready or bug == "noready")
            if popped:
                store.pop(0)
            if holding is not None and in_ready:
                store.append(holding)
                holding = None
    return trace


def test_fifo_checker_accepts_correct_model():
    r = handshake_check.check(fifo_trace(), capacity=4, max_latency=2)
    assert r["pass"], r["violations"]
    assert r["n_delivered"] > 50


def test_fifo_checker_flags_capacity_bug_only_under_backpressure():
    assert not handshake_check.check(fifo_trace(bug="cap", p_ready=0.2), 4, 2)["pass"]
    # sparse traffic into an always-ready sink never fills the FIFO: the weak-testbench blind spot
    assert handshake_check.check(fifo_trace(bug="cap", p_valid=0.3, p_ready=1.0), 4, 2)["pass"]


def test_fifo_checker_flags_dropped_items():
    r = handshake_check.check(fifo_trace(bug="noready", p_ready=0.5), 4, 2)
    assert not r["pass"]
    assert {v["kind"] for v in r["violations"]} & {"data", "protocol_hold"}


def test_fifo_checker_impossible_override():
    r = handshake_check.check(fifo_trace(), 4, 2, overrides={"corrupt_item": 3})
    assert not r["pass"] and r["violations"][0]["kind"] == "data"


# ---- arbiter model -------------------------------------------------------------------------------------------

def arb_trace(n=4, cycles=300, fair=True, seed=2):
    rng = random.Random(seed)
    last, req, trace = n - 1, 0, []
    for c in range(cycles):
        rst = c < 2
        for i in range(n):
            if i in (0, 1) or rng.random() < 0.3:     # requesters 0,1 always want service
                req |= 1 << i
        if rst:
            req = 0
        g = 0
        if req:
            order = [(last + 1 + k) % n for k in range(n)] if fair else list(range(n))
            i = next(i for i in order if (req >> i) & 1)
            g = 1 << i
            last = i
        trace.append({"rst": int(rst), "req": req, "grant": g})
        if not rst:
            req &= ~g
    return trace


def test_arbiter_checker_accepts_round_robin():
    r = arbiter_check.check(arb_trace(), n=4, max_wait=4)
    assert r["pass"], r["violations"]
    assert all(x > 0 for x in r["grants_per_requester"])


def test_arbiter_checker_flags_starvation_of_fixed_priority():
    r = arbiter_check.check(arb_trace(fair=False), n=4, max_wait=4)
    assert not r["pass"]
    assert r["violations"][0]["kind"] == "starvation"


def test_arbiter_checker_safety():
    t = [{"rst": 0, "req": 0b0011, "grant": 0b0011}, {"rst": 0, "req": 0b0001, "grant": 0b0010},
         {"rst": 0, "req": 0b0100, "grant": 0}]
    kinds = {v["kind"] for v in arbiter_check.check(t, 4, 4)["violations"]}
    assert kinds == {"multiple_grants", "grant_without_request", "not_work_conserving"}


# ---- stream tasks with input history (FIR) ---------------------------------------------------------------------

def test_history_check_trace_infers_latency_and_skips_unfilled_window():
    from gatedrtl.task import load_task
    from gatedrtl.tiers.sim import check_trace
    t = load_task("fir")
    golden = t.golden()
    rng = random.Random(0)
    stim = [{"x": rng.getrandbits(8)} for _ in range(60)]
    # a correct latency-2 design: trace[k + L - 1] = golden(window ending at k); garbage while the window fills
    L = 2
    trace = [{"y": 0xDEAD} for _ in range(len(stim) + 8)]
    for k in range(t.history, len(stim)):
        trace[k + L - 1] = {"y": golden(stim[k - t.history:k + 1], W=8)}
    r = check_trace(t, stim, trace, {})
    assert r["pass"] and r["latency"] == 2
    trace[30 + L - 1] = {"y": (trace[30 + L - 1]["y"] + 1) & 0xFFFF}   # one wrong output
    r = check_trace(t, stim, trace, {})
    assert not r["pass"] and r["n_mismatch"] == 1 and r["failing"][0]["cycle"] == 30
