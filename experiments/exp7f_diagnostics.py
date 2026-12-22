"""Post hoc template audit and aggregate export for the six supervised fits."""
import argparse
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from experiments.exp7e import compact
from experiments.exp7f import ARMS, FITS, SPLITS, read, report, schedule, training_check
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


@lru_cache
def templates():
    patterns = {}
    for n in range(1, 33):
        word = "1"*n
        start, end = compact(Detector(word).example()).split("'b"+word)
        patterns[n] = re.compile(re.escape(start+"'b")+r"([01]+)"+re.escape(end))
    return patterns


def classify(task, rtl):
    """Require the entire demonstrated source form, allowing only width and digits to vary."""
    code = compact(rtl)
    for width, pattern in templates().items():
        match = pattern.fullmatch(code)
        if match:
            correct_width = width == len(task.pattern)
            if match[1] == task.pattern:
                return "exact" if correct_width else f"copied_digits_in_{width}_bit_template"
            return "wrong_digits" if correct_width else "wrong_width_and_digits"
    return "other"


def diagnostics(rows):
    counts = {a: defaultdict(Counter) for a in ARMS}
    leading = {a: defaultdict(Counter) for a in ARMS}
    solved = {s: {a: set() for a in ARMS} for s in SPLITS}
    for r, (p, _) in zip(rows, schedule(), strict=True):
        arm = r["arm"]
        if r["reward"]:
            solved[p.split][arm].add(p.key)
            leading[arm][p.cell][p.task.pattern[0]] += 1
        label = "no_code"
        if r["status"] != "NO_CODE":
            rtl = extract_rtl(strip_thinking(r["text"]))
            if Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
                raise ValueError("changed RTL")
            label = classify(p.task, rtl)
        counts[arm][p.cell][label] += 1
    overlap = {}
    for split, groups in solved.items():
        overlap[split] = {}
        for name in ("narrow", "diverse"):
            sets = [groups[a] for a, (curriculum, _) in FITS.items() if curriculum == name]
            overlap[split][name] = dict(any_seed=len(set.union(*sets)), all_seeds=len(set.intersection(*sets)))
    return dict(templates=counts, patterns_solved=overlap, proofs_by_first_bit=leading)


def aggregate(root):
    verified = root/"verified"
    rows = read(verified/"draws.jsonl")
    results = report(rows, read(verified/"checks.jsonl"))
    losses = {a: training_check(root/a/"train", a) for a in FITS}
    return dict(results=results, loss_by_epoch=losses, exploratory=diagnostics(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    print(json.dumps(aggregate(ap.parse_args().root), indent=2, sort_keys=True))
