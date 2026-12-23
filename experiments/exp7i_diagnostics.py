"""Exploratory source and leading-bit diagnostics, separate from the Exp 7i tests."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from experiments import exp7h_diagnostics, exp7h_prefix, exp7i
from experiments.exp7e import compact
from gatedrtl.llm.prompt import extract_rtl, strip_thinking

# Inspect the written digits. Sizing, padding and truncation can affect RTL behavior.
LITERAL = re.compile(r"(?<![\w$])[0-9]+\s*'[bB]\s*([01]+)(?![\w$?])")


def digits(pattern, rtl):
    source = re.sub(r"//[^\n]*|/\*.*?\*/", " ", rtl, flags=re.S)
    matches = LITERAL.findall(source)
    if len(matches) != 1:
        return "unmatched"
    word = matches[0]
    if word == pattern:
        return "exact"
    if word[1:] == pattern[1:]:
        return "flipped_first"
    if word == "1" + pattern:
        return "prepended_one"
    if word == pattern[1:]:
        return "dropped_first"
    return "other"


def summarize(rows, study=exp7i):
    result = {}
    for r, (p, _) in zip(rows, study.schedule(), strict=True):
        method, _ = study.ARMS[r["arm"]]
        word = p.task.pattern
        cell = result.setdefault(method, {}).setdefault(len(word), {}).setdefault(r["condition"], {})
        stats = cell.setdefault(word[0], dict(totals=Counter(), digits=Counter(), history=Counter()))
        total = stats["totals"]
        total["draws"] += 1
        total["proven"] += r["reward"]
        if r["status"] == "NO_CODE":
            stats["digits"]["no_code"] += 1
            stats["history"]["no_code"] += 1
            continue
        rtl = extract_rtl(strip_thinking(r["text"]))
        stats["digits"][digits(word, rtl)] += 1
        code = compact(rtl)
        match = exp7h_prefix.PREFIX.match(code)
        stats["history"][str(int(match[1])+1) if match else "unmatched"] += 1
        if r["reward"]:
            total["exact_template_proofs"] += int(code == compact(p.task.example()))
            total["flexible_counter_proofs"] += int(exp7h_diagnostics.width(p.task, rtl) == str(len(word)))
    return result


def aggregate(verified, study=exp7i):
    rows = exp7i.read(verified/"draws.jsonl")
    study.report(rows, exp7i.read(verified/"checks.jsonl"))
    return summarize(rows, study)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("verified", type=Path)
    parser.add_argument("--study", choices=("exp7i", "exp7j", "exp7k", "exp7l", "exp7m"), default="exp7i")
    args = parser.parse_args()
    if args.study == "exp7m":
        from experiments import exp7m as study
    elif args.study == "exp7l":
        from experiments import exp7l as study
    elif args.study == "exp7k":
        from experiments import exp7k as study
    elif args.study == "exp7j":
        from experiments import exp7j as study
    else:
        study = exp7i
    print(json.dumps(aggregate(args.verified, study), indent=2, sort_keys=True))
