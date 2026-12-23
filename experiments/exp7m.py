"""Test literal-trained adapters on equivalent specifications with the size preserved."""
from collections import defaultdict
from functools import lru_cache, partial

from experiments import exp7f, exp7g, exp7h, exp7i, exp7j, exp7k, exp7l
from experiments.exp7i import ARMS, GROUP, METHODS, SEEDS, check_one, read
from gatedrtl.fsm import Problem, orbit

CONDITIONS = ("literal", "uppercase", "english")
PAIRS = (("frozen", "grpo"), ("frozen", "sft"))
TRANSFER = ("uppercase", "english")
CHECKPOINTS = {
    "frozen_2": exp7g.STARTS[2],
    "sft_2": ("0f0a7bd7b466593b546a31e7cd31bf8b715064595403416d44963473ad8690e1",
              "dc3eb3b529687b571337966c55afd9d793cf6669d90cf5356bc0a0d2e27c536a"),
    "grpo_2": ("555735ce7df5613c4d94287165844d358cddaebefc2606acdc467442fb01901f",
               "df2f4b5249c7df5e91a748b68ac608a2111389158f14ab938f1783c0c87efeae"),
    "frozen_3": exp7g.STARTS[3],
    "sft_3": ("f754dc4bc4f2d4d11aead31dfa064f4fdb97b0f5d77f6a3d04776d6b734d0fc1",
              "48d54091d55dd77029c2cba24859be1f7b423e579976dccb071054777a9fa151"),
    "grpo_3": ("a8751fb78a91237af12151abf6cb914be0a121a9ad474693b4b8ccc3e9b620ce",
               "af42eaecd023472029e65172a0d90c5466ce1293b4dd61245a0be6bb761acc90"),
    "frozen_4": exp7g.STARTS[4],
    "sft_4": ("0d95c55d36dd06db428146021e902cf77b5c4f412c06003abcca7f2b0645168c",
              "c445a951ad5f48f075da5e679550e732bfb64b9ea18a41d38c515a01bbd1396b"),
    "grpo_4": ("be4c841b0d7e5020b5b5f0128ee524aec79972d3189ea508384dc3f215e667be",
               "f6a0951f5c91eea33abf8b67f22bdcd559aed15b746b825cab4735000f84a687"),
}


@lru_cache
def problems():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks()):
        used.update(orbit(p.task.pattern) for p in group)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))


def prompt_parts(p, meta):
    msg, _ = exp7k.prompt_parts(p, dict(condition="literal"))
    word = p.task.pattern
    literal = f"{len(word)}'b{word}"
    variants = {"literal": literal, "uppercase": literal.replace("'b", "'B"),
                "english": f"the {len(word)}-bit pattern {word}"}
    msg[0]["content"] = msg[0]["content"].replace(literal, variants[meta["condition"]])
    return msg, ""


def prompt_size(p, condition):
    return exp7i.prompt_size(p, "plain") + {"literal": 3, "uppercase": 3, "english": 6}[condition]


DESIGN = exp7i.Design("exp7m", CONDITIONS, PAIRS, problems, prompt_parts, prompt_size, tuple(CHECKPOINTS.items()))
schedule = partial(exp7i.schedule, DESIGN)
fingerprint = partial(exp7i.fingerprint, DESIGN)


def report(rows, checks, design=DESIGN):
    groups = defaultdict(lambda: defaultdict(list))
    for r, check, (p, meta) in zip(rows, checks, exp7i.schedule(design), strict=True):
        label = exp7i.validate(r, check, p, meta, design)
        method, _ = ARMS[r["arm"]]
        groups[r["condition"], p.split][method].append((r, label))
    by_input = {c: {} for c in CONDITIONS}
    for (c, split), group in groups.items():
        summaries = {m: exp7i.summarize(group[m]) for m in METHODS}
        comparisons = {}
        for a, b in (*PAIRS, ("sft", "grpo")):
            comparisons[f"{b}_minus_{a}"] = exp7i.contrast(
                group, summaries, a, b, test=c in TRANSFER and (a, b) in PAIRS,
                comparisons=len(PAIRS)*len(TRANSFER))
        by_input[c][split] = dict(methods=summaries, comparisons=comparisons)
    primary = {}
    for c in TRANSFER:
        primary[c] = {}
        for a, b in PAIRS:
            name = f"{b}_minus_{a}"
            decisions = {d["comparisons"][name]["decision"] for d in by_input[c].values()}
            primary[c][name] = ("inconclusive" if "inconclusive" in decisions else
                                "supported" if decisions == {"supported"} else "not supported")
    return dict(manifest=fingerprint(), primary=primary, by_input=by_input)


if __name__ == "__main__":
    exp7i.main(DESIGN, analysis=report)
