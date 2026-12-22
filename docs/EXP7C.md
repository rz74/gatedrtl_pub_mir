# Exp 7c — does explicit sampling-edge timing help?

Frozen before model sampling on 2026-12-22. In [Exp 7b](../results/exp7b.md), seven skeleton
answers matched the exact word on time. All seven also fired when just the last bit changed.
This comparison tests a timing reminder without providing a transition expression.

## Paired intervention

Both arms receive the complete [Exp 7b skeleton](EXP7B.md) and must generate full RTL.
The control prompt is unchanged. The timing arm inserts exactly this text immediately
before the skeleton instructions.

> On a sampling edge, the stored state still describes only earlier samples. The current din is the final bit of the candidate match. Decide hit for this edge using that incoming bit as well as the prior history. A nonblocking assignment does not change the state read on the same edge.

This combines an explicit reminder about the incoming bit with an explanation of nonblocking
assignments. The treatment prompt is longer. There is no reference logic, example, repair
or syntax completion by the evaluator.

## Design

Use 48 fresh binary patterns, each with both every-edge and valid-qualified sampling.
Exclude reversal and complement orbits from all Exp 7 splits and Exp 7b, then sample one
representative per remaining orbit in deterministic hash order. Only five fresh length-eight
and eleven fresh length-nine orbits remain. Use all of them and 16 patterns each of length
ten and eleven. This exhausts the unused short orbits. Compare only paired arms within
this study. The length mix differs from Exp 7b.

Manifest SHA-256 over ordered problem records and both prompts is
`2303296b4476897891402fc6283bf18a7e50285178bb6ad85f9b10914172b778`.
Use Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` with the same inference
configuration as Exp 7b. Use one model load, bfloat16, thinking off, temperature 1, top-p 1,
no top-k, 2,048 context, 768 completion tokens, paired per-request seeds and alternating
order in batches of 64. Eight attempts per specification per arm yield 768 per arm.
Report all completions, including duplicates and cutoffs.

## Decision

Primary outcome is the difference in unbounded proof rate over all attempts, timing minus
skeleton. Only PROVEN earns credit. Swap both arms together within each pattern across
both protocols and all eight attempts. Use the exact one-sided sign-flip distribution
including ties. Require a positive difference and p below .05. Otherwise report no support.
Report inconclusive above 2% combined timeouts and unknowns in either arm. Incomplete
sampling or an unrecovered error blocks a decision. No replacement draws after inspection.

Replay every saved answer on CPU. Require identical extraction hashes, original statuses
and rewards. For the known variable-select conversion error only, require the
[two-counterexample recovery](EXP7B_CHECKS.md) with the unchanged score of zero.

Report status counts, decisive verdicts, proofs conditional on reaching a verdict, mixed
and solved groups, distinct proven sources, cutoffs and token counts by arm and cell.
For all candidates reaching a verdict, simulate their elaborated logic. First require
a low output on reset and every proper prefix, then a pulse on the final bit. The main
timing diagnostic requires this exact trace **and** silence throughout the same word with
only its final bit inverted, starting with reset again. Also report success on all one-bit
neighbors and on the full overlap, reset, pause and random probe suite. These nested
diagnostics are descriptive. Give counts over all attempts and identify how many reached
simulation. A timing probe can pass for a design that ignores most earlier bits. Neither
simulation nor a bounded pass earns credit. No training or transfer claims.

## Reproduction

Use a fresh output path in the pinned environment. Follow the Exp 7 inference preflight
and download the pinned model snapshot before sampling. Run the CPU audit separately from
inference. The final verification command reruns formal scoring, applies the specified
recovery when necessary and writes the complete report.

```bash
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
pytest -q tests/test_exp7c.py
python -m experiments.exp7c_audit --jobs 3
D=results/raw/exp7c
mkdir -p "$D"
/opt/rl/bin/python -m experiments.exp7c sample "$D/draws.jsonl" --jobs 6
python -m experiments.exp7c verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7c analyze "$D/verified/draws.jsonl"
```
