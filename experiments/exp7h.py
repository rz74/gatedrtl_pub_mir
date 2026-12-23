"""Mixed-length continuation from Exp 7f, with two lengths absent from both stages."""
from functools import lru_cache, partial

from experiments import exp7f, exp7g
from experiments.exp7g import ARMS, GROUP, METHODS, SEEDS, STARTS, check_one, read, start
from gatedrtl.fsm import Problem, orbit

TRAIN = (10, 11, 13)
HELD = {"interpolation": 12, "extrapolation": 14}


@lru_cache
def tasks():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks()):
        used.update(orbit(p.task.pattern) for p in group)
    # Exactly three quarters with self-overlap at each trained length.
    train = tuple(Problem("train", "plain_mix", t) for n in TRAIN for t in exp7f.fresh(n, 12, 4, used))
    held = tuple(Problem(split, f"plain_{n}", t) for split, n in HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))
    familiar = tuple(Problem("familiar", f"plain_{n}", t) for n in TRAIN for t in exp7f.fresh(n, 4, 4, used))
    return train, held+familiar


DESIGN = exp7g.Design("exp7h", tasks, "plain_mix", "d8430fecb37f93fe328e13dab1acb605a8c61e5a0492e2a5b080622f65c59074")
schedule = partial(exp7g.schedule, DESIGN)
fingerprint = partial(exp7g.fingerprint, DESIGN)
training_check = partial(exp7g.training_check, design=DESIGN)
ordered = partial(exp7g.ordered, design=DESIGN)


def joint_test(rows, stats, control):
    tests = {split: exp7g.decision([r for r in rows if r["split"] == split], stats[split]["arms"], control)
             for split in HELD}
    verdicts = {v["decision"] for v in tests.values()}
    decision = ("inconclusive" if "inconclusive" in verdicts else
                "supported" if verdicts == {"supported"} else "not supported")
    return dict(decision=decision, by_length=tests)


def report(rows, checks):
    result = exp7g.report(rows, checks, DESIGN)
    first = joint_test(rows, result, "frozen")
    second = (joint_test(rows, result, "sft") if first["decision"] == "supported"
              else dict(decision="not tested"))
    result["primary"] = dict(first=first, second=second)
    deltas = {n: exp7g.contrast([r for r in rows if r["cell"] == f"plain_{n}"], "frozen", "grpo")
              for n in TRAIN}
    result["familiar"]["grpo_minus_frozen_by_length"] = deltas
    result["familiar"]["within_five_points"] = all(d["proof_delta"] >= -.05 for d in deltas.values())
    return result


if __name__ == "__main__":
    exp7g.main(DESIGN, report)
