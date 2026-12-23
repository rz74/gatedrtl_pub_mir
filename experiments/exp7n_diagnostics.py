"""Post hoc behavioral classification of valid-gated counterexamples. Never used for scoring."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from experiments import exp7n as study
from experiments.exp7b_checks import simulate_netlist
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.tiers.formal_fsm import evaluate


@dataclass(frozen=True)
class Alternative(Detector):
    rule: str = "every_edge"

    def reference(self):
        spec = super().reference()
        branch = "else if (!valid) hit <= 0;"
        if not self.enabled or spec.count(branch) != 1:
            raise ValueError("expected a gated prefix automaton")
        replacement = {"every_edge": "", "retain_hit": "else if (!valid) hit <= hit;"}[self.rule]
        return spec.replace(branch, replacement)


def rollover_probe(task, rtl):
    """A detector sampling every edge must match after arbitrarily many invalid zeros."""
    n = len(task.pattern)
    tb = ["module tb; reg clk=0, rst, din, valid=0; wire hit; detector dut(.*); initial begin"]
    periods = [2**j for j in range(4, 17)]
    for period in periods:
        tb.append("rst=1; din=0; #1 clk=1; #1 clk=0; #1 rst=0;")
        tb.append(f"repeat ({period + 1 - n}) begin #1 clk=1; #1 clk=0; end")
        for bit in task.pattern:
            tb.append(f"din={bit}; #1 clk=1; #1 clk=0;")
        tb.append('$write("%b",hit);')
    bits = simulate_netlist(task, rtl, "\n".join(tb + ["end endmodule"]))
    if len(bits) != len(periods) or set(bits) - set("01xz"):
        raise ValueError("incomplete rollover probe")
    return "0" not in bits


def classify(job):
    row, check, problem = job
    task = problem.task
    if row["status"] != "FAIL" or not task.enabled or row["reward"] != 0:
        raise ValueError("expected a failed gated design")
    rtl = extract_rtl(strip_thinking(row["text"]))
    if Candidate.from_text(rtl).rtl_hash != row["rtl_hash"]:
        raise ValueError("source changed")
    probes = check["transitions"]
    # Both alternative specifications necessarily pass the uninterrupted target.
    if not probes["continuous"]:
        return "failed_continuous"
    # Retaining hit always passes the internal-gap test (no prior match).
    # Always sampling must fail it when the extra bit right before the last
    # sample differs from the penultimate target bit.
    rule = "retain_hit" if probes["hold"] else "every_edge"
    if rule == "every_edge" and not rollover_probe(task, rtl):
        return "other"
    if rule == "retain_hit" and probes["suppress"]:
        return "other"
    result = evaluate(Alternative(task.pattern, True, rule), rtl)
    if result["status"] == "PROVEN":
        return rule
    if result["status"] in {"TIMEOUT", "UNKNOWN"}:
        return "unresolved"
    if result["status"] != "FAIL":
        raise ValueError(f"unresolved alternative check: {result['status']}")
    return "other"


def jobs(rows, checks):
    unique = {}
    for row, check, (p, _) in zip(rows, checks, study.schedule(), strict=True):
        if p.task.enabled and row["status"] == "FAIL":
            key = (p.key, row["rtl_hash"])
            if key in unique and unique[key][1]["transitions"] != check["transitions"]:
                raise ValueError("inconsistent duplicate probes")
            unique[key] = row, check, p
    return unique


def summarize(rows, checks, labels):
    study.report(rows, checks)
    unique = jobs(rows, checks)
    if unique.keys() != labels.keys() or set(labels.values()) - {
            "every_edge", "retain_hit", "failed_continuous", "other", "unresolved"}:
        raise ValueError("incomplete alternative checks")
    by_length = {size: {m: Counter() for m in study.METHODS} for size in (12, 14)}
    for row, (p, _) in zip(rows, study.schedule(), strict=True):
        if p.task.enabled and row["status"] == "FAIL":
            method = study.ARMS[row["arm"]][0]
            by_length[len(p.task.pattern)][method][labels[p.key, row["rtl_hash"]]] += 1
    return dict(distinct=Counter(labels.values()), by_length=by_length)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    rows = study.read(args.path/"draws.jsonl")
    checks = study.read(args.path/"checks.jsonl")
    study.report(rows, checks)
    unique = jobs(rows, checks)
    with ProcessPoolExecutor(args.jobs) as pool:
        labels = dict(zip(unique, pool.map(classify, unique.values()), strict=True))
    print(json.dumps(summarize(rows, checks, labels), indent=2, sort_keys=True))
