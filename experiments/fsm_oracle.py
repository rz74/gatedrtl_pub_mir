"""Independent smoke oracle. Simulate each generated *reference* on directed and seeded stimuli."""
import random
import tempfile
from pathlib import Path

from gatedrtl.fsm import Counter, Detector, fingerprint, suite
from gatedrtl.util import run


def vectors(task, seed):
    rng = random.Random(seed)
    yield 1, 1, 1
    if isinstance(task, Detector):
        p = task.pattern
        # Exercise every self-overlap and at least one back-to-back pair.
        for j in range(len(p)):
            if j and p[:j] != p[-j:]:
                continue
            yield 1, 0, 1
            for b in p + p[j:]:
                yield 0, int(b), 1
        yield 1, 1, 0
        for b in p:
            if task.enabled:
                yield 0, 1-int(b), 0
            yield 0, int(b), 1
        yield 0, 0, 0
        for b in p[:-1]:
            yield 0, int(b), 1
        yield 1, int(p[-1]), 1
        yield 0, int(p[-1]), 1
    else:
        for b in [0, 1, 0, 1]:
            for _ in range(task.limit + 2):
                yield 0, b, 1
    for _ in range(128):
        yield int(rng.randrange(12) == 0), rng.randrange(2), rng.randrange(2)


def oracle(task, seq):
    history, count = "", 0
    for rst, bit, valid in seq:
        if rst:
            history, count = "", 0
            yield 0
        elif isinstance(task, Counter):
            if bit and count < task.limit:
                count += 1
            elif not bit and count:
                count -= 1
            yield int(count >= task.threshold)
        elif task.enabled and not valid:
            yield 0
        else:
            history += str(bit)
            yield int(history.endswith(task.pattern))


def check(problem, wd, *, stimuli=vectors, expected_outputs=oracle):
    t = problem.task
    seq = list(stimuli(t, int(problem.key, 16)))
    expected = list(expected_outputs(t, seq))
    if set(expected) != {0, 1}:
        raise ValueError(f"no coverage {problem.key}")
    pins = ", ".join(t.inputs + ["hit"])
    tb = f"""module tb;
  reg clk=0, rst, din, valid;
  wire hit;
  gold dut({pins});
  initial begin
"""
    for (rst, bit, valid), value in zip(seq, expected, strict=True):
        tb += (f"rst={rst}; din={bit}; valid={valid}; #1 clk=1; #1 "
               f"if (hit !== 1'b{value}) $fatal(1); clk=0; #1;\n")
    (wd / "bench.sv").write_text(t.reference() + tb + '  $display("done"); end\nendmodule\n')
    for cmd in (["iverilog", "-g2012", "-s", "tb", "-o", "sim", "bench.sv"], ["vvp", "sim"]):
        r = run(cmd, cwd=wd, timeout_s=10)
        if not r.ok or (cmd[0] == "vvp" and "done" not in r.stdout):
            raise RuntimeError(f"{problem.key} {cmd[0]} {r.stdout[-500:]}")
    return len(seq), sum(expected)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        stats = [check(p, Path(tmp)) for p in suite()]
        print(fingerprint(), len(stats), "references", sum(x for x, _ in stats), "edges",
              sum(y for _, y in stats), "high outputs")
