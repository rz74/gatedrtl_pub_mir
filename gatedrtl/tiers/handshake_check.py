"""Trace checker for ``stream_handshake`` tasks (the simulation-side mirror of the formal property set)."""

from __future__ import annotations


def check(trace: list[dict], capacity: int, max_latency: int, overrides: dict | None = None) -> dict:
    overrides = overrides or {}
    viol: list[dict] = []
    accepted: list[tuple[int, int]] = []   # (cycle, data)
    delivered: list[tuple[int, int]] = []
    observed_latency = 0
    max_occ = 0

    def add(kind, c, **kw):
        if len(viol) < 20:
            viol.append({"kind": kind, "cycle": c, **kw})

    for c, r in enumerate(trace):
        if r["rst"]:
            accepted.clear()
            delivered.clear()
            continue
        if any(isinstance(r[k], str) for k in ("in_ready", "out_valid")):
            add("x_on_handshake", c, row=r)
            continue
        occ = len(accepted) - len(delivered)
        max_occ = max(max_occ, occ)
        if occ < capacity and r["in_ready"] != 1:
            add("capacity", c, occupancy=occ)
        if r["out_valid"] == 1 and occ == 0:
            add("phantom_valid", c)
        if occ > 0:
            # the oldest item must be presented within max_latency cycles of becoming the oldest
            # (accepted, or its predecessor delivered, whichever is later)
            since = max(accepted[len(delivered)][0], delivered[-1][0] if delivered else -1)
            if c - since >= max_latency and r["out_valid"] != 1:
                add("progress", c, oldest_since=since)
        # protocol: hold while stalled
        if c + 1 < len(trace) and not trace[c + 1]["rst"] and r["out_valid"] == 1 and r["out_ready"] == 0:
            n = trace[c + 1]
            if n["out_valid"] != 1 or n["out_data"] != r["out_data"]:
                add("protocol_hold", c)
        # transfers at the rising edge ending this cycle
        if r["out_valid"] == 1 and r["out_ready"] == 1:
            k = len(delivered)
            delivered.append((c, r["out_data"]))
            if k >= len(accepted):
                add("underflow", c)
            else:
                a_cycle, a_data = accepted[k]
                want = a_data ^ 1 if k == overrides.get("corrupt_item") else a_data
                if r["out_data"] != want:
                    add("data", c, item=k, expected=want, got=r["out_data"])
                if a_cycle >= c:
                    add("same_cycle_passthrough", c, item=k)
                observed_latency = max(observed_latency, c - a_cycle)
        if r["in_valid"] == 1 and r["in_ready"] == 1:
            accepted.append((c, r["in_data"]))
    return {"pass": not viol, "n_cycles": len(trace), "n_accepted": len(accepted), "n_delivered": len(delivered),
            "max_occupancy_seen": max_occ, "max_item_latency": observed_latency,
            "violations": viol[:5], "n_violations": len(viol)}
