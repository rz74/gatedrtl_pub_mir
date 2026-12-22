"""Exploratory template checks. No output rewriting or changes to proof credit."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from experiments.exp7e import ARMS, CELL, SPLITS, compact, read, report, schedule, training
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


def template_class(task, rtl, train_words):
    """Compare to the demonstrated syntax with only the pattern digits variable."""
    target = task.pattern
    before, after = compact(task.example()).split("'b" + target)
    match = re.fullmatch(re.escape(before + "'b") + "([01]+)" + re.escape(after), compact(rtl))
    if match is None:
        return "other"
    word = match.group(1)
    if word == target:
        return "exact"
    if len(word) != len(target):
        return "wrong_digit_count"
    if word in train_words:
        return "different_training_word"
    return "different_other_word"


def width_class(task, rtl):
    """Classify a unique binary equality against the requested word, excluding comments."""
    code = re.sub(r"//[^\n]*|/\*.*?\*/", " ", rtl, flags=re.S)
    matches = re.findall(r"==([0-9]+)'[bB]([01_]+)\b", compact(code))
    if len(matches) != 1:
        return "no_unique_binary_equality"
    width, digits = matches[0]
    n = int(width) if len(width) <= 3 else -1
    if digits.replace("_", "") != task.pattern:
        return "different_digits"
    if n == len(task.pattern):
        return "correct_digits_and_width"
    if n in (10, 11):
        standard = Detector("1"*n).example().replace("'b"+"1"*n, "'b"+task.pattern)
        if compact(standard) == compact(rtl):
            return "correct_digits_wrong_training_template_width"
    return "correct_digits_other_wrong_width"


def diagnostics(rows, checks):
    # Require a valid main analysis before describing any output.
    report(rows, checks)
    words = {p.task.pattern for p in training(CELL).values()}
    groups = {s: {a: dict(template=Counter(), correct_template_by_status=Counter(),
                          equality_by_status={},
                          proofs_per_prompt=Counter()) for a in ARMS} for s in SPLITS}
    prompts = Counter()
    for r, (p, _) in zip(rows, schedule(), strict=True):
        group = groups[p.split][r["arm"]]
        prompts[p.split, r["arm"], p.key] += r["reward"]
        if r["status"] == "NO_CODE":
            label = "no_code"
        else:
            rtl = extract_rtl(strip_thinking(r["text"]))
            if Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
                raise ValueError("changed RTL")
            label = template_class(p.task, rtl, words)
            hist = group["equality_by_status"].setdefault(r["status"], Counter())
            hist[width_class(p.task, rtl)] += 1
        group["template"][label] += 1
        if label == "exact":
            group["correct_template_by_status"][r["status"]] += 1
    for (split, arm, _), n in prompts.items():
        groups[split][arm]["proofs_per_prompt"][n] += 1
    return groups


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    path = ap.parse_args().folder
    data = diagnostics(read(path/"draws.jsonl"), read(path/"checks.jsonl"))
    print(json.dumps(data, indent=2, sort_keys=True))
