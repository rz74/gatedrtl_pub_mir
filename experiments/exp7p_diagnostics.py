"""Exploratory source matches to the demonstrated branch and a single output edit."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from experiments import exp7p as study
from experiments.exp7e import compact
from gatedrtl.fsm import Detector
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


def match(word, rtl):
    template = Detector(word, enabled=True).example()
    branch = "else if (!valid) hit <= 0;"
    if template.count(branch) != 1:
        raise ValueError("training template changed")
    variant = template.replace(branch, "else if (!valid) hit <= hit;")
    return {compact(template): "hold_clear", compact(variant): "hold_keep"}.get(compact(rtl))


def counts(cases):
    groups = defaultdict(dict)
    sources = {r: Counter() for r in study.RULES}
    for word, row, check in cases:
        rtl = extract_rtl(strip_thinking(row["text"])) if row["status"] != "NO_CODE" else ""
        label = match(word, rtl)
        if label and label != check["behavior"]:
            raise ValueError("template match lacks confirming proof")
        rule = row["condition"]
        sources[rule][label or "other"] += 1
        groups[word, row["seed"], row["draw"]][rule] = label
    expected = {r: "hold_" + r.split("_")[1] for r in study.RULES}
    if any(set(g) != set(expected) for g in groups.values()):
        raise ValueError("incomplete matched set")
    return dict(sources=sources, sets=len(groups), output_edit_only=sum(g == expected for g in groups.values()))


def aggregate(folder):
    rows, checks = [study.read(folder/name) for name in ("draws.jsonl", "checks.jsonl")]
    study.report(rows, checks)
    cells = defaultdict(list)
    for r, c, (p, _) in zip(rows, checks, study.schedule(), strict=True):
        method, _ = study.ARMS[r["arm"]]
        cells[method, len(p.task.pattern)].append((p.task.pattern, r, c))
    return {m: {n: counts(v) for (method, n), v in cells.items() if method == m} for m in study.METHODS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("verified", type=Path)
    print(json.dumps(aggregate(parser.parse_args().verified), indent=2, sort_keys=True))
