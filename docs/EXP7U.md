# Exp 7u — separate clause order from vocabulary

[Exp 7t](../results/exp7t.md) changed both the wording of the two
invalid-edge actions and their order. With both changes, 2,902 of 4,608
withheld requests yielded a circuit that got only the hit action right.
Here we complete the two-by-two design on those same words and fits.
This is a preregistered follow-up informed by the two observed corners,
with no new training or model selection. The 48 words are previously
evaluated targets. All four sentence forms appeared in training.

## Matched inference

Freeze the [15 pairs of adapter hashes](../experiments/exp7u.py) from
Exp 7t. Preserve the base revision, temperature, token limit, ports,
task identity, adapter order, sampling seeds, rule order and 32-request
batches. Swap the two sentences in each batch for their counterparts
with the same vocabulary and opposite order. Only the sentence about
invalid edges changes. Below is the discard/keep example from the
[exact prompt generator](../experiments/exp7r.py).

| Format | Source | Sentence |
|---|---|---|
| Original | Exp 7t | On non-reset edges with valid=0, discard all history, ignore din and keep hit unchanged. |
| Reversed | New | On non-reset edges with valid=0, keep hit unchanged, ignore din and discard all history. |
| Paraphrase | New | On non-reset edges with valid=0, forget all earlier samples, ignore din and retain the previous value of hit. |
| Both | Exp 7t | On non-reset edges with valid=0, retain the previous value of hit, ignore din and forget all earlier samples. |

Request all four rules for every adapter and target in each new
format, eight draws per request. Keep all 46,080 new responses
including cutoffs and invalid submissions. Then repeat the first
two targets of each length in both earlier formats using the full
original batches, 3,840 additional responses. Compare exact text,
status, reward and proven behavior to the archived responses. These
checks measure reproducibility on four words. Exclude repeats from
all effects. Do not replace any previously scored request.

Use the [Exp 7t checks](EXP7T.md#evaluation). Replay every new
response locally. Only unbounded proof earns a point. Classify
alternative rules only when separately proven. Check every distinct
successful source per task in simulation, using the exact [Exp 7t
supplement](../experiments/exp7t_audit.py) if the same late declaration
recurs. Check strict compiler acceptance separately. Preserve original
scores and disclose any portability issues. Stop on mismatched
verdicts, unresolved errors, incomplete schedules or failed simulation.

Manifest `5a9e0ff2293b81cab639c89035c0eab2ab795cea5e22da9ff14ab98154d295cb`.
Require the same Exp 7t schedule and a matching digest of its ordered
responses, statuses, rewards and behavior labels before combining runs.

## Two primary comparisons

Compare **Reversed minus Paraphrase** on requests for the omitted
combination of each three-rule fit. This comparison uses only the new
rental. The contrast is also the difference between the average order
effect and the average vocabulary effect in the full factorial design.
Use all 2,304 matched pairs per length, weighting each omission equally.

1. **Proof rate** measures correctness of the requested circuit.
2. **Hit-only minus history-only rate** counts a proven match on only
   the output action as +1 and only the history action as −1. Assign
   zero to correct responses, neither action right and unclassified
   responses. Keep the full denominator. A shift in this measure can
   reflect a change in total errors, so report both components.

At each length, sum paired differences within each of the 24 target
words across all four omissions, three seeds and eight draws. Use
an exact two-sided sign-flip test under word-level exchangeability,
doubling the smaller inclusive tail and capping at one. Require an
absolute difference of at least five percentage points, no fit seed
moving in the opposite direction after pooling omissions, and
p below .025 at **both** lengths with the same direction. More than
2% errors, unknowns and timeouts combined for any included fit seed,
omission, new format and length makes the comparisons inconclusive.
Inference is conditional on the fitted models.

## Descriptive analysis

For both omissions and all-four controls, report per-rule counts,
joint correctness across formats, the two rates and their factorial
effects. Let O, R, P and B denote Original, Reversed, Paraphrase and
Both. The order effect is ((R−O)+(B−P))/2, the vocabulary effect is
((P−O)+(B−R))/2 and their interaction is B−P−R+O. Report single
changes relative to Original as well. The main effects balance the
two runs. The interaction can reflect a difference between runs,
even if the repeat controls agree. These comparisons cannot identify
an internal mechanism or establish transfer to unseen wording.

## Reproduction

Use the pinned environments, the adapter subdirectories of the 15
Exp 7t fits under `$SOURCE`, that study's verified draws and checks
under `$PRIOR` and a fresh output directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7u sample "$D/pilot.jsonl" --adapters "$SOURCE" --jobs 6
python -m experiments.exp7u verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7u crosscheck "$D/verified" --jobs 3
python -m experiments.exp7u analyze "$D/verified" --prior "$PRIOR"
```
