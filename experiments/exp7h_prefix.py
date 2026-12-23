"""Post hoc comparison of the first history declaration with the demonstrated width."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from experiments.exp7e import compact
from experiments.exp7h import ARMS, METHODS, read, report, schedule
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


# Match just the demonstrated module header and first declaration. A different
# history size can still work, e.g. by shifting in the current bit at comparison.
HEADER = compact(Detector("101").example()).split("[", 1)[0]
PREFIX = re.compile(re.escape(HEADER) + r"\[([0-9]{1,4}):0\]history;")
VALID_PREFIX = re.compile(re.escape(compact(Detector("101", True).header) + "logic") +
                          r"\[([0-9]{1,4}):0\]history;")


def classify(task, rtl):
    match = (VALID_PREFIX if task.enabled else PREFIX).match(compact(rtl))
    if not match:
        return "unmatched"
    return "same" if int(match[1]) + 1 == len(task.pattern) else "different"


def aggregate(verified):
    rows = read(verified/"draws.jsonl")
    report(rows, read(verified/"checks.jsonl"))
    result = {m: {} for m in METHODS}
    for r, (p, _) in zip(rows, schedule(), strict=True):
        method, _ = ARMS[r["arm"]]
        group = result[method].setdefault(len(p.task.pattern), {})
        label = "unmatched"
        if r["status"] != "NO_CODE":
            rtl = extract_rtl(strip_thinking(r["text"]))
            if Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
                raise ValueError("changed RTL")
            label = classify(p.task, rtl)
        group.setdefault(label, Counter()).update(attempts=1, proven=r["reward"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("verified", type=Path)
    print(json.dumps(aggregate(parser.parse_args().verified), indent=2, sort_keys=True))
