"""Cross stall instruction wording with clause order on the three Exp 7q fits."""
import argparse
import json
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import islice
from pathlib import Path

from experiments import exp7b, exp7e, exp7e_crosscheck, exp7f, exp7h, exp7i, exp7o, exp7p, exp7q
from experiments import exp7b_recover
from experiments.exp7q import GROUP, HELD, RULES, SEEDS, read
from gatedrtl.fsm import Problem, digest, messages
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION
from gatedrtl.tiers import formal_fsm as gate
from gatedrtl.util import run

STYLES = ("original", "reversed", "paraphrase", "both")
ARMS = {f"three_{s}": ("three", s) for s in SEEDS}
CHECKPOINTS = {
    "three_2": ("751ef6b85b821a41ce17167f6180d0fab6585a3b2d49301bb5edf697a3ceaa28",
                "b4339fff416415ad42563dc05faa8b57856ec22aa030a2f2c3910a5c7108a2e8"),
    "three_3": ("7a4cf588b75fcdb741371d8c2b592770fedee15df889cb151d79346e4d8c8cf9",
                "e69ead0d0355fb3ba5b456edd5d55e5eb63cffcdd2673d62265f6edf06ddfc9c"),
    "three_4": ("7498388dfd98165d399cfd0349a5ca557604f014eea478310815a956adffc099",
                "c2a719223a3dfa5ebeba7fab06be87eaebba2d65f084d2d390be3b2953cde7d7"),
}


@lru_cache
def patterns():
    previous = exp7p.patterns()+exp7q.patterns()
    test = exp7p.patterns(extra=previous)
    used = exp7p.prior_orbits(previous+test)
    dev = tuple(Problem("development", "plain_13", t) for t in exp7f.fresh(13, 1, 1, used))
    return test+dev


def problems():
    return tuple(exp7p.variant(p, rule) for p in patterns() for rule in RULES)


def sentence(rule, style):
    if style not in STYLES or rule not in RULES:
        raise ValueError("invalid prompt variant")
    hold, clear = rule.startswith("hold"), rule.endswith("clear")
    state = "hold history" if hold else "discard all history"
    hit = "set hit=0" if clear else "keep hit unchanged"
    if style in ("paraphrase", "both"):
        state = "preserve all earlier samples" if hold else "forget all earlier samples"
        hit = "drive hit low" if clear else "retain the previous value of hit"
    first, last = (hit, state) if style in ("reversed", "both") else (state, hit)
    return f"On non-reset edges with valid=0, {first}, ignore din and {last}."


def prompt_parts(p, meta):
    chat = messages(p.task)
    text = chat[0]["content"]
    old = sentence(p.task.rule, "original")
    if text.count(old) != 1:
        raise ValueError("baseline prompt changed")
    chat[0]["content"] = text.replace(old, sentence(p.task.rule, meta["condition"]))
    return chat, ""


def prompt_size(p, condition):
    if condition in ("original", "reversed"):
        return exp7p.prompt_size(p, p.task.rule)
    if condition not in STYLES:
        raise ValueError("invalid prompt variant")
    return len(p.task.pattern) + (234 if p.task.rule.endswith("clear") else 237)


DESIGN = exp7i.Design("exp7r", STYLES, (), problems, prompt_parts, prompt_size, tuple(CHECKPOINTS.items()))


@lru_cache
def fingerprint():
    return digest(["exp7r", REVISION, CHECKPOINTS, list(ARMS), STYLES, GROUP, MAX_TOKENS,
                   [(p.record(), [prompt_parts(p, dict(condition=c)) for c in STYLES]) for p in problems()]])


def schedule():
    plan = exp7p.schedule(tag="exp7r", targets=patterns, adapters=ARMS, manifest=fingerprint)
    # Every pair of patterns occupies four blocks of 16 per adapter in the original rule schedule.
    for i, first in enumerate(plan):
        batch = [first, *islice(plan, 15)]
        if len(batch) != 16 or len({(m["arm"], m["condition"]) for _, m in batch}) != 1:
            raise ValueError("invalid source block")
        meta = first[1]
        start = (i//(4*len(ARMS)) + meta["adapter_id"] - 1 + RULES.index(meta["condition"])) % 4
        for style in STYLES[start:]+STYLES[:start]:
            for p, m in batch:
                yield p, dict(m, rule=p.task.rule, condition=style)


def folders(root):
    out = {arm: root/arm for arm in ARMS}
    for arm, path in out.items():
        if exp7o.hashes(path/"adapter") != CHECKPOINTS[arm]:
            raise ValueError("wrong starting adapter")
    return out


def confirm_alternative(task, rtl):
    """Post hoc check only. Require an unbounded proof with early mapping of the variable select."""
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        status, detail = gate._check(task, rtl, wd, None, 10)
        if (status != "ERROR" or exp7b_recover.ERROR not in detail
                or "$shiftx" not in (wd/"dut.il").read_text()):
            raise ValueError("alternative conversion error did not reproduce")
        config = (wd/"fsm.sby").read_text()
        if config.count("opt -fast\n") != 1 or "mode prove\n" not in config:
            raise ValueError("unexpected proof script")
        (wd/"retry.sby").write_text(config.replace("opt -fast\n", "opt -fast\ntechmap t:$shiftx\nopt -fast\n"))
        proof = run(["sby", "-f", "retry.sby"], cwd=wd, timeout_s=20)
        if (not proof.ok or "engine_0 (abc pdr) returned PASS" not in proof.stdout
                or "DONE (PASS, rc=0)" not in proof.stdout):
            raise ValueError("unresolved alternative proof")


def check_one(job):
    row, (p, _) = job
    if row["status"] != "ERROR" or exp7b_recover.ERROR not in row["detail"]:
        return exp7q.check_one(job)
    # Exp 7q stopped if the invalid answer matched another rule on the directed trace.
    # Resolve that case separately, leaving the original status, classification and reward intact.
    row, check = exp7p.check_one(job)
    check["shiftx"] = exp7b_recover.recover(p.task, row["text"])
    if not exp7q.diagnosed(row, check):
        raise ValueError("unresolved conversion error")
    rtl = extract_rtl(strip_thinking(row["text"]))
    observed = exp7p.directed(p.task, rtl)
    if observed is not None:
        if observed == p.task.rule:
            raise ValueError("directed mismatch with dual witnesses")
        confirm_alternative(exp7p.StallDetector(p.task.pattern, rule=observed), rtl)
        check["supplementary_rule"] = observed
    return row, check


def comparison(base, changed):
    if base.keys() != changed.keys():
        raise ValueError("unmatched draws")
    delta, seeds, transitions = Counter(), Counter(), Counter()
    for (word, seed, draw), a in base.items():
        b = changed[word, seed, draw]
        x, y = a[HELD] == HELD, b[HELD] == HELD
        delta[word] += y-x
        seeds[seed] += y-x
        transitions[("correct" if x else "wrong")+"_to_"+("correct" if y else "wrong")] += 1
    loss = -sum(delta.values()) / len(base)
    p = exp7b.sign_flip([-v for v in delta.values()])
    return dict(change=-loss, by_seed={s: d*len(SEEDS)/len(base) for s, d in seeds.items()},
                transitions=transitions, improved=sum(v > 0 for v in delta.values()),
                worsened=sum(v < 0 for v in delta.values()), p_loss=p,
                loss_supported=loss >= .05 and p < .05/3)


def effects(styles):
    original, reverse, para, both = (styles[c]["conditions"][HELD]["overall"]["rate"] for c in STYLES)
    return dict(order_original=reverse-original, order_paraphrase=both-para,
                wording_forward=para-original, wording_reverse=both-reverse,
                interaction=(both-para)-(reverse-original))


def development(styles):
    def mixed(seed, rules):
        return sum(round(4*c["conditions"][r]["seeds"][seed]["mixed"]) for c in styles.values() for r in rules)

    seen = {s: mixed(s, exp7q.SEEN) for s in SEEDS}
    return dict(seen_mixed=seen, held_mixed={s: mixed(s, (HELD,)) for s in SEEDS},
                feasible=min(seen.values()) >= 12)


def report(rows, checks):
    groups, pairs = exp7p.group_results(rows, checks, schedule(), DESIGN, ARMS, exp7q.diagnosed,
                                        by_condition=True)
    results = {}
    for split in (*exp7h.HELD, "development"):
        testing = split != "development"
        n = (24 if testing else 4)*GROUP*len(SEEDS)
        styles = {}
        for style in STYLES:
            part = pairs[style, split]
            if len(part) != n or any(set(d) != set(RULES) for d in part.values()):
                raise ValueError("incomplete rule set")
            stats = {r: exp7q.summarize(groups[style, split][r], part, r) for r in RULES}
            joint = sum(all(d[r] == r for r in RULES) for d in part.values())
            cell = dict(conditions=stats, all_four=joint)
            styles[style] = cell
            if not testing:
                continue
            uncertain = any(s["unresolved"] > .02 for a in stats.values() for s in a["seeds"].values())
            absolute = (joint >= n/2 and all(stats[r]["overall"]["rate"] >= .8 for r in RULES[:2])
                        and all(stats[r]["overall"]["rate"] >= .5 and
                                all(s["solved"] >= .5 for s in stats[r]["seeds"].values()) for r in RULES[2:]))
            relative = True
            if style != "original":
                diff = comparison(pairs["original", split], part)
                diff["all_four_change"] = (joint-styles["original"]["all_four"])/n
                relative = min(diff["change"], diff["all_four_change"]) >= -.10
                cell["vs_original"] = diff
            cell.update(uncertain=uncertain, absolute=absolute, relative=relative)
        if testing:
            all_correct = sum(all(pairs[c, split][k][HELD] == HELD for c in STYLES)
                              for k in pairs["original", split])
            inconclusive = any(c["uncertain"] for c in styles.values())
            passed = all(c["absolute"] and c["relative"] for c in styles.values())
            results[split] = dict(styles=styles, held_all_styles=all_correct, effects=effects(styles),
                                  decision="inconclusive" if inconclusive else "met" if passed else "missed")
        else:
            results[split] = dict(styles=styles, screen=development(styles))
    decisions = {results[s]["decision"] for s in exp7h.HELD}
    primary = "inconclusive" if "inconclusive" in decisions else "met" if decisions == {"met"} else "missed"
    losses = {}
    for c in STYLES[1:]:
        supported = all(results[s]["styles"][c]["vs_original"]["loss_supported"] for s in exp7h.HELD)
        losses[c] = "inconclusive" if primary == "inconclusive" else "supported" if supported else "not supported"
    return dict(manifest=fingerprint(), primary=primary, losses=losses, splits=results)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "sample", "verify", "crosscheck", "analyze"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--adapters", type=Path)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7p.audit_one, problems()))
        print(fingerprint(), len(stats), "proven controls,", sum(x for x, _ in stats), "edges,",
              sum(y for _, y in stats), "hits")
    elif not a.path:
        ap.error("path required")
    elif a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), folders(a.adapters), prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=exp7p.crosscheck)
    else:
        print(json.dumps(report(read(a.path/"draws.jsonl"), read(a.path/"checks.jsonl")), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
