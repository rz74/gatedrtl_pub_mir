# Exp 7s — does proof reward restore composition under changed instructions?

[Exp 7r](EXP7R.md) tested adapters trained on three of four invalid-edge
rules. Giving the paraphrased output clause first was particularly hard
on the withheld discard/keep rule. We ask whether training on varied
instructions for the three seen rules helps transfer to that fourth
combination. Keep every discard/keep request out of continuation.
Use new words for every evaluation. This is a test of composition
within a fixed set of phrasings. Each phrasing appears in training.

## Matched continuation

Use all three Exp 7q three-rule adapters, with [frozen hashes](../experiments/exp7r.py).
Preserve each unchanged and fit two independent continuations from it.
Use the same Qwen3-1.7B base and [Exp 7l training settings](EXP7L.md#matched-continuations).
Use 48 optimizer steps, two prompts per step, fresh optimizers, LoRA rank
16, initial learning rate 0.00002, linear decay without warmup, norm limit
one and no checkpoint selection.

* SFT uses one formally verified solution per prompt, answer-only loss,
  microbatch one and accumulation two.
* GRPO generates eight on-policy completions per prompt at temperature
  one using native generation. Use microbatch two, accumulation eight,
  one iteration, group normalization, zero KL coefficient and
  the original GRPO loss. Only unbounded proof of the requested
  behavior earns a point. No expert answer or verifier explanation
  enters the update. Stop on training infrastructure errors and
  independently replay all 2,304 training responses.

Use all 32 existing Exp 7o training words of lengths 11 and 13.
Within each length, leading bit and overlap group, order by the
[study-specific hash](../experiments/exp7s.py). Assign one of the
four Exp 7r wordings to each word by a deterministic rotation.
Every wording has four words per length, half starting with one and
three with self-overlap. For each word use hold/clear, hold/keep
and discard/clear, yielding 96 prompts per fit. SFT and GRPO see
the same seeded shuffle. Match prompt and update counts, with
different supervision and training compute.

| Artifact | SHA-256 |
|---|---|
| Training manifest | `f191f5b7905d9db0a47e51e27ca7c2525b4b3b4c5b6c9305149eb8c98e0c977b` |
| Supervised data | `dffc147ebd56cbd71e5c452cde73be4797abc647b9cf1dddc969122fb1830126` |
| Evaluation manifest | `2a38dc5122133e3e725cd87262f9a434ee4a50cdf61954c2764c30aae81062c0` |

## Evaluation

Choose 24 fresh targets each at 12 and 14 bits, six per leading-bit
and overlap combination. Exclude prior assignments through Exp 7r,
including development words, up to reversal and complement. Leave
the original sealed sets untouched. These lengths were never used for
fine-tuning, though earlier evaluations used both. Pretraining exposure
is unknown.

Test all four rules in each of two formats from Exp 7r. **Both** is the
primary format with paraphrased instructions and output first.
**Original** measures retention. Use all nine adapters with matched
sampling seeds, eight draws per target, rule and format for each fit.
Rotate adapter order, rule order and which format comes first.
Require full responses without prefixes, feedback or repair. Use the
same sampling settings as Exp 7r. Count all 27,648 responses including
cutoffs and invalid submissions. Only an unbounded proof for the
requested rule earns credit.

Apply the Exp 7r evaluation checks and CPU replay. In particular, require
agreement on every original status, reward and source hash. Recheck
alternative behaviors by proof and independently simulate every distinct
successful source per task. Preserve the previous narrow diagnoses for
nonterminating loops and conversion failures. If a conversion failure
matches a different rule on the directed trace, require the separate
unbounded proof with earlier variable-select mapping. Preserve the
original error, zero reward and unclassified label. Stop on unresolved
errors, incomplete data or disagreements.

## Decisions before fitting

For **Both** test two endpoints separately.

1. **Seen** requires all three taught behaviors proven in a matched
   set with the same word, fit and sampling seed.
2. **Held** requires a proof on discard/keep. This directly tests
   transfer of the newly trained instruction format to the withheld
   combination.

For each endpoint compare GRPO with frozen, SFT with frozen, and GRPO
with SFT. Require at least five percentage points gained, no declining
seed and exact one-sided p below .05/6 at **each** length. Under
exchangeability flip the totals of the 24 paired observations per
word, including ties in the upper tail. Each claim is conditional on
the fitted adapters. Count timeouts, unknowns and errors together.
More than 2% for any compared fit seed, rule and length on Both makes
the corresponding contrast inconclusive.

Report both endpoints, all-four accuracy, single-rule rates, proof
behaviors, solved and mixed groups, per-seed effects, token use and
training checks. All-four comparisons and all Original results are
descriptive. Improvement on the three taught behaviors alone does
not establish transfer to the withheld combination. These are
correctness measurements, with no claim about area or timing.

## Reproduction

Use the pinned environments with a new output directory. Place the
three Exp 7q starts at `$SOURCE/three_{2,3,4}/adapter`.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7s audit --jobs 2
mkdir "$D"
for arm in sft_2 grpo_2 sft_3 grpo_3 sft_4 grpo_4
do
  /opt/rl/bin/python -m experiments.exp7s train "$D" --arm "$arm" --source "$SOURCE" --jobs 6
done
/opt/rl/bin/python -m experiments.exp7s sample "$D/pilot.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7s replay "$D" --jobs 3
python -m experiments.exp7s verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7s crosscheck "$D/verified" --jobs 3
python -m experiments.exp7s analyze "$D"
```
