# Exp 7v — rotate all three invalid-edge clauses

[Exp 7u](../results/exp7u.md) found that a circuit often got only
the output action right when that instruction came first. The history
action then came last. We can change these positions separately by
moving “ignore din” while keeping the words and required circuit fixed.
This follow-up tests all six permutations on the same model fits and
targets. No training, repair, feedback or model selection.

## Design

Use the original vocabulary from [Exp 7r](EXP7R.md). In the
[runner](../experiments/exp7v.py) H denotes the history action,
T the hit action and I the instruction to ignore din. After
“On non-reset edges with valid=0,” the six hold/clear requests read
as follows. Substitute the other actions without changing the
sentence frame. Every instruction retains the same tokens in its
clauses and the same total token count. The port list, synchronous
reset priority, valid-edge behavior and references remain fixed.

| Ignore position | History before hit | Hit before history |
|---|---|---|
| First | IHT — ignore din, hold history and set hit=0. | ITH — ignore din, set hit=0 and hold history. |
| Middle | HIT — hold history, ignore din and set hit=0. | TIH — set hit=0, ignore din and hold history. |
| Last | HTI — hold history, set hit=0 and ignore din. | THI — set hit=0, hold history and ignore din. |

Only the middle placement appeared in the stall training. Changing
placement also changes adjacency and which command follows “and”.
Treat the contrasts as tests of sentence order. They cannot identify
an internal mechanism or separate all grammatical effects.

Reuse the 15 [frozen adapters](../experiments/exp7u.py) from
[Exp 7t](EXP7T.md). For each requested rule compare the fit omitting
that rule to the all-four control for the same seed. Keep all four
omissions equally weighted. We omit requests for the other three
taught rules in each omission fit. Use all 48 prior targets, 24 each
at 12 and 14 bits. Use the first four sampling seeds per word from
Exp 7t, also matched with Exp 7u. Sample all six orders anew. This
gives 27,648 responses across 15 fits. The main analysis uses only
this run. Earlier results informed the hypotheses.

Use the same pinned base revision, sampling settings, temperature one,
768-token cap and 32-request batches as in Exp 7u. Each block covers
four words. Rotate adapter order and cycle the six orders through
all six slots once per requested rule, fit and length. No prefixes.
Count every response, including cutoffs. Only an unbounded proof
earns credit. Validate the task, seed, adapter and token counts.
Require a full CPU replay and [Exp 7t verification](EXP7T.md#evaluation).
Check compiler acceptance separately. If Icarus fails to compile,
require the [previous late-declaration diagnostics](../experiments/exp7t_audit.py)
from Icarus and Slang before trying the unchanged source in Verilator
against the same stream oracle. Disclose exceptions and preserve
original scores. Stop on unresolved errors, disagreement or missing data.

Manifest `9152a016534e27c7dad6751f628135102b06d248b1daac6bd97fd46090a71b21`.

## Three decisions before sampling

Use the omission fits. Score a proven match on the hit action alone
as +1, a proven match on the history action alone as −1 and all other
outcomes as zero. As in Exp 7u, a match on only one action requires
a separate proof of the alternative circuit behavior. Include every
draw in the denominator. For each placement of I, take the difference
in mean score between the right and left columns above. Denote these
differences by F, M and L for first, middle and last.

1. **Average order effect** is (F + M + L) / 3. A positive change
   means more errors favoring the hit action when hit precedes history.
2. **Earlier action position** is M − F. Moving I from first to
   middle brings the earlier action from second to first while the
   later action remains last.
3. **Later action position** is M − L. Moving I from last to middle
   pushes the later action from second to last while the earlier
   action remains first.

Test each contrast separately at both lengths. Pair on word, requested
rule, fit seed and draw, then sum within each word. Keep all 48 paired
sets per word together. Under exchangeability use exact two-sided
sign flips of the 24 word totals with inclusive tails. Double the
smaller tail and cap at one. Require magnitude at least five percentage
points, p below .05/3 and no opposing seed after pooling rules, at
**both** lengths in the same direction. If errors, timeouts and
unknowns combined exceed 2% in any omission cell defined by rule,
order, fit seed and length, declare all three decisions inconclusive.
Inference is conditional on the fits. A missed contrast does not
establish position independence.

Report both single-action counts and proof rates for each order,
including per-rule and control results. Describe the number of matched
sets that pass all six orders, seed effects, mixed and solved groups,
cutoffs, training exposure and token use. Correctness and control
comparisons are descriptive. The signed error score can change when
the total error rate changes.

## Reproduction

Use the pinned environments, a fresh output directory and the 15
Exp 7t adapter subdirectories under `$SOURCE`.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7v sample "$D/pilot.jsonl" --adapters "$SOURCE" --jobs 6
python -m experiments.exp7v verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7v crosscheck "$D/verified" --jobs 3
python -m experiments.exp7v analyze "$D/verified"
```
