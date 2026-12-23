"""Convey detector length in the specification while generating the entire answer."""
from functools import lru_cache, partial

from experiments import exp7f, exp7g, exp7h, exp7i, exp7j
from experiments.exp7i import ARMS, GROUP, METHODS, SEEDS, check_one, folders, read
from gatedrtl.fsm import Problem, messages, orbit

CONDITIONS = ("plain", "after", "before", "literal")
PAIRS = (("after", "before"), ("plain", "before"), ("plain", "literal"), ("before", "literal"))


@lru_cache
def problems():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 8, 8, used))


def prompt_parts(p, meta):
    condition = meta["condition"]
    task = p.task
    word = task.pattern
    if condition == "after":
        return exp7i.prompt_parts(p, dict(condition="length"))
    chat = messages(task)
    content = chat[0]["content"]
    if condition == "before":
        hint = f"The target pattern is {len(word)} bits long."
        content = content.replace(task.behavior(), hint + "\n" + task.behavior())
    elif condition == "literal":
        content = content.replace("end in " + word, f"end in {len(word)}'b{word}")
    elif condition != "plain":
        raise ValueError("unknown condition")
    chat[0]["content"] = content
    return chat, ""


def prompt_size(p, condition):
    return exp7i.prompt_size(p, "plain") + {"plain": 0, "after": 10, "before": 10, "literal": 3}[condition]


DESIGN = exp7i.Design("exp7k", CONDITIONS, PAIRS, problems, prompt_parts, prompt_size)
schedule = partial(exp7i.schedule, DESIGN)
fingerprint = partial(exp7i.fingerprint, DESIGN)
report = partial(exp7i.report, design=DESIGN)
sample = partial(exp7i.sample, design=DESIGN)


if __name__ == "__main__":
    exp7i.main(DESIGN)
