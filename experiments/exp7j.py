"""Separate detector answer formatting, supplying the packed range and naming the history."""
from functools import lru_cache, partial

from experiments import exp7f, exp7g, exp7h, exp7i
from experiments.exp7i import ARMS, GROUP, METHODS, SEEDS, check_one, folders, read
from gatedrtl.fsm import Problem, messages, orbit

CONDITIONS = ("header", "range", "prefix")
PAIRS = (("header", "range"), ("header", "prefix"), ("range", "prefix"))


@lru_cache
def problems():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(), exp7i.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))


def prompt_parts(p, meta):
    header = f"```sv\n{p.task.header}\n"
    packed = header + f"  logic [{len(p.task.pattern)-1}:0]"
    prefixes = {"header": header, "range": packed, "prefix": packed + " history;\n"}
    return messages(p.task), prefixes[meta["condition"]]


def prompt_size(p, condition):
    return exp7i.prompt_size(p, "plain") + {"header": 17, "range": 25, "prefix": 27}[condition]


DESIGN = exp7i.Design("exp7j", CONDITIONS, PAIRS, problems, prompt_parts, prompt_size)
schedule = partial(exp7i.schedule, DESIGN)
fingerprint = partial(exp7i.fingerprint, DESIGN)
report = partial(exp7i.report, design=DESIGN)
sample = partial(exp7i.sample, design=DESIGN)


if __name__ == "__main__":
    exp7i.main(DESIGN)
