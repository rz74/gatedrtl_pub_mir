# Exp 7h — can proof reward improve detectors at two unseen lengths?

[Exp 7g](../results/exp7g.md) showed that continuing on one length improved
accuracy on fresh patterns of that length while hurting transfer. Here both
training methods see interleaved lengths. We ask whether the gains extend to
new widths between and beyond the trained lengths, while checking familiar
widths separately. We do not reuse any Exp 7g fits or observations. This is a
new three-arm study. Different tasks across studies limit comparisons of the
two curricula.

## Starting points and exposure

Use the three original [Exp 7f](EXP7F.md) diverse adapters for Qwen3-1.7B
revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`, seeds 2, 3 and 4.
They saw lengths 7, 10, 11 and 13. Check their frozen weight and configuration
hashes before use. In this study, unseen means absent from the original
supervision and both continuations. Pretraining exposure is unknown.

| Length | New training prompts | Fresh evaluation prompts | Purpose |
|---|---:|---:|---|
| 10 | 32 | 16 | Familiar |
| 11 | 32 | 16 | Familiar |
| 12 | 0 | 24 | Interpolation |
| 13 | 32 | 16 | Familiar |
| 14 | 0 | 24 | Extrapolation |

All 192 patterns are disjoint up to reversal and complement, including against
all earlier assignments. Keep the original test sets sealed. Balance leading
bit at every length. Each training length contains 24 patterns with proper
self-overlap and eight without. This leaves sufficient fresh 10-bit patterns
to balance overlap and leading bit in evaluation. All evaluation lengths have
equal counts in the four crossed strata.

Manifest fingerprint
`56688f555d3fafe7f9ac55af373678f9b5e9dfe261f274c0e54d5c6281300801`.
Supervised JSONL SHA-256
`d8430fecb37f93fe328e13dab1acb605a8c61e5a0492e2a5b080622f65c59074`.

## Methods

Follow [the matched continuation recipe and verifier amendment](EXP7G.md).
For each seed keep one frozen copy. Continue two independent copies with
fresh optimizer state, one using answer-only SFT on the 96 audited shift
register and fill-counter answers, the other using GRPO on the same prompts
with eight on-policy responses per prompt. Shuffle all lengths together in
the same seeded order for both continuations. One pass, two prompts per
update, 48 updates per fit. No checkpoint selection or efficacy stopping.

Both use all-linear rank-16 LoRA, alpha 32, bfloat16 base, gradient checkpointing,
AdamW with no weight decay, gradient norm limit 1, initial learning rate 0.00002,
linear decay and no warmup. Use SFT microbatch one and accumulation two.
GRPO uses native generation, microbatch two and accumulation eight, loss type
`grpo`, group-normalized rewards, one iteration and zero KL coefficient. Award
one only for unbounded PROVEN. No example code, diagnostics, reasoning or repair
feedback to the GRPO policy. Report 2,304 training responses separately.
Training compute and access to correct solutions differ between methods.

Use the original every-edge behavioral prompts with no length hint. Evaluate
all nine adapters in one vLLM engine with matched prompt order and eight
sampling seeds per pattern, rotating adapter order in blocks of 32. Check
adapter routing. Use temperature 1, top-p 1, no top-k, thinking off, context
2,048 and maximum answer length 768. Count all 6,912 attempts including
duplicates, invalid syntax, missing code and cutoffs. Replay training scores
and evaluation on CPU and independently simulate every distinct successful
evaluation design on all n+1-bit streams after reset. Stop on unresolved tool
errors, replay disagreement or incomplete data. Preserve failed runs separately.

## Decisions before training

First compare GRPO with frozen SFT. Only if the joint test succeeds, test
GRPO superiority to continued SFT. At each stage require success at **both**
12 and 14 bits. There is no confirmatory pooled test or claim based on just
one of the lengths. Each length has 576 draws per method, 24 distinct patterns,
three paired seeds and eight draws per seed.

For each length, average paired proof-rate differences equally across patterns,
seeds and draws. Under exchangeability flip the sign of each pattern's total
difference across seeds and draws. Use the exact one-sided upper tail including
ties. Require p below .05, a gain of at least five percentage points and no
negative seed difference at each length. Requiring both tests is an
intersection-union test. If a compared adapter exceeds 2% unknown plus
timeout at either length, mark the stage inconclusive. Inference is conditional
on these three fitted starts and their continuations. Failure to show
superiority cannot establish equivalence.

At each familiar length report GRPO minus frozen and continued SFT minus
frozen. Flag a retention loss if GRPO falls more than five points below
frozen at any familiar length. This descriptive check does not establish
statistical noninferiority. Report all methods by seed and length, mixed
and solved groups, cutoffs, token use, statuses, exact template matches and
cases of copying the requested digits into a design sized for another length.
For the latter diagnostic, permit any fill-counter declaration width but
require the entire remaining template to match after whitespace removal.
Report by source width. No source heuristic changes proof credit.

## Reproduction

Use the pinned flow and RL images, the original Exp 7f root as `SOURCE`, the
same model snapshot and an unused output directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
D=results/raw/exp7h
python -m experiments.exp7h audit --jobs 3
for seed in 2 3 4
do
  for method in sft grpo
  do
    /opt/rl/bin/python -m experiments.exp7h train "$D" --source "$SOURCE" --arm "${method}_${seed}" --jobs 6
  done
done
/opt/rl/bin/python -m experiments.exp7h sample "$D/draws.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7h replay "$D" --jobs 3
python -m experiments.exp7h verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7h analyze "$D/verified"
python -m experiments.exp7h crosscheck "$D/verified" --jobs 3
python -m experiments.exp7h_diagnostics "$D"
```
