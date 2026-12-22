# Exp 7d — explicit history storage and a fill counter

Frozen before sampling on 2026-12-22. In [Exp 7c](../results/exp7c.md), three designs
recognized the target and rejected all one-bit changes. Each missed the same match
after a preceding one. Here we test whether supplying the state representation helps
Qwen3-1.7B implement the remaining transitions.

## Intervention

Both arms use the original [Exp 7b](EXP7B.md) instructions and require a complete
synthesizable module. Neither includes the extra timing paragraph from Exp 7c.

- **Skeleton** supplies the existing rising-edge process, synchronous reset priority,
  valid gating and output clearing. Comments mark the missing state and logic.
- **State** also declares an N-bit history register with the newest bit at position zero
  and a counter that saturates at N. Both reset to zero. The supplied counter increments
  only on accepted samples. The history update, comparison, condition for a full match
  and assignment of the output on a sampling edge are left to the model.

The scaffold supplies an algorithmic choice and some working logic. This measures
assisted generation. The effects of register width, the counter and extra prompt tokens
cannot be separated. The model may rewrite the scaffold. Score every answer as returned
without insertion, repair or retries.

## Paired design

Exclude complement and reversal groups from all prior splits and both follow-ups.
The shorter lengths are exhausted. Select 48 fresh patterns by deterministic hash
order, six in each combination of length (10 or 11), first bit and presence of a proper
self-overlap. Use both every-edge and valid-qualified protocols. The manifest SHA-256
including both prompts is
`37f26ad9d277bc49901899e799643d626aebe541d73771ccf956d9034b14c787`.

Use Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. One model load,
bfloat16, thinking off, temperature 1, top-p 1, no top-k, 2,048 context and 768 completion
tokens. Eight paired request seeds per specification, adjacent arms in alternating order
in batches of 64. All 768 attempts per arm count including duplicates and cutoffs.

## Decision and diagnostics

Use the existing unbounded reset-aware equivalence gate. Only PROVEN earns credit.
The primary outcome is state minus skeleton proof rate. Under exchangeability flip
both arms together within each pattern across all draws and both protocols. Count ties
in the exact one-sided upper tail. Support requires a positive difference and p below
.05. Otherwise report no support. Above 2% combined timeouts and unknowns in either arm
report inconclusive. Require the full schedule, CPU replay and agreement of source
hashes, rewards and initial statuses. Apply the [two-witness recovery](EXP7B_CHECKS.md)
only to the previously observed variable-select conversion error. Any other unresolved
tool error blocks a decision. Keep the archived responses unchanged.

Report status counts, decisive comparisons, conditional proof rates, solved and mixed
groups, distinct proven sources, cutoffs and token usage. Break down by sampling protocol
and length, first bit and self-overlap. An unguarded zero-initialized shift register can
prove on leading-one patterns. Report any such concentration explicitly. A positive
result confined to that subset cannot establish that the model handles partial history.

Retain the [Exp 7c probes](EXP7C.md) for every decisive candidate. For those recognizing
the exact word and rejecting every one-bit change, test the target again after reset
alone, after an additional zero and after an additional one. Also test dropping its
first bit after reset. Require every output to match the string oracle on each stream.
These diagnostics are descriptive and never give proof credit. This study neither
evaluates training nor opens any held-out split.

## Reproduction

Run the CPU audit in the pinned flow image. For sampling follow the Exp 7 tool and
weight preflight. Use a fresh directory. Keep every original response for CPU replay.

```bash
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
pytest -q tests/test_exp7d.py
python -m experiments.exp7d_audit --jobs 3
D=results/raw/exp7d
mkdir -p "$D"
/opt/rl/bin/python -m experiments.exp7d sample "$D/draws.jsonl" --jobs 6
python -m experiments.exp7d verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7d analyze "$D/verified"
```
