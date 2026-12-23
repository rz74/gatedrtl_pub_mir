# Exp 7l — can continuation on sized literal prompts teach transfer?

[Exp 7k](../results/exp7k.md) found that the original supervised starts
earned 30.3% and 33.9% proofs at untrained lengths when given the target as
a sized binary literal. The groups frequently contained both rewards. This
provides a plausible starting point for learning. Those observations informed
the design and are excluded from the new evaluation.

## Matched continuations

Follow the [Exp 7h design](EXP7H.md) from the same three original diverse
Exp 7f adapters, seeds 2, 3 and 4 on Qwen3-1.7B at
`70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. Reuse exactly its 96 training
patterns and the shuffled order for each seed, with 32 patterns at each of
10, 11 and 13 bits. Change only how the training prompt presents the pattern.
Replace the bare digits with a sized binary literal as in Exp 7k. The
behavioral specification, reference, verified SFT answers and proof rule
stay the same. Fit six new adapters independently. No Exp 7h updates carry
over into these fits.

One pass, two prompts per optimizer update, 48 updates per fit. Use all-linear
LoRA rank 16, alpha 32, bfloat16 base, gradient checkpointing, fresh AdamW,
no weight decay, norm limit 1, initial learning rate 0.00002 and linear decay
without warmup. SFT uses one verified answer per prompt, answer-only loss,
microbatch one and accumulation two. GRPO uses eight on-policy samples per
prompt, microbatch two, accumulation eight, native generation, group-normalized
rewards, one iteration and zero KL coefficient. Only an unbounded PROVEN earns
one point. GRPO receives no answer or diagnostic during continuation. Replay
all 2,304 GRPO responses and validate every fit. Same prompt and update
counts with different supervision and training compute. No checkpoint
selection or efficacy stopping.

Training manifest `f6b9ccddd1b4966540771a27abb38febbc5a26759d01c65572d937fdbefa283c`.
Supervised JSONL SHA-256 `60b3fdf521f20ec69476d8afa18c051e226da659c7937b4297bc343d6376b4b5`.
Evaluation manifest `ae7bb08d0a823956baa4cbdfe3a7ced15e97f0417d6155a7ccf370704a66e848`.

## Evaluation

Keep five adapters per seed. The primary comparison uses the original frozen
SFT, new literal-trained SFT and new literal-trained GRPO. Include the
previous plain-trained SFT and GRPO adapters from Exp 7h as descriptive
controls. Verify the hashes and route all 15 adapters in one engine.
The historical controls were trained in a different run. They do not
provide randomized evidence for a difference between training prompts.

Choose 24 fresh specifications per length at 12 and 14 bits, six per
combination of leading bit and proper self-overlap, disjoint up to reversal
and complement from every earlier assignment through Exp 7k. Keep the
original test splits sealed. Both lengths are absent from the supervised
and GRPO training stages. Earlier evaluations used these lengths and
pretraining exposure is unknown.

Generate the **entire answer** for each specification twice per sampling
seed, once with the sized literal and once with the original bare digits.
Pair the eight sampling seeds across the five methods, two prompts and
three starts. Rotate adapters and prompt order in blocks of 32. No feedback
between draws. Use temperature 1, top-p 1, no top-k, thinking off, 2,048
context and 768 new tokens. Count every one of 11,520 draws including
duplicates, missing code, cutoffs and rejections. Each method has 576 draws
per length and input form.

Apply the Exp 7h formal settings and narrow witness recovery. Replay all
verdicts, hashes and rewards on CPU. Independently simulate each distinct
successful evaluation source and task pair with Icarus on all binary streams
of length n+1 following reset. Require agreement before interpreting results.
Keep interrupted runs separate.

## Decisions before training

Use only fresh **literal** inputs for the three confirmatory contrasts.

1. Literal-trained GRPO over frozen SFT tests learning from proof reward.
2. Literal-trained SFT over frozen SFT tests learning from verified solutions.
3. Literal-trained GRPO over literal-trained SFT tests relative superiority.

For each claim require both lengths separately to gain at least five
percentage points with no declining seed and p below .05/3. Use an exact
one-sided sign-flip test under exchangeability, including ties. Combine
the 24 paired observations per pattern before flipping its sign, giving
24 pattern units per length. Correct across the three claims by Bonferroni.
Mark a comparison inconclusive if any compared adapter exceeds 2% unknown
plus timeout at either length. No pooled claim, equivalence claim or
post hoc reverse test. Inference is conditional on these starts and fits.

Report plain inputs separately as a descriptive check of whether any gain
persists without the size annotation. Report all methods by length, input,
seed, leading bit and history declaration size including statuses, token
counts, cutoffs, mixed and solved groups. Report the training rewards by
seed and length. Treat the two earlier continuations as context only.

## Reproduction

Use the pinned flow and RL images. Stage the Exp 7f starts under
`$SOURCE/diverse_{2,3,4}/train/adapter` and Exp 7h continuations under
`$SOURCE/{sft,grpo}_{2,3,4}/adapter`. Choose an unused run directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7l audit --jobs 3
for seed in 2 3 4
do
  for method in sft grpo
  do
    /opt/rl/bin/python -m experiments.exp7l train "$D" --source "$SOURCE" --arm "${method}_${seed}" --jobs 6
  done
done
/opt/rl/bin/python -m experiments.exp7l sample "$D/draws.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7l replay "$D" --jobs 3
python -m experiments.exp7l verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7l crosscheck "$D/verified" --jobs 3
python -m experiments.exp7l analyze "$D"
```
