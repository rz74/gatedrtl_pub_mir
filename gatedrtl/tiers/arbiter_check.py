"""Trace checker for ``arbiter`` tasks (simulation mirror of the formal property set)."""

from __future__ import annotations


def check(trace: list[dict], n: int, max_wait: int, overrides: dict | None = None) -> dict:
    overrides = overrides or {}
    viol: list[dict] = []
    wait = [0] * n          # cycles request i has been continuously pending (including the current cycle)
    grants = [0] * n

    def add(kind, c, **kw):
        if len(viol) < 20:
            viol.append({"kind": kind, "cycle": c, **kw})

    for c, r in enumerate(trace):
        if r["rst"]:
            wait = [0] * n
            continue
        g, q = r["grant"], r["req"]
        if isinstance(g, str):
            add("x_on_grant", c)
            continue
        if g & (g - 1):
            add("multiple_grants", c, grant=g)
        if g & ~q:
            add("grant_without_request", c, grant=g, req=q)
        if q and not g:
            add("not_work_conserving", c, req=q)
        if overrides.get("forbid_grant_index") is not None and (g >> overrides["forbid_grant_index"]) & 1:
            add("impossible_expectation", c)
        for i in range(n):
            if (q >> i) & 1:
                wait[i] += 1
                if (g >> i) & 1:
                    grants[i] += 1
                    wait[i] = 0
                elif wait[i] >= max_wait:
                    add("starvation", c, requester=i, waited=wait[i])
            else:
                wait[i] = 0
    return {"pass": not viol, "n_cycles": len(trace), "grants_per_requester": grants,
            "violations": viol[:5], "n_violations": len(viol)}
