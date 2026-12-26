# Exp 7t — rotate the withheld rule with an all-four control

[Exp 7s](../results/exp7s.md) found that changed wording elicited
hold/keep when discard/keep was requested. Is this particular combination
hard even with demonstrations? Does the error move when a different
combination is withheld? We compare five supervised curricula from
the same starting points. No reinforcement learning or model selection.

## Training

Use the three Qwen3-1.7B supervised adapters from [Exp 7l](EXP7L.md),
before any of our invalid-edge training. Check both starting hashes
per seed against [the frozen list](../experiments/exp7m.py). Using
later paired adapters would expose hold/clear before its omission.
Prior pretraining exposure is unknown.

Keep the reset priority, ports, sampling behavior and references from
[Exp 7p](EXP7P.md). On a non-reset invalid edge, history can hold or
be discarded and the hit output can clear or retain its previous value.
The code uses `flush` for discard and `keep` for retain. A method
named after a rule **omits** that combination for the entire fit.
The `all` control demonstrates all four combinations for every word.

Use the same 48 training words as [Exp 7o](EXP7O.md), 16 each at
10, 11 and 13 bits. Give each word one of the four [Exp 7r](EXP7R.md)
phrasings. Within each length each phrasing gets four words, two per
leading bit and three with self-overlap. Use four slots per word.
In each omission curriculum replace just the missing slot with a
repeat of one of the remaining three rules for the same word and
phrasing. Rotate the repeat deterministically across words and lengths
using [the assignment code](../experiments/exp7t.py). Every taught rule
then occurs 16 times per phrasing in an omission fit or 12 times in
the control. This comparison measures the effect of allocating a fixed
budget to full coverage versus repetition. It cannot isolate the effect
of removing examples at fixed exposure to every remaining rule.

Use seeds 2, 3 and 4, independently continuing each start five ways.
Match the seed shuffle, target, phrasing and all unaffected slots.
Use the [Exp 7o optimizer settings](EXP7O.md#three-arms-per-seed) for
one epoch of 192 examples, 96 updates per fit. Use answer-only loss,
rank 16 LoRA, a fresh optimizer, learning rate 0.00002, linear decay,
no warmup, microbatch one and accumulation two. Keep all 15 fits.
Check full data, step count, finite losses, adapter hashes and updates.
Check all 192 training and 192 evaluation reference pairs against the
independent stream oracle and prove all positive controls before fitting.

Manifest `19514b4d7a8afd4ba1667e7edd08d74dd6e5c0441d772bfa2c9cf5b36b55bfcb`.

| Omitted | Training file SHA-256 |
|---|---|
| Hold/clear | `aa249446e5a3cd099477067f219dc57e14534659d4491615a0753c78fc3223f4` |
| Hold/keep | `d26e98dc637d72dcf35e8ef1ab5d6725191fe6afc5896ff339e6f6d2aff4ff0e` |
| Discard/clear | `d1054c3e4b19683e259882e8c3b91f3fef432131ee02ac21eb1c50320c8ba8f5` |
| Discard/keep | `688443cd6204c72dae97819e122598d8fec3e5e59568165ff7ae066dec20e171` |
| None | `fb4c6696a64688a4d81061d721dbc53e67ee52623f0c35a41ce231325d03f244` |

The pinned tokenizer gives 32,832, 32,896, 32,256, 32,320 and
32,576 supervised answer tokens respectively in table order. Matching
example and update counts leaves small differences in token counts.

## Evaluation

Use 24 fresh 12-bit and 24 fresh 14-bit words, six per combination
of leading bit and self-overlap. Exclude all previous assignments
through Exp 7s under reversal and complement. Preserve sealed splits.
Evaluate all four requests in Original and Both (paraphrased with
the output clause first). Both formats occur in training. Use eight
matched draws per word, fit, rule and format, 46,080 in total. Rotate
adapter and rule order and balance which format comes first.
Use the [Exp 7s sampling and verification procedure](EXP7S.md#evaluation).
Retain every cutoff and invalid submission. Only an unbounded proof
earns credit. Replay every response and simulate every distinct
successful source per task. Require proof for alternative behavior
labels. Keep diagnosed errors unclassified with zero reward. Stop for
unresolved infrastructure errors, incomplete data or disagreements.

## Decisions before fitting

For each of four rules in each of two formats compare the all-four
control with the fit omitting that rule, on requests for that rule
only. Eight directional claims. Require a gain of at least five
percentage points, no declining seed and a one-sided exact paired
sign-flip p below .05/8 at **each** length. Flip the difference in
total proofs per word across 24 matched observations, including ties
in the upper tail. Any compared seed above 2% combined errors,
unknowns and timeouts at a tested length makes the corresponding
claim inconclusive. Interpret tests conditional on these fits and
exchangeability of paired word totals. A missed criterion does not
establish equivalence.

Report control and omission accuracy, mixed and solved groups, effects
by seed, token use and matched success on all four requests. Also
report joint success on the three demonstrated rules in each omission
fit. On withheld requests classify proven behaviors by which requested
actions they satisfy. A history-only match keeps the requested history
action and substitutes its only demonstrated output partner. A hit-only
match does the converse. Report both counts, neither and unclassified
over all attempts. Compare these patterns descriptively across omissions
and formats. A weak control limits interpretation of a small gap.
Original and Both differ in vocabulary as well as order. Comparisons
across formats here cannot isolate the cause of any change.

## Reproduction

Use the pinned environments, a fresh output directory and the three
Exp 7l supervised starts at `$SOURCE/sft_{2,3,4}/adapter`.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7t audit --jobs 3
mkdir "$D"
for seed in 2 3 4
do
  for method in hold_clear hold_keep flush_clear flush_keep all
  do
    /opt/rl/bin/python -m experiments.exp7t train "$D" --arm "${method}_$seed" --source "$SOURCE"
  done
done
/opt/rl/bin/python -m experiments.exp7t sample "$D/pilot.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7t verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7t crosscheck "$D/verified" --jobs 3
python -m experiments.exp7t analyze "$D"
```
