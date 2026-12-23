"""Length-specific aggregate and analysis of width reuse in the mixed continuation."""
import argparse
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from experiments.exp7e import compact
from experiments.exp7g_diagnostics import summarize
from experiments.exp7h import ARMS, GROUP, METHODS, ordered, read, report, schedule, training_check
from gatedrtl.fsm import Detector
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


@lru_cache
def templates():
    """Keep all length-dependent logic except the counter declaration width."""
    result = {}
    for n in range(1, 33):
        bits = "1"*n
        before, after = compact(Detector(bits).example()).split("'b"+bits)
        start, middle = before.split(f"[{n.bit_length()-1}:0]filled;")
        result[n] = re.compile(re.escape(start)+r"\[[0-9]{1,4}:0\]filled;"+re.escape(middle+"'b")+
                               r"([01]+)"+re.escape(after))
    return result


def width(task, rtl):
    code = compact(rtl)
    for n, pattern in templates().items():
        m = pattern.fullmatch(code)
        if m:
            return str(n) if m[1] == task.pattern else "wrong_digits"
    return "other"


def by_length(rows):
    result = summarize(rows)
    result.pop("fixed_13_by_fill_width")
    result.pop("proven_fixed_13_by_fill_width")
    sizes, successful = Counter(), Counter()
    for r, p in rows:
        label = ("no_code" if r["status"] == "NO_CODE" else
                 width(p.task, extract_rtl(strip_thinking(r["text"]))))
        sizes[label] += 1
        if r["reward"]:
            successful[label] += 1
    return dict(result, template_width=sizes, proven_template_width=successful)


def aggregate(root):
    verified = root/"verified"
    rows = read(verified/"draws.jsonl")
    results = report(rows, read(verified/"checks.jsonl"))
    groups = {m: defaultdict(list) for m in METHODS}
    for r, (p, _) in zip(rows, schedule(), strict=True):
        method, _ = ARMS[r["arm"]]
        groups[method][len(p.task.pattern)].append((r, p))
    lengths = {m: {n: by_length(part) for n, part in group.items()} for m, group in groups.items()}
    train = {}
    for arm, (method, seed) in ARMS.items():
        if method == "frozen":
            continue
        stats = training_check(root/arm, method, seed)
        if method == "grpo":
            samples = read(root/arm/"scores.jsonl")
            hist = defaultdict(Counter)
            for i, p in enumerate(ordered(seed)):
                hist[len(p.task.pattern)][sum(r["reward"] for r in samples[i*GROUP:(i+1)*GROUP])] += 1
            stats["proofs_per_group_by_length"] = hist
            stats["witness_recoveries"] = sum("original_error" in r for r in samples)
        train[arm] = stats
    return dict(results=results, training=train, by_length=lengths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    print(json.dumps(aggregate(parser.parse_args().root), indent=2, sort_keys=True))
