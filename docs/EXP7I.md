# Exp 7i — does supplying the sequence length or the first declaration improve transfer?

[Exp 7h](../results/exp7h.md) found that mixed-length GRPO often copied the
correct digits into a detector of another width. Among 1,152 draws on unseen
lengths, only 125 began with the demonstrated history size, and 111 of those
proved correct. This was a post hoc association. Here we intervene on what the
model receives, using fresh patterns and **no training**.

## Fixed inputs

Use the same Qwen3-1.7B snapshot at
`70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` and all nine adapters from the
Exp 7h evaluation. These are the original Exp 7f diverse starts, continued
SFT and mixed-length GRPO for seeds 2, 3 and 4. Freeze all weights and
configurations by the hashes in [the runner](../experiments/exp7i.py).
Check every pair at staging and loading. No selection or fitting.

Use 24 fresh 12-bit patterns and 24 fresh 14-bit patterns. At each length
choose six per combination of first bit and presence of proper self-overlap.
Exclude earlier assignments through Exp 7h, their reversals, complements
and reversed complements. Keep the original test splits sealed. These
lengths are absent from both fine-tuning stages. We have seen previous
evaluation results at these lengths. Pretraining exposure is unknown.

Manifest covering model revision, adapters, tasks and prompts
`5941bbbfc15196d8b05d8d99c68dcdb7bf32ff5bd1e6fa084a601291a729d741`.

## Three conditions

Use the same behavioral specification, reset semantics, interface and
evaluation in every condition. Let n be the target pattern length.

1. **Plain** uses the original every-edge prompt verbatim.
2. **Length** appends one newline and the sentence “The target pattern is
   12 bits long.” Substitute 14 on the longer tasks. Supply no code.
3. **Prefix** uses the plain prompt and starts the assistant answer with
   the opening sv fence, the given module interface and the declaration
   `logic [11:0] history;` for 12 bits or `logic [13:0] history;` for 14.
   End with a newline. The model supplies everything else, including any
   fill counter, reset, transition and output logic. No numeric hint is
   appended to the user message.

Apply the original chat template with thinking off. Count the prefilled
text as input. The three input lengths at 12 bits are 208, 218 and 235 tokens,
respectively. At 14 bits each is two tokens longer. Each condition receives
the same limit of 768 newly generated tokens and a 2,048-token context.
Store the complete assistant text with the prefix included exactly once
by the sampler. Extract and score that text using the unchanged checker.
Count replacement blocks, invalid outputs, duplicates and cutoffs in the
denominator. Report extracted history widths and their proof counts,
including unmatched and missing code. A different history size can be valid.

This comparison estimates the effect of each intervention as a whole.
Prefilling also supplies formatting, a variable name and part of an
implementation. Its effect cannot be attributed to width alone. A null
result for the sentence does not rule out other ways of conveying length.

## Matched sampling and verification

Use one vLLM engine, bfloat16, temperature 1, top-p 1, no top-k, and eight
draws per pattern. Pair the same eight sampling seeds across all 27
adapter and condition combinations. Rotate adapter order in blocks of 32
and cycle condition order within each adapter. Each condition appears
first twice per adapter and length. Check routing. There are 576 draws
per method, condition and length, totaling **10,368 draws** and 2,294,784
input tokens. No efficacy stopping.

Only an unbounded PROVEN receives credit. Use the existing dual-confirmation
rule for a lost output witness. Replay the schedule on CPU, checking metadata,
prompt token counts, prefix, source hash, verdict, reward and simulation
probes. Stop on tool errors, incomplete data or disagreement. Independently
simulate each distinct proven specification and source pair on all binary
streams of length n+1 following reset. Keep interrupted attempts separate.

## Decisions fixed before sampling

The primary population is the three mixed-length GRPO adapters. Test three
directional comparisons, length over plain, prefix over plain and prefix
over length. For each comparison require improvement at **both** lengths.
At each length sum the paired proof differences within each pattern over
the three starts and eight draws. Under exchangeability flip each pattern
total independently. Compute the exact one-sided upper tail including ties,
using 24 units per length. Equally weight all patterns, seeds and attempts.

For a comparison to succeed, each length must have a gain of at least five
percentage points, no negative seed difference and p below .05/3. This
Bonferroni threshold controls the three claims. Requiring both lengths is
an intersection-union test. Mark the comparison inconclusive if unknowns
plus timeouts exceed 2% for any compared adapter at either length. Failure
to show superiority does not establish equivalence. No pooled rescue test.

Report all three comparisons descriptively for frozen and continued SFT.
Report by length and seed, including statuses, mixed and solved groups,
token counts, cutoffs and declaration diagnostics. Inference is conditional
on these adapters. The study cannot establish learning from a new reward.

## Reproduction

Use the pinned flow image for audit and replay, and the pinned RL image for
sampling. Set `STARTS` and `FITS` to the completed Exp 7f and 7h roots,
respectively. Choose unused directories for `ADAPTERS` and `D`. Only the
staged adapter tree and the pinned model are needed for inference.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7i audit --jobs 3
python -m experiments.exp7i stage "$ADAPTERS" --starts "$STARTS" --fits "$FITS"
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7i sample "$D/draws.jsonl" --adapters "$ADAPTERS" --jobs 6
python -m experiments.exp7i verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7i crosscheck "$D/verified" --jobs 3
python -m experiments.exp7i analyze "$D/verified"
```
