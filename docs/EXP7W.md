# Exp 7w — does balancing clause order improve correctness across orders?

[Exp 7v](../results/exp7v.md) found systematic changes in which
action was implemented when the three invalid-edge commands changed
position. We test whether moving “ignore din” during supervised
training helps the model implement the requested rule in **all six**
orders on fresh words. Separately check retention on the original
wording. No reinforcement learning, model selection or test feedback.

## Matched supervision

Start each fit from one of three hash-checked Qwen3-1.7B adapters
from [Exp 7l](EXP7L.md), before invalid-edge supervision. For each
seed (2, 3, 4) and each of five [Exp 7t](EXP7T.md#training) rule
allocations, fit both curricula below. Keep all 30 fits. Four
allocations each withhold a different combination of history action
(hold or discard) and hit action (clear or retain). The control
includes all four. The runner calls discard `flush` and retain `keep`.

Use the same 48 words at 10, 11 and 13 bits, four slots per word,
and the exact Exp 7t replacement rule for omissions. Use the original
vocabulary throughout. H denotes history, T the hit output and I
“ignore din”, as in the [six prompts](EXP7V.md#design). Assign one
order to each word, shared by all its slots. Hold fixed the order of
H relative to T in every matched example. Only I changes position.

| Curriculum | I first | I middle | I last |
|---|---|---|---|
| Middle | 0 | 96 HIT, 96 TIH | 0 |
| Balanced | 32 IHT, 32 ITH | 32 HIT, 32 TIH | 32 HTI, 32 THI |

[Assignment](../experiments/exp7w.py) balances the leading bit and
overlap within each order. Balanced has eight words per order, two
or three per length. Each included rule has 64 examples in an
omission fit and 48 in a control. In Balanced that means 10 or 11
per order for omissions and eight for controls. This reallocates a
fixed example budget. It reduces exposure to the two middle orders.
It also changes adjacency and punctuation around the actions.

Keep target RTL, shuffle seed and optimizer settings matched within
pairs. Use answer-only loss, rank 16 LoRA, fresh optimizer, linear
decay from 0.00002 without warmup, microbatch one and accumulation
two. One epoch gives 96 updates over 192 examples. Check training
data, loss, updates and hashes. Audit the 192 training and 192
evaluation positive controls with proof and independent simulation.

Manifest `13b67f60ea192b92cd5ab8acabe84c1fc8f57c2a9bdcdde8d4090eb8e8e3be42`.

## Evaluation

Use 24 fresh words at each of 12 and 14 bits, six per combination
of leading bit and self-overlap. Exclude earlier assignments through
Exp 7v under reversal and complement. Preserve sealed splits. Request
only the omitted rule on each omission fit and all four rules on
controls. Weight all four rules equally. Use four draws per word,
rule, fit and order, 55,296 responses total. Match sampling seeds by
word and draw. Rotate the adapters, rules and order slots in four-word
blocks and balance which curriculum goes first within each length.

Use the [Exp 7v](EXP7V.md#design) pinned model and sampling procedure,
temperature one, cap 768, batches of 32 and no prefixes. Count every
response. Only an unbounded proof earns credit. Require full CPU
replay and the [Exp 7t checks](EXP7T.md#evaluation), including proofs
for alternative rule labels. Check compiler acceptance separately
and disclose any use of the [Exp 7v](EXP7V.md#design) late-declaration
exception. Keep original scores. Stop on incomplete data, unresolved
infrastructure errors or disagreement.

## Decisions before fitting

A matched set is one word, seed, requested rule and draw across six
orders. Compare Balanced minus Middle separately for the omissions
pooled and the all-four controls. Each group has 1,152 paired sets
per length (48 per word). Use both lengths for each decision.

* **All six.** Score one if all six responses are proven correct.
  Require a gain of at least five percentage points, no declining
  seed and one-sided p below .025 at each length. Use exact paired
  sign flips of the 24 word totals, including ties in the upper tail.
  This allows two directional claims, conditional on these fits and
  exchangeability of the paired word totals.
* **Original wording.** For HIT alone flag retention if the change
  is at least −5 points overall with no seed below −10 points at
  each length. This is a separate descriptive safeguard. It cannot
  establish statistical noninferiority.

If combined errors, unknowns and timeouts exceed 2% for any rule,
order, seed, curriculum and length in a group, both decisions for
that group are inconclusive. Report per-rule and per-order results,
seed changes, mixed and solved groups, directional errors, cutoffs
and tokens. A pooled gain can coexist with failure on individual
rules. This study does not test transfer to unseen vocabulary.

## Reproduction

Use the pinned environments and a new output directory. SOURCE
contains the three Exp 7l supervised adapter directories.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7w audit --jobs 3
mkdir "$D"
for seed in 2 3 4; do
  for m in hold_clear hold_keep flush_clear flush_keep all; do
    for c in middle balanced; do
      /opt/rl/bin/python -m experiments.exp7w train "$D" --arm "${c}_${m}_$seed" --source "$SOURCE"
    done
  done
done
/opt/rl/bin/python -m experiments.exp7w sample "$D/pilot.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7w verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7w crosscheck "$D/verified" --jobs 3
python -m experiments.exp7w analyze "$D"
```
