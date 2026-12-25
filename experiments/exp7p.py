"""Does a model distinguish four invalid-cycle rules behind one detector interface?"""
import argparse
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from experiments import exp7b, exp7b_checks, exp7e, exp7e_crosscheck, exp7f, exp7g, exp7h
from experiments import exp7i, exp7j, exp7k, exp7l, exp7m, exp7n, exp7o, fsm_oracle
from experiments.exp7o import GROUP, SEEDS, read
from experiments.replay_exp7 import replay_one
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector, Problem, digest, messages, orbit
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION, score
from gatedrtl.tiers import formal_fsm as gate
from gatedrtl.util import run

METHODS = ("frozen", "paired")
ARMS = {f"{m}_{s}": (m, s) for s in SEEDS for m in METHODS}
RULES = ("hold_clear", "hold_keep", "flush_clear", "flush_keep")
DEFAULT = RULES[0]
CHECKPOINTS = {
    **{f"frozen_{s}": exp7o.STARTS[s] for s in SEEDS},
    "paired_2": ("eba4f035282e482c69a22937bcbd4d13b216a670dc6bfc142a9c378dfe84f68a",
                 "33dfa30423e07ef49b04e3e3fcf9eea1f788139a9355f776ed953947e8ad1898"),
    "paired_3": ("b6b129dc18e7d5da276a098692cbe752dbfdcd56e5a0c436107a749bb6f6adf9",
                 "0956e1a450be4f60dcdf944fd0cb515bda8658ab8a6b7e304fcc934e11a841e8"),
    "paired_4": ("51af25e56f80bf3d5cde8a331508abc34e33b1ed8c9abce569cd9f5924cdffac",
                 "e2ca11dc3e107b12de7a8152f51bb8cbb8dc5f44f635ad219822b413096154db"),
}


@dataclass(frozen=True)
class StallDetector(Detector):
    enabled: bool = True
    rule: str = DEFAULT

    def __post_init__(self):
        super().__post_init__()
        if not self.enabled or self.rule not in RULES:
            raise ValueError("invalid stall rule")

    def behavior(self):
        state = "hold history" if self.rule.startswith("hold") else "discard all history"
        output = "set hit=0" if self.rule.endswith("clear") else "keep hit unchanged"
        return (f"On non-reset edges with valid=0, {state}, ignore din and {output}. "
                "On non-reset edges with valid=1, sample din. "
                "On a sampling edge set hit to 1 exactly when the samples since history was last "
                f"discarded end in the {len(self.pattern)}-bit pattern {self.pattern} "
                "(leftmost bit first), including the current bit. On other sampling edges set hit to 0. "
                "Require the full pattern. Count overlapping occurrences, even on consecutive edges.")

    def reference(self):
        ref = super().reference()
        branch = "else if (!valid) hit <= 0;"
        actions = {"hold_clear": "hit <= 0;", "hold_keep": "hit <= hit;",
                   "flush_clear": "begin q <= 0; hit <= 0; end", "flush_keep": "q <= 0;"}
        if ref.count(branch) != 1:
            raise ValueError("reference changed")
        return ref.replace(branch, "else if (!valid) " + actions[self.rule])

    def example(self):
        code = super().example()
        state, pulse = self.rule.split("_")
        clear = "history <= 0; filled <= 0;" if state == "flush" else ""
        hit = "hit <= 0;" if pulse == "clear" else "hit <= hit;"
        return code.replace("else if (!valid) hit <= 0;", f"else if (!valid) begin {clear} {hit} end")


def prior_orbits(extra=()):
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks(),
                  exp7m.problems(), exp7n.patterns(), exp7o.patterns(), extra):
        used.update(orbit(p.task.pattern) for p in group)
    return used


@lru_cache
def patterns(extra=()):
    used = prior_orbits(extra)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))


@lru_cache
def variant(base, rule):
    word = base.task.pattern
    return Problem(base.split, f"{rule}_{len(word)}", StallDetector(word, rule=rule))


def problems():
    return tuple(variant(p, r) for p in patterns() for r in RULES)


def prompt_parts(p, meta):
    if p.task.rule != meta["condition"]:
        raise ValueError("prompt and scoring rule differ")
    return messages(p.task), ""


def prompt_size(p, condition):
    return len(p.task.pattern) + dict(hold_clear=233, hold_keep=232, flush_clear=234, flush_keep=233)[condition]


@lru_cache
def fingerprint():
    return digest(["exp7p", REVISION, CHECKPOINTS, list(ARMS), GROUP, MAX_TOKENS,
                   [p.record() for p in problems()]])


def schedule(*, tag="exp7p", targets=patterns, adapters=ARMS, manifest=fingerprint):
    arms = list(adapters)
    draws = [(p, d) for p in targets() for d in range(GROUP)]
    # Three complete rotations per adapter and length. Two patterns per block.
    for j in range(0, len(draws), 16):
        block = j//16
        offset = block % len(arms)
        for arm in arms[offset:]+arms[:offset]:
            start = (block + arms.index(arm)) % len(RULES)
            for rule in RULES[start:]+RULES[:start]:
                for base, d in draws[j:j+16]:
                    p = variant(base, rule)
                    yield p, dict(manifest=manifest(), key=p.key, split=p.split, cell=p.cell, arm=arm,
                                  adapter_id=arms.index(arm)+1, revision=REVISION, condition=rule,
                                  seed=adapters[arm][1], draw=d, temperature=1., cap=MAX_TOKENS,
                                  sample_seed=int(digest([tag, base.key, d])[:8], 16) % 2**31)


def oracle(task, seq):
    history, output = "", 0
    for rst, bit, valid in seq:
        if rst:
            history, output = "", 0
        elif valid:
            history += str(bit)
            output = int(history.endswith(task.pattern))
        else:
            if task.rule.startswith("flush"):
                history = ""
            if task.rule.endswith("clear"):
                output = 0
        yield output


def stimuli(task, seed):
    word = [(0, int(b), 1) for b in task.pattern]
    gap = [(0, 0, 0), (0, 1, 0)]
    yield from [(1, 1, 0)] + word + gap + [(1, 0, 0)]
    yield from word[:-1] + gap + word[-1:] + [(1, 1, 0)]
    yield from word[:-1] + [(1, 1, 0)] + word[-1:] + word
    yield from fsm_oracle.vectors(task, seed)


def expected_stream(task, word, gap):
    seq = [(1, 0, int(word[-1]))] + [(0, int(b), 1) for b in word]
    seq.insert(gap+1, (0, 1-int(word[gap]), 0))
    seq.append((0, 0, 0))
    return "".join(map(str, oracle(task, seq)))


def crosscheck(job):
    return exp7e_crosscheck.check(job, expected_stream=expected_stream)


def directed(task, rtl):
    """One input trace distinguishes all four rules, independent of the requested rule."""
    seq = list(stimuli(task, int(digest(task.pattern)[:8], 16)))
    tb = ["module tb; reg clk=0,rst,din,valid; wire hit; detector dut(.*); initial begin"]
    for rst, bit, valid in seq:
        tb.append(f'rst={rst}; din={bit}; valid={valid}; #1 clk=1; #1 $write("%b",hit); clk=0; #1;')
    actual = exp7b_checks.simulate_netlist(task, rtl, "\n".join(tb + ["end endmodule"]))
    if len(actual) != len(seq) or set(actual) - set("01xz"):
        raise ValueError("invalid directed trace")
    expected = {"".join(map(str, oracle(StallDetector(task.pattern, rule=r), seq))): r for r in RULES}
    if len(expected) != len(RULES):
        raise ValueError("ambiguous trace")
    return expected.get(actual)


def audit_one(p):
    with tempfile.TemporaryDirectory() as tmp:
        stats = fsm_oracle.check(p, Path(tmp), stimuli=stimuli, expected_outputs=oracle)
    if score(p.task, p.task.example())["status"] != "PROVEN":
        raise ValueError("positive control failed")
    return stats


def check_one(job):
    row, (p, _) = job
    fresh = replay_one(job)
    if (row["status"], row["reward"]) != (fresh["status"], fresh["reward"]):
        raise ValueError("verdict changed")
    check = {k: row[k] for k in ("arm", "condition", "key", "draw", "status")}
    if row["status"] == "FAIL":
        trace = row["cex"]
        if not exp7b_checks.first_mismatch(trace):
            trace = check["extended_cex"] = exp7b_checks.extend_trace(row, p)
        check["witness"] = exp7b_checks.first_mismatch(trace)[1]
    label = "unclassified"
    if row["status"] in exp7b.DECIDED:
        rtl = extract_rtl(strip_thinking(row["text"]))
        observed = directed(p.task, rtl)
        passed = observed == p.task.rule
        check.update(directed=observed, all_vectors=passed, context={"stall_trace": passed})
        if row["status"] == "PROVEN":
            if not passed:
                raise ValueError("directed simulation contradicts proof")
            label = p.task.rule
        elif observed and not passed:
            alt = gate.evaluate(StallDetector(p.task.pattern, rule=observed), rtl)
            if alt["rtl_hash"] != row["rtl_hash"] or alt["status"] not in exp7b.DECIDED:
                raise ValueError("unresolved alternative rule")
            check["alternative_status"] = alt["status"]
            if alt["status"] == "PROVEN":
                label = observed
    return row, dict(check, behavior=label)


def stage(root, starts, fits):
    root.mkdir(exist_ok=False)
    for arm, (method, seed) in ARMS.items():
        src = exp7o.start(starts, seed) if method == "frozen" else fits/arm/"adapter"
        dest = root/arm/"adapter"
        dest.mkdir(parents=True)
        for f in exp7i.FILES:
            shutil.copyfile(src/f, dest/f)
    folders(root)


def folders(root):
    paths = {arm: root/arm for arm in ARMS}
    for arm, path in paths.items():
        if exp7o.hashes(path/"adapter") != CHECKPOINTS[arm]:
            raise ValueError("changed checkpoint")
    return paths


DESIGN = exp7i.Design("exp7p", RULES, (), problems, prompt_parts, prompt_size, tuple(CHECKPOINTS.items()))


def infinite_loop(code):
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        (wd/"dut.sv").write_text(code)
        result = run(["verilator", "--lint-only", "--top-module", "detector", "-Wno-fatal",
                      "-Werror-INFINITELOOP", "dut.sv"], cwd=wd, timeout_s=10)
    return (result.returncode == 1 and not result.timed_out and
            any(line.startswith("%Error-INFINITELOOP:") and "condition always true" in line
                for line in result.stdout.splitlines()))


def diagnosed_loop(row, check):
    """Post hoc diagnosis of draw 7565. Preserve the recorded ERROR and zero reward."""
    if ((row["key"], row["arm"], row["draw"]) != ("3d44710dcb60328c", "paired_4", 5)
            or row.get("rtl_hash") != "7eb0e809620ba10997963bd6de3c3f6dddccf986eb6f6dd26f0de770dba0c01a"
            or row.get("detail") != "" or row["reward"] or check["behavior"] != "unclassified"):
        return False
    rtl = extract_rtl(strip_thinking(row["text"]))
    if not rtl or Candidate.from_text(rtl).rtl_hash != row["rtl_hash"]:
        return False
    code = gate._source(rtl)
    # This one-bit index cycles between 0 and 1. It can never reach 14.
    return bool(code and "for (logic i = 0; i < 14; i++)" in code and infinite_loop(code))


def group_results(rows, checks, requests, design, arms, diagnose_error, *, by_condition=False):
    groups = defaultdict(lambda: defaultdict(list))
    outcomes = defaultdict(lambda: defaultdict(dict))
    for r, c, (p, meta) in zip(rows, checks, requests, strict=True):
        width = exp7i.validate(r, c, p, meta, design, diagnose_error=diagnose_error)
        behavior = c["behavior"]
        rule = p.task.rule
        if (behavior not in (*RULES, "unclassified") or (rule == behavior) != bool(r["reward"])
                or (behavior != "unclassified" and c.get("directed") != behavior)
                or (behavior not in (rule, "unclassified") and
                    (r["status"] != "FAIL" or c.get("alternative_status") != "PROVEN"))):
            raise ValueError("invalid behavior classification")
        method, seed = arms[r["arm"]]
        key = (r["condition"] if by_condition else method), p.split
        groups[key][rule].append((r, width))
        outcomes[key][p.task.pattern, seed, r["draw"]][rule] = behavior
    return groups, outcomes


def report(rows, checks):
    groups, outcomes = group_results(rows, checks, schedule(), DESIGN, ARMS, diagnosed_loop)
    by_method = {m: {} for m in METHODS}
    for (method, split), group in groups.items():
        pairs = outcomes[method, split]
        if len(pairs) != 576 or any(set(x) != set(RULES) for x in pairs.values()):
            raise ValueError("incomplete pairing")
        summaries = {r: exp7i.summarize(group[r]) for r in RULES}
        for rule in RULES:
            summaries[rule]["behavior"] = Counter(d[rule] for d in pairs.values())
        comparisons = {}
        for rule in RULES[1:]:
            delta, by_seed = Counter(), Counter()
            for (word, seed, _), d in pairs.items():
                diff = int(d[rule] == rule) - int(d[DEFAULT] == rule)
                delta[word] += diff
                by_seed[seed] += diff
            gain = sum(delta.values())/len(pairs)
            counts = Counter("better" if v > 0 else "worse" if v < 0 else "tied" for v in delta.values())
            result = dict(gain=gain, by_seed={s: v/192 for s, v in by_seed.items()}, patterns=counts,
                          joint_correct=sum(d[rule] == rule and d[DEFAULT] == DEFAULT for d in pairs.values()))
            if method == "paired":
                tail = exp7b.sign_flip(list(delta.values()))
                unresolved = any(v["unresolved"] > .02 for c in (DEFAULT, rule)
                                 for v in summaries[c]["seeds"].values())
                passed = gain >= .05 and min(by_seed.values()) >= 0 and tail < .05/3
                result.update(p_one_sided=tail, decision="inconclusive" if unresolved else
                              "supported" if passed else "not supported")
            comparisons[rule] = result
        by_method[method][split] = dict(conditions=summaries, comparisons=comparisons,
                                      all_four_correct=sum(all(d[r] == r for r in RULES) for d in pairs.values()),
                                      same_proven_rule=sum(len(set(d.values())) == 1 and d[DEFAULT] in RULES
                                                           for d in pairs.values()))
    primary = {}
    for r in RULES[1:]:
        verdicts = {v["comparisons"][r]["decision"] for v in by_method["paired"].values()}
        primary[r] = ("inconclusive" if "inconclusive" in verdicts else
                      "supported" if verdicts == {"supported"} else "not supported")
    return dict(manifest=fingerprint(), primary=primary, by_method=by_method)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "stage", "sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    for opt in ("dest", "adapters", "starts", "fits"):
        ap.add_argument("--"+opt, type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(audit_one, problems()))
        print(fingerprint(), len(stats), "proven controls,", sum(x for x, _ in stats), "edges,",
              sum(y for _, y in stats), "hits")
    elif not a.path:
        ap.error("path required")
    elif a.mode == "stage":
        stage(a.path, a.starts, a.fits)
    elif a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), folders(a.adapters), prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=crosscheck)
    else:
        print(json.dumps(report(read(a.path/"draws.jsonl"), read(a.path/"checks.jsonl")), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
