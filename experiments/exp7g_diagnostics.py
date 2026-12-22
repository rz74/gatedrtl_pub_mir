"""Aggregate the frozen comparison and separate exploratory summaries. No source text is exported."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from experiments.exp7e import compact
from experiments.exp7f_diagnostics import classify
from gatedrtl.fsm import Detector
from experiments.exp7g import ARMS, GROUP, METHODS, read, report, schedule, training_check
from gatedrtl.candidate import Candidate
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


def fixed_thirteen(task, rtl):
    """Match the complete 13-bit demonstration with the requested digits, allowing any fill width."""
    code = compact(rtl)
    before, after = compact(Detector("1"*13).example()).replace(
        "'b"+"1"*13, "'b"+task.pattern).split("[3:0]filled;")
    match = re.fullmatch(re.escape(before)+r"\[([0-9]{1,4}):0\]filled;"+re.escape(after), code)
    return int(match[1])+1 if match else None


def summarize(rows):
    groups = defaultdict(list)
    first = Counter()
    templates = Counter()
    fixed = Counter()
    proven_fixed = Counter()
    for r, p in rows:
        groups[r["key"], r["seed"]].append(r["reward"])
        first[p.task.pattern[0]] += r["reward"]
        if r["status"] != "NO_CODE":
            rtl = extract_rtl(strip_thinking(r["text"]))
            if Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
                raise ValueError("source changed")
            label = classify(p.task, rtl)
            templates[label] += 1
            width = fixed_thirteen(p.task, rtl)
            if width is not None:
                fixed[width] += 1
                if r["reward"]:
                    proven_fixed[width] += 1
        else:
            templates["no_code"] += 1
    if any(len(g) != GROUP for g in groups.values()):
        raise ValueError("partial group")
    return dict(attempts=len(rows), groups=len(groups), mixed=sum(0 < sum(g) < GROUP for g in groups.values()),
                solved=sum(any(g) for g in groups.values()), proofs_by_first_bit=first, templates=templates,
                fixed_13_by_fill_width=fixed, proven_fixed_13_by_fill_width=proven_fixed,
                status=Counter(r["status"] for r, _ in rows))


def paired_counts(rows, left, right):
    by_pattern = Counter()
    for r in rows:
        method, _ = ARMS[r["arm"]]
        if r["split"] == "primary" and method in (left, right):
            by_pattern[r["key"]] += r["reward"] * (1 if method == right else -1)
    return dict(improved=sum(v > 0 for v in by_pattern.values()), tied=sum(v == 0 for v in by_pattern.values()),
                worse=sum(v < 0 for v in by_pattern.values()))


def aggregate(root):
    d = root/"verified"
    rows = read(d/"draws.jsonl")
    results = report(rows, read(d/"checks.jsonl"))
    groups = {m: defaultdict(list) for m in METHODS}
    for r, (p, _) in zip(rows, schedule(), strict=True):
        method, _ = ARMS[r["arm"]]
        groups[method][len(p.task.pattern)].append((r, p))
    by_length = {m: {n: summarize(part) for n, part in group.items()} for m, group in groups.items()}
    counts = {f"{b}_minus_{a}": paired_counts(rows, a, b)
              for a, b in [("frozen", "grpo"), ("sft", "grpo"), ("frozen", "sft")]}
    train = {}
    for arm, (method, seed) in ARMS.items():
        if method == "frozen":
            continue
        stats = training_check(root/arm, method, seed)
        if method == "grpo":
            samples = read(root/arm/"scores.jsonl")
            q = len(samples)//4
            stats.update(quarter_proofs=[sum(r["reward"] for r in samples[i:i+q]) for i in range(0, len(samples), q)],
                         witness_recoveries=sum("original_error" in r for r in samples))
        train[arm] = stats
    return dict(results=results, training=train, descriptive=dict(by_length=by_length, primary_counts=counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    print(json.dumps(aggregate(parser.parse_args().root), indent=2, sort_keys=True))
