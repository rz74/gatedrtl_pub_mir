"""Recompute aggregate tables from a verified Exp 7c run without publishing responses."""
import argparse
import json
from collections import Counter
from pathlib import Path

from experiments.exp7b import DECIDED
from experiments.exp7b_checks import simulate_netlist
from experiments.exp7b_words import selectivity
from experiments.fsm_oracle import oracle
from experiments.exp7c import ARMS, analyze, diagnostics, read, schedule
from gatedrtl.candidate import Candidate
from gatedrtl.llm.prompt import extract_rtl, strip_thinking

PROBES = ("exact", "last_bit", "neighbors", "all_vectors")


def paired_counts(rows, checks):
    """Count paired outcomes in a fixed arm order, including draws without extractable code."""
    counts = {field: Counter() for field in ("decisive", *PROBES)}
    if len(rows) != len(checks) or len(rows) % 2:
        raise ValueError("incomplete pair")
    for i in range(0, len(rows), 2):
        outcomes = {}
        for r, c in zip(rows[i:i+2], checks[i:i+2], strict=True):
            if any(c[k] != r[k] for k in ("arm", "key", "draw", "status")):
                raise ValueError("misaligned check")
            if (r["key"], r["draw"]) != (rows[i]["key"], rows[i]["draw"]):
                raise ValueError("unmatched draws")
            decided = r["status"] in DECIDED
            flags = [decided] + [c[k] if decided else False for k in PROBES]
            if any(b and not a for a, b in zip(flags, flags[1:])):
                raise ValueError("inconsistent probes")
            outcomes[r["arm"]] = flags
        if set(outcomes) != set(ARMS):
            raise ValueError("missing arm")
        for j, field in enumerate(counts):
            passed = [a for a in ARMS if outcomes[a][j]]
            label = passed[0] if len(passed) == 1 else ("both" if passed else "neither")
            counts[field][label] += 1
    return counts


def context_checks(task, rtl):
    """Post hoc test of earlier samples and incomplete words. Reset before each stream."""
    word = task.pattern
    pins = ", ".join(f".{p}({p})" for p in task.inputs + ["hit"])
    streams = {"target": word, "after_zero": "0"+word, "after_one": "1"+word, "drop_first": word[1:]}
    outcomes = {}
    for name, stream in streams.items():
        vectors = [(1, 0, 1)] + [(0, int(b), 1) for b in stream]
        tb = f"module tb; reg clk=0, rst, din, valid=1; wire hit; detector dut({pins}); initial begin\n"
        for rst, bit, _ in vectors:
            tb += (f"rst={rst}; din={bit}; #1 clk=1; #1 "
                   '$write("%b", hit); clk=0; #1;\n')
        actual = simulate_netlist(task, rtl, tb + "end endmodule")
        expected = "".join(map(str, oracle(task, vectors)))
        if len(actual) != len(expected) or set(actual) - set("01"):
            raise ValueError("incomplete context probe")
        outcomes[name] = actual == expected
    return outcomes


def census(rows, checks):
    """Exploratory word enumeration, separate from the proof decision and timing probes."""
    freq = {arm: Counter() for arm in ARMS}
    context = {arm: Counter() for arm in ARMS}
    for r, c, (p, _) in zip(rows, checks, schedule(), strict=True):
        if not c.get("exact"):
            continue
        rtl = extract_rtl(strip_thinking(r["text"]))
        if Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
            raise ValueError("RTL changed")
        result = selectivity(p.task, rtl)
        # Enumeration counts only single pulses on the final edge. Earlier false hits
        # also fail the timing probe, even if the last edge is quiet.
        label = f"{result['exact_pulses']}/{result['words']}"
        freq[r["arm"]][label] += 1
        if c["neighbors"]:
            outcomes = context_checks(p.task, rtl)
            for k, passed in outcomes.items():
                context[r["arm"]][k] += passed
    return freq, context


def report(folder, enumerate_words=False):
    rows = read(folder / "draws.jsonl")
    checks = read(folder / "checks.jsonl")
    frozen = json.loads((folder / "report.json").read_text())
    data = analyze(rows)
    data["diagnostics"] = diagnostics(rows, checks)
    if data != {k: v for k, v in frozen.items() if k != "recovered"}:
        raise ValueError("analysis changed")
    data["paired_counts"] = paired_counts(rows, checks)
    data["cell_probes"] = {}
    for cell in sorted({r["cell"] for r in rows}):
        pairs = [(r, c) for r, c in zip(rows, checks, strict=True) if r["cell"] == cell]
        a, b = zip(*pairs)
        data["cell_probes"][cell] = diagnostics(a, b)
    if enumerate_words:
        data["exploratory_word_counts"], data["exploratory_context_passes"] = census(rows, checks)
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--enumerate-words", action="store_true")
    args = ap.parse_args()
    print(json.dumps(report(args.folder, args.enumerate_words), indent=2, sort_keys=True))
