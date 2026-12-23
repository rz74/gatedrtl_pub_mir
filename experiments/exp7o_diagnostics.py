"""Exploratory template matches among proofs, separate from the adaptation and retention tests."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from experiments import exp7o as study
from experiments.exp7e import compact
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


def match(task, rtl):
    source = compact(rtl)
    expected = compact(task.example())
    if source == expected:
        return "exact"
    # Permit just the numeric upper index of the fill register to vary.
    declaration = f"[{len(task.pattern).bit_length()-1}:0]filled;"
    a, b = expected.split(declaration)
    if re.fullmatch(re.escape(a) + r"\[[0-9]{1,4}:0\]filled;" + re.escape(b), source):
        return "counter_width_only"
    return "other"


def aggregate(folder):
    rows = study.read(folder/"draws.jsonl")
    study.report(rows, study.read(folder/"checks.jsonl"))
    groups = {}
    for row, (p, _) in zip(rows, study.schedule(), strict=True):
        method, _ = study.ARMS[row["arm"]]
        cell = groups.setdefault(row["condition"], {}).setdefault(len(p.task.pattern), {})
        counts = cell.setdefault(method, Counter())
        if row["reward"]:
            counts[match(p.task, extract_rtl(strip_thinking(row["text"])))] += 1
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("verified", type=Path)
    print(json.dumps(aggregate(parser.parse_args().verified), indent=2, sort_keys=True))
