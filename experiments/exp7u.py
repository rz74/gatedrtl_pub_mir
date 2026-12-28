"""Separate clause order and vocabulary on the fifteen frozen Exp 7t adapters."""
import argparse
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from experiments import exp7b, exp7e, exp7e_crosscheck, exp7h, exp7o, exp7p, exp7q, exp7r, exp7t, exp7t_audit
from experiments.exp7t import ARMS, RULES, SEEDS, check_one, prompt_parts, prompt_size, read
from gatedrtl.fsm import digest

NEW = {"original": "reversed", "both": "paraphrase"}
CHECKPOINTS = {
    "hold_clear_2": ("6b858707939e918a10c00ace7d2befeeddf44d188624fbe8e39c661e2e703be6",
                      "85cf56617c2d3f5956906f93f67986503493b3a457581bd6a7ca97413bed8625"),
    "hold_keep_2": ("d5c491b25fbdd1743c1ee2b34056ffd2808c5d141f3ddb98c03dbc31fd4a6604",
                     "ced4fb5dab16c84720aadab57ded6eb0f3a70f88de045a29785d9da98d1fd99c"),
    "flush_clear_2": ("6c08a18d3dfca513da99d419741e176f32121046b236ee6ac62ba9e18dea5d4a",
                       "376c0b010de2d288f2f6fe4794efbcc7cec6995e35c18611f7d35ef8ff11a7b0"),
    "flush_keep_2": ("fb3f296fc5564df38117393e1c509b5731e538265db3856503d329fcba87cfbf",
                      "fafc1dabe3e545a5321da3a73a06adfe34f655a508fecc120c38396249cb186e"),
    "all_2": ("57dbc982d15d6372cee16cbf96c765c16f43938732a9f86c71b6f7840b2a8b90",
               "0b43d603aa6de4f4629b1e9b529b5d69ad20b40759ec986c0aa26da724979dcf"),
    "hold_clear_3": ("057f341dd4b578154b2a9dad8653b69ee0e8e31d910e167f103f75897dfc56b4",
                      "dacdf66708c22d0a042ae18535fe3f0eafe272e9292d7f07e6bc4b04236a6167"),
    "hold_keep_3": ("7e661d9323bac16bc072963ec5b08e338b1381abefba93c77b84245fb8243837",
                     "228e1deca6eaf731aeb745e6814da5c4581ea07015cfbbc3b5ed177ee806d256"),
    "flush_clear_3": ("5b96e70e0b9b0ceacf4b63cd6e40ea6919f310bd087f866dba344a1ba36b0c81",
                       "d9ccb2f3291e33001563e01bc725c235533427b78fb41ac7dbc0608706af0061"),
    "flush_keep_3": ("cf1732ae77086ae7baafb0569b5fbd20443d352ff42a26c2d846026b6c0680f5",
                      "cf763ed6c282d06a244bbd1f177e0b7bb84d175bbd555ea1b17d94f054bf0189"),
    "all_3": ("957321df519b28ec85dfd494a0edfccbe0db3059e46b310566b196713c4e23a6",
               "c7b495fb7a4a14475e63dd83bc0491f9f8696d1a3f0e382b9d03048eb9294267"),
    "hold_clear_4": ("a4e714740555c89d1c99374cfda87b7c7f289d73840c5395f85bf9991a64c9eb",
                      "018a000f443e0b8b0530a499e89462e432678f7dbc8067f465bc581fd0cf84fc"),
    "hold_keep_4": ("6fef5e63708d8fa8e1354af99d77d1db5473b6c9156760884c71f4c4f71d3522",
                     "6d9f822afeeb8ac6b47a5864d86ef722020da70fff66529d371bf83a46a30c5b"),
    "flush_clear_4": ("a0a0b743c434d9f0acbfafa986055be1b31bf28ba81c24f66488a3a93223e878",
                       "93f04b3551934326b0882ef5053a1bb7295ba40f1df7d6d1a32275d46873826a"),
    "flush_keep_4": ("b1fc11287ffe434fdc077da6ab0a5498cefe0b05fd8ab2ff8a82600db2bffa36",
                      "82bb5c686dcc8180b0edb5c6f375f9b46ed4d92e2eb472ac8e305c10280a8fa5"),
    "all_4": ("1db25a18293d096fc751739d1193da1df5f314ed18ccb7d0ab41b5efb80a618e",
               "87fe57d7edd5f5a48ba0a1b050a62aa155ec72b03bd5412ac7c169a92fa88710"),
}


def prior_digest(rows, checks):
    return digest([[r["text"], r["status"], r["reward"], c["behavior"]]
                   for r, c in zip(rows, checks, strict=True)])


PRIOR = "9632f99b8d56d4ff4f8fc44cb444117d87359044767ff7931eb47121ef4c222f"


@lru_cache
def repeats():
    return frozenset(p.task.pattern for split in exp7h.HELD
                     for p in [q for q in exp7t.patterns() if q.split == split][:2])


@lru_cache
def fingerprint():
    return digest(["exp7u", exp7t.fingerprint(), PRIOR, CHECKPOINTS, list(ARMS), NEW, sorted(repeats()),
                   [(p.key, c, prompt_parts(p, dict(condition=c))) for p in exp7t.problems() for c in NEW.values()]])


def schedule():
    anchors = []
    for p, m in exp7t.schedule():
        meta = dict(m, manifest=fingerprint())
        yield p, dict(meta, condition=NEW[m["condition"]])
        if p.task.pattern in repeats():
            anchors.append((p, meta))
    yield from anchors


def classify(rule, behavior):
    if behavior == "unclassified":
        return behavior
    state, hit = rule.split("_")
    a, b = behavior.split("_")
    if state == a:
        return "correct" if hit == b else "history_only"
    return "hit_only" if hit == b else "neither"


def matched(part, expected):
    groups, outcomes = exp7p.group_results(*part, exp7t.DESIGN, ARMS, exp7q.diagnosed)
    if len(outcomes) != 10 or any(len(g) != expected or any(set(d) != set(RULES) for d in g.values())
                                  for g in outcomes.values()):
        raise ValueError("incomplete paired observations")
    return groups, outcomes


def compare(x, y, metric, uncertain):
    """Reversed minus paraphrase. Sum all four omitted requests before flipping a word."""
    if x.keys() != y.keys() or len(x) != 2304:
        raise ValueError("missing omission pairs")
    words, seeds = Counter(), Counter()
    for k, a in x.items():
        diff = metric(a) - metric(y[k])
        words[k[0]] += diff
        seeds[k[1]] += diff
    if len(words) != 24 or set(seeds) != set(SEEDS):
        raise ValueError("incorrect word or fit counts")
    effect = sum(words.values())/len(x)
    direction = 1 if effect >= 0 else -1
    p = min(1., 2*exp7b.sign_flip([v*direction for v in words.values()]))
    passed = abs(effect) >= .05 and all(v*direction >= 0 for v in seeds.values()) and p < .025
    decision = "higher" if effect > 0 else "lower"
    return dict(change=effect, by_seed={s: v/768 for s, v in seeds.items()}, p_two_sided=p,
                decision="inconclusive" if uncertain else decision if passed else "not supported")


def paired_results(parts):
    results, decisions = {}, defaultdict(list)
    for split in exp7h.HELD:
        cells, omitted = {}, {}
        uncertain = False
        for style in NEW.values():
            groups, outcomes = parts[style]
            methods = {}
            omitted[style] = {}
            for m in exp7t.METHODS:
                g = outcomes[m, split]
                stats = {r: exp7q.summarize(groups[m, split][r], g, r) for r in RULES}
                methods[m] = dict(conditions=stats, four=sum(all(d[r] == r for r in RULES) for d in g.values()))
                if m == "all":
                    continue
                uncertain |= any(v["unresolved"] > .02 for v in stats[m]["seeds"].values())
                omitted[style].update({(*k, m): classify(m, d[m]) for k, d in g.items()})
            cells[style] = methods
        tests = {}
        for name, metric in (("proof", lambda a: int(a == "correct")),
                             ("hit_minus_history", lambda a: int(a == "hit_only")-int(a == "history_only"))):
            test = compare(omitted["reversed"], omitted["paraphrase"], metric, uncertain)
            tests[name] = test
            decisions[name].append(test["decision"])
        results[split] = dict(cells=cells, reversed_minus_paraphrase=tests)
    primary = {k: ("inconclusive" if "inconclusive" in v else v[0] if len(set(v)) == 1 else "not supported")
               for k, v in decisions.items()}
    return dict(primary=primary, manifest=fingerprint(), results=results)


def report(rows, checks):
    parts = {c: ([], [], []) for c in exp7r.STYLES}
    for row, check, request in zip(rows, checks, schedule(), strict=True):
        for dst, value in zip(parts[request[1]["condition"]], (row, check, request), strict=True):
            dst.append(value)
    data = paired_results({c: matched(parts[c], 576) for c in NEW.values()})
    for c in NEW:
        matched(parts[c], 48)
    return data


def index(rows, checks):
    data = {}
    for r, c in zip(rows, checks, strict=True):
        key = r["arm"], r["key"], r["sample_seed"], r["condition"]
        if key in data:
            raise ValueError("duplicate draw")
        data[key] = r, c
    return data


def factorial(old, new):
    """Join old and new by adapter, task and sampling seed. Repeats are diagnostic only."""
    anchors = Counter()
    for k, (r, c) in new.items():
        if k[-1] in NEW:
            ref, check = old[k]
            anchors["n"] += 1
            for field in ("text", "status", "reward"):
                anchors[field] += int(r[field] == ref[field])
            anchors["behavior"] += int(c["behavior"] == check["behavior"])
    if anchors["n"] != 3840:
        raise ValueError("missing repeat controls")
    joint = defaultdict(Counter)
    actions = defaultdict(lambda: defaultdict(Counter))
    for k, (r, _) in old.items():
        if k[-1] != "original":
            continue
        method, seed = ARMS[r["arm"]]
        rule = r["rule"]
        if method not in ("all", rule):
            continue
        group = "control" if method == "all" else "omitted"
        labels = {}
        for style in exp7r.STYLES:
            row, check = (old if style in NEW else new)[(*k[:-1], style)]
            if any(r[field] != row[field] for field in ("draw", "seed", "split", "rule", "adapter_id")):
                raise ValueError("misaligned factorial draw")
            labels[style] = classify(rule, check["behavior"])
            actions[group][style, rule][labels[style]] += 1
        joint[group]["all_formats"] += int(all(v == "correct" for v in labels.values()))
        joint[group]["n"] += 1
    output = {}
    for group, cells in actions.items():
        if joint[group]["n"] != 4608:
            raise ValueError("wrong factorial size")
        table = {c: {r: cells[c, r] for r in RULES} for c in exp7r.STYLES}
        effects = {}
        for name, metric in (("proof", lambda d: d["correct"]),
                             ("hit_minus_history", lambda d: d["hit_only"]-d["history_only"])):
            rates = {c: sum(metric(d) for d in rules.values())/4608 for c, rules in table.items()}
            a, b, c, d = (rates[s] for s in exp7r.STYLES)
            effects[name] = dict(rates=rates, order=((b-a)+(d-c))/2, vocabulary=((c-a)+(d-b))/2,
                                 interaction=d-c-b+a)
        output[group] = dict(actions=table, joint=joint[group], effects=effects)
    return dict(anchors=anchors, factorial=output)


def analyze(folder, prior):
    old, audit = read(prior/"draws.jsonl"), read(prior/"checks.jsonl")
    if prior_digest(old, audit) != PRIOR:
        raise ValueError("wrong Exp 7t archive")
    exp7t.report(old, audit)
    rows, checks = read(folder/"draws.jsonl"), read(folder/"checks.jsonl")
    return dict(report(rows, checks), **factorial(index(old, audit), index(rows, checks)))


def folders(root):
    paths = {arm: root/arm for arm in ARMS}
    for arm, path in paths.items():
        if exp7o.hashes(path/"adapter") != CHECKPOINTS[arm]:
            raise ValueError("wrong Exp 7t checkpoint")
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--adapters", type=Path)
    ap.add_argument("--prior", type=Path)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "sample":
        paths = folders(a.adapters)
        exp7e.sample_adapters(a.path, a.jobs, schedule(), paths, prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=exp7t_audit.check)
    else:
        print(json.dumps(analyze(a.path, a.prior), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
