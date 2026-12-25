# Exp 7r — change the stall wording and clause order independently

[Exp 7q](../results/exp7q.md) taught three stall rules and withheld
discard/keep. Its three supervised adapters proved 62.6% of the
withheld requests. Of the 721 successful answers, 717 matched the
expected combined template with an explicit or implicit hit hold.
Here we ask how much the result depends on the exact instruction.

## One sentence, four versions

Retain the [Exp 7p semantics](EXP7P.md), including synchronous
active-high reset, registered output timing and overlapping matches.
Each target has four rules formed by crossing history hold or discard
with hit clear or keep. Change only the invalid-edge sentence. For the
withheld combination the four versions are

| Version | Instruction |
|---|---|
| Original | On non-reset edges with valid=0, discard all history, ignore din and keep hit unchanged. |
| Reversed | On non-reset edges with valid=0, keep hit unchanged, ignore din and discard all history. |
| Paraphrase | On non-reset edges with valid=0, forget all earlier samples, ignore din and retain the previous value of hit. |
| Both | On non-reset edges with valid=0, retain the previous value of hit, ignore din and forget all earlier samples. |

For the other options, replace “hold history” with “preserve all
earlier samples” and “set hit=0” with “drive hit low”. Preserve
“ignore din” in the middle. Reversal leaves token counts unchanged.
Paraphrasing adds zero to five tokens. This tests one paraphrase
family, including its token-length effects. It cannot isolate individual
words or establish robustness to arbitrary language.

## Inputs and matching

Use all three final three-rule adapters from Exp 7q, verified by
[weight and configuration hashes](../experiments/exp7r.py). No
training, selection, prefills, feedback or repair. Preserve sealed
splits and exclude earlier assignments through Exp 7q under complement
and reversal. Take 24 fresh evaluation targets at each of 12 and 14
bits, six per leading bit and self-overlap combination. Use the same
eight draw seeds per word across all requests and fits. Rotate rule,
adapter and version order. Each version occupies each position three
times per rule, length and adapter in blocks of two words.

Each evaluation cell has 576 attempts per rule, version and length,
18,432 draws total. Generate full modules with the [previous sampling
settings](EXP7P.md), temperature one and 768 new tokens maximum.
Include duplicates, cutoffs and invalid responses. Confirm prompt
identity for Original, pinned token counts and the same formal
reference for each version of a given rule and word.

Separately include four fresh 13-bit **development** words, one per
leading bit and overlap combination, with the same four versions,
four rules and eight draws on each fit. These 1,536 attempts serve
only to screen reward coverage. Measure mixed groups for the three
supervised rules separately from discard/keep. For a follow-up
preserving withheld composition, look for at least 12 mixed groups
out of 48 per fit across the three seen rules and four versions.
This is a feasibility screen on four targets. Exclude these targets
and all evaluation words from future training.

Study manifest `a59bf86ab064d07113ea29bfd25dc841545015ba3637d552c204f2f496e723d5`.

## Endpoints fixed before inference

Use the [Exp 7q proof gate and independent checks](EXP7Q.md#evaluation).
Only a requested-rule unbounded proof earns one. Recheck all 19,968
draws on CPU, label other behaviors only with a separate proof and
cross-check distinct successes by task and source with Icarus. Retain
the two previously diagnosed ERROR cases as zero-credit, unclassified
outcomes only when the [existing checks](../experiments/exp7q.py)
succeed. These require a confirmed nonterminating loop or reproducible
variable-select conversion error with two witnesses and no matching
directed trace. Stop on unresolved errors, inconclusive alternative
proofs, incomplete data or disagreement. More than 2% errors, unknowns
and timeouts together in any evaluation rule by fit, length and version
makes the primary and loss decisions inconclusive.

For operational robustness require **all four versions at both lengths**
to meet these thresholds.

* At least 80% proofs for each hold rule. At least 50% for each
  discard rule with each fit solving at least half the targets in
  eight draws for each discard rule.
* At least 50% of matched sets with proofs on all four rules. A set
  fixes word, fit, draw seed and version.
* At most ten percentage points lost relative to Original on each of
  discard/keep and all-four accuracy. Report the absolute Original
  check separately so a weak baseline is visible.

Test three directional loss claims on discard/keep, comparing each
changed version with Original. Require at least five percentage points
lost and one-sided p below .05/3 at **each** length. Use exact sign
flips of paired pattern totals under exchangeability, keeping all 24
draws for a word together and counting ties in the tail. Report paired
transitions, fit-specific changes and pattern counts. Report clause
order effects within each wording and wording effects within each order
descriptively, including the difference of those effects. The thresholds
measure different properties. A small reproducible loss can coexist
with operational robustness. A failed loss test cannot establish
equivalence. All inferences are conditional on the three fitted models.

## Reproduction

Use the pinned tools with the Exp 7q `three_{2,3,4}/adapter` folders
under `$SOURCE` and a fresh output directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7r audit --jobs 3
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7r sample "$D/pilot.jsonl" --adapters "$SOURCE" --jobs 6
python -m experiments.exp7r verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7r crosscheck "$D/verified" --jobs 3
python -m experiments.exp7r analyze "$D/verified"
```
