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

## Recovery for the observed conversion error

The original scoring process and the full CPU replay both stop the decision if even one
ERROR is present. The replay writes all per-response checks before raising. For an ABC
input conversion error involving a variable bit selection, use the following procedure
only after saving both original files.

```bash
python -m experiments.exp7b_recover results/raw/exp7b/draws.jsonl results/raw/exp7b/checks.jsonl results/raw/exp7b/recovered
python -m experiments.exp7b analyze results/raw/exp7b/recovered/draws.jsonl
```

This is an infrastructure repair introduced during sampling. The affected RTL contains
a Yosys `$shiftx` cell. During normal AIG generation, expanding this cell after undefined
values have been handled can introduce new undefined bits. The exporter then aborts.
First require a concrete failure from the original bounded flow at depth 24. Reproduce
the original conversion error on the same RTL, then map `$shiftx` earlier so the existing
undefined-bit handling sees the expanded logic. Require an ABC PDR failure as well.
Check both traces for a binary output mismatch after initialization. The recovery script
cannot award credit. It stops on any different error, missing witness or changed RTL hash.
Timings in the recovered records refer to the original attempt. Analysis still uses the
original frozen decision function.

## Post hoc word enumeration

After seeing the probe results, test every implementation passing the exact-pattern trace
with `python -m experiments.exp7b_words results/raw/exp7b/recovered`. Enumerate the full
set of words of the target length, reset before each word and keep valid high. Count traces
with a zero on reset and every prefix, followed by a one on the last edge. Check the word
with only the final bit toggled explicitly. This checks a finite subset of behavior.
