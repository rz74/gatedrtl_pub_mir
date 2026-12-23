"""Exploratory source comparison against the four branch combinations."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from experiments import exp7h, exp7q as study
from experiments.exp7e import compact
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


def matches(task, text):
    rtl = extract_rtl(strip_thinking(text))
    return bool(rtl) and compact(rtl) == compact(task.example())


def held_form(task, text):
    """Allow removal of the self-assignment only in the withheld branch."""
    if task.rule != study.HELD:
        raise ValueError("expected discard/keep")
    if matches(task, text):
        return "explicit"
    rtl = extract_rtl(strip_thinking(text))
    implicit = task.example().replace("filled <= 0; hit <= hit;", "filled <= 0;")
    return "implicit" if rtl and compact(rtl) == compact(implicit) else "other"


def aggregate(folder):
    rows, checks = [study.read(folder/name) for name in ("draws.jsonl", "checks.jsonl")]
    study.report(rows, checks)
    groups = defaultdict(set)
    held = defaultdict(Counter)
    forms = defaultdict(Counter)
    for row, check, (p, _) in zip(rows, checks, study.schedule(), strict=True):
        method, seed = study.ARMS[row["arm"]]
        if p.task.rule == study.HELD:
            held[method, p.split, seed][check["behavior"]] += 1
            if row["reward"]:
                forms[method, p.split][held_form(p.task, row["text"])] += 1
        if row["reward"] and matches(p.task, row["text"]):
            groups[method, p.split].add((p.task.pattern, seed, row["draw"], p.task.rule))
    data = {}
    for m in study.METHODS:
        data[m] = {}
        for split in exp7h.HELD:
            exact = groups[m, split]
            sets = Counter((w, seed, d) for w, seed, d, _ in exact)
            data[m][split] = dict(held_by_seed={s: held[m, split, s] for s in study.SEEDS},
                                  held_proof_forms=forms[m, split],
                                  exact_proofs=Counter(r for _, _, _, r in exact),
                                  all_four_exact=sum(n == 4 for n in sets.values()))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("verified", type=Path)
    print(json.dumps(aggregate(parser.parse_args().verified), indent=2, sort_keys=True))
