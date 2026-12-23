# Exp 7k — can the specification convey length without an answer prefix?

[Exp 7i](../results/exp7i.md) found that appending a numeric hint helped
at 14 bits but hurt at 12. The 14-bit gain was concentrated on patterns
starting with 1. [Exp 7j](../results/exp7j.md) showed strong performance
when the answer already contained the right packed range. Here the model
must write the **entire answer**. We compare sentence placement with a
standard way of specifying a binary constant.

## Four matched inputs

Hold all behavioral requirements, the interface and the full-answer
instruction fixed. Use no assistant prefill. Each condition starts
from the original plain prompt.

| Condition | Change to the user message | Added input tokens |
|---|---|---:|
| Plain | None | 0 |
| After | Append the Exp 7i length sentence as a new line at the end | 10 |
| Before | Insert the identical sentence on its own line immediately before the sampling behavior | 10 |
| Literal | Replace just the target digits with a sized SystemVerilog literal, e.g. `12'b001010011011` | 3 |

The sentence reads “The target pattern is 12 bits long.” Use 14 for the
longer patterns. The literal supplies a size and the same digits already
specified in the plain condition. It also supplies syntax usable directly
in the comparison. No condition supplies a module body or state dimensions.
The literal comparison measures this combined representation change. The
before versus after comparison holds the words and input length fixed.

## Data, sampling and checks

Retain the nine hash-checked Qwen3-1.7B adapters and the sampling and
verification settings in [Exp 7i](EXP7I.md). No training. Select 32 fresh
patterns per length at 12 and 14 bits, eight in each combination of initial
bit and proper self-overlap. Exclude earlier orbits through Exp 7j, including
reversal and complement. These lengths remain absent from fine-tuning,
though they have been evaluated at earlier stages.

Manifest `6a06c5bb3cc6ed792543314ec2fa88847e6077b96b1691825806c45950306551`.

Pair the same eight sampling seeds per pattern across all 36 combinations
of adapter and condition. Rotate condition order so each condition occupies
each position twice per adapter and length. The 64 patterns yield 18,432
draws and 3,958,272 input tokens. Count duplicates, rejected designs, missing
code and cutoffs. The same 768-token generation limit applies to every draw.
Only unbounded proof earns credit. Require CPU replay of every response and
independent simulation of every distinct proof on all n+1-bit streams after
reset. Keep interrupted runs separate. No efficacy stopping.

## Decisions before sampling

Test four directional contrasts on the three mixed-length GRPO adapters.

1. Before over after isolates placement.
2. Before over plain tests adding the sentence ahead of the behavior.
3. Literal over plain tests the sized representation.
4. Literal over before compares that representation with the leading sentence.

For each contrast require at least five percentage points of gain, no
declining seed and exact one-sided p below .05/4 **at each length**.
Apply the Exp 7i sign-flip procedure to each length separately, keeping
all 24 paired observations within a pattern together. There are 32 pattern
units per length under the exchangeability assumption. Include ties in
the upper tail. The Bonferroni threshold covers the four claims. Each
claim requires both lengths. Unknowns plus timeouts exceeding 2% for any
compared adapter at either length make the comparison inconclusive.
Failure to show superiority does not establish equivalence.

Report all four conditions by seed and length, including proof rates,
mixed and solved groups, statuses, token counts and cutoffs. Supervised
comparisons and the after versus plain replication are descriptive.
Report the leading-bit split, exact literal copying, history sizes and
template diagnostics for every arm. These source checks do not affect
proof credit. Results are conditional on the existing fits.

## Reproduction

Use the Exp 7i staged inputs and pinned environment with a new run directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7k audit --jobs 3
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7k sample "$D/draws.jsonl" --adapters "$ADAPTERS" --jobs 6
python -m experiments.exp7k verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7k crosscheck "$D/verified" --jobs 3
python -m experiments.exp7k analyze "$D/verified"
python -m experiments.exp7i_diagnostics "$D/verified" --study exp7k
```
