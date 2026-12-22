# Exp 7b — exploratory checks

These checks were added after freezing the [primary analysis](EXP7B.md), before any
paired model responses were available. They have no role in the reward or the decision.
Use the pinned flow image with the project on the Python path. Supply the original JSONL
and a new output path.

```bash
export PYTHONPATH=$PWD
pytest -q tests/test_exp7b_checks.py
python -m experiments.exp7b_checks results/raw/exp7b/draws.jsonl results/raw/exp7b/checks.jsonl --jobs 3
```

First validate the full schedule and rerun extraction and formal scoring of the original
responses. Require the same source hashes, verdicts and rewards. On each formal failure,
classify the first mismatch after initialization in the saved witness. A missed pulse
and a spurious pulse can both occur in one implementation. The witness describes one
solver-selected trace.

For every candidate with a decisive verdict, have Yosys emit the elaborated netlist and
simulate it with Icarus. Use a Python string-history oracle and inspect the registered
output after every rising edge. The three increasingly strict checks are cumulative.

1. Reset, then supply the exact requested pattern without pauses. Require zero on reset
   and all earlier edges, followed by a one on the last edge.
2. Also try each single-bit change of the pattern with a fresh synchronous reset before
   each word. Require no hits on any of these traces.
3. Continue with the reference audit vectors, including all possible self-overlaps,
   back-to-back matches, interrupted prefixes, invalid cycles where applicable, and 128
   pseudorandom edges seeded by the specification key.

An unknown output fails the corresponding strict comparison. Track whether the output was
ever high anywhere in this finite sequence. Simulation cannot establish an unbounded proof
or identify all causes of failure. These probes distinguish progress on simple transitions
from changes in how much code reaches the solver. The populations reaching simulation can
differ between arms.
