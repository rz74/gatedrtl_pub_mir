# Exp 7k — the best way to specify a pattern depended on its length

**None of the four preregistered GRPO comparisons passed at both unseen
lengths.** A sized binary literal raised the 12-bit proof rate from 7.4%
to 39.7%, but the 14-bit rate went from 17.8% to 17.2%. Putting the
length sentence before the behavior produced 50.4% at 14 bits and only
3.4% at 12 bits.

[Protocol](../docs/EXP7K.md) · [Aggregates](exp7k.json) ·
[Source diagnostics](exp7k_diagnostics.json) · [Answer prefix study](exp7j.md)

## Full answers, four specifications

The model wrote the entire answer. Each condition used the same interface,
clock, reset and overlapping match requirements. **Plain** gave the original
prompt. **After** appended the length sentence from [Exp 7i](exp7i.md).
**Before** moved that sentence immediately before the sampling behavior.
**Literal** replaced the bare pattern with a sized SystemVerilog binary
constant, without the sentence. The literal supplied syntax the model could
copy into its comparison. No prompt supplied a register declaration.

We kept all nine Qwen3-1.7B adapters fixed. Each cell contains 768 draws
over 32 fresh patterns, three fitted seeds and eight paired samples.
Patterns were balanced by first bit and self-overlap. We excluded earlier
assignments, reversals and complements. The lengths were absent from
fine-tuning but previously evaluated. Pretraining exposure is unknown.

| Bits | Adapter | Plain | After | Before | Literal |
|---|---|---:|---:|---:|---:|
| 12 | Frozen SFT | 54 (7.0%) | 32 (4.2%) | 19 (2.5%) | 233 (30.3%) |
| 12 | Continued SFT | 58 (7.6%) | 20 (2.6%) | 28 (3.6%) | 228 (29.7%) |
| 12 | GRPO | 57 (7.4%) | 41 (5.3%) | 26 (3.4%) | 305 (39.7%) |
| 14 | Frozen SFT | 122 (15.9%) | 240 (31.3%) | 256 (33.3%) | 260 (33.9%) |
| 14 | Continued SFT | 90 (11.7%) | 328 (42.7%) | 296 (38.5%) | 329 (42.8%) |
| 14 | GRPO | 137 (17.8%) | 323 (42.1%) | 387 (50.4%) | 132 (17.2%) |

## Paired GRPO tests

| Contrast | Bits | Gain in percentage points | Patterns improved / tied / worse | Exact one-sided p |
|---|---:|---:|---:|---:|
| Before minus after | 12 | −1.95 | 3 / 18 / 11 | 0.85022 |
| Before minus after | 14 | +8.33 | 15 / 1 / 16 | 0.15467 |
| Before minus plain | 12 | −4.04 | 4 / 14 / 14 | 0.99805 |
| Before minus plain | 14 | +32.55 | 29 / 0 / 3 | 2.68 × 10⁻⁷ |
| Literal minus plain | 12 | +32.29 | 29 / 3 / 0 | 1.86 × 10⁻⁹ |
| Literal minus plain | 14 | −0.65 | 15 / 1 / 16 | 0.57608 |
| Literal minus before | 12 | +36.33 | 29 / 1 / 2 | 5.12 × 10⁻⁹ |
| Literal minus before | 14 | −33.20 | 1 / 2 / 29 | >0.99999 |

Each contrast required a gain of at least five points, no declining
seed and p below .05/4 at **each** length. The exact one-sided sign-flip
test treats each pattern as one unit under exchangeability. The 24 draws
for a pattern stay together. Results are conditional on the three GRPO
adapters. The joint results do not establish equivalence. The supervised
comparisons and the after versus plain replication are descriptive.

## Seed variation and coverage

Each cell lists proof counts for seeds 2, 3 and 4, each out of 256,
followed by **mixed / solved** groups out of 96. A group has eight
draws for one seed and pattern. Mixed groups have both rewards and
solved groups have one or more proofs.

| Bits | Adapter | Plain | After | Before | Literal |
|---|---|---|---|---|---|
| 12 | Frozen SFT | 17, 20, 17 · 35/35 | 11, 13, 8 · 22/22 | 6, 6, 7 · 14/14 | 50, 100, 83 · 85/85 |
| 12 | Continued SFT | 19, 19, 20 · 39/39 | 12, 3, 5 · 15/15 | 15, 9, 4 · 21/21 | 59, 75, 94 · 79/79 |
| 12 | GRPO | 29, 10, 18 · 31/31 | 17, 14, 10 · 23/23 | 12, 11, 3 · 13/13 | 70, 177, 58 · 68/73 |
| 14 | Frozen SFT | 46, 37, 39 · 68/68 | 77, 89, 74 · 56/56 | 51, 121, 84 · 84/84 | 57, 124, 79 · 81/82 |
| 14 | Continued SFT | 22, 45, 23 · 54/54 | 86, 131, 111 · 48/55 | 27, 174, 95 · 73/77 | 119, 88, 122 · 86/86 |
| 14 | GRPO | 55, 43, 39 · 64/64 | 109, 120, 94 · 47/56 | 108, 190, 89 · 84/91 | 12, 40, 80 · 58/58 |

At 14 bits, moving the sentence earlier raised the number of solved
GRPO groups from 56 to 91. The 64 additional proofs overall came from
a gain of 70 for seed 3 and small declines for the other two seeds.

## Leading-bit replication

Each pair shows proofs for patterns starting with **0 / 1**, each out of
384 draws over 16 patterns.

| Bits | Adapter | Plain | After | Before | Literal |
|---|---|---|---|---|---|
| 12 | Frozen SFT | 39 / 15 | 2 / 30 | 14 / 5 | 126 / 107 |
| 12 | Continued SFT | 33 / 25 | 1 / 19 | 19 / 9 | 159 / 69 |
| 12 | GRPO | 35 / 22 | 7 / 34 | 17 / 9 | 197 / 108 |
| 14 | Frozen SFT | 50 / 72 | 27 / 213 | 151 / 105 | 135 / 125 |
| 14 | Continued SFT | 31 / 59 | 41 / 287 | 176 / 120 | 181 / 148 |
| 14 | GRPO | 41 / 96 | 32 / 291 | 207 / 180 | 83 / 49 |

The earlier observation about the appended hint replicated. At 14 bits
GRPO improved over plain by 195 proofs for patterns starting with 1 and
lost nine for patterns starting with 0. Moving the same words earlier
changed which patterns succeeded. For leading zeros, written digits
matched in 6/384 draws with the appended hint and 375/384 with the
earlier hint. For leading ones the corresponding counts were 376 and
342. These are descriptive diagnostics with matched prompt lengths.

## Copying digits and choosing a width

Counts below are for GRPO out of 768 draws. **Digits** checks a single
recognizable sized binary literal against the written pattern, before
padding or truncation. **History** requires the demonstrated module
header and first history declaration at the requested width, allowing
whitespace changes. **Template** counts proven sources matching the full
demonstration, first exactly after whitespace removal and then allowing
the fill-counter declaration width to vary.

| Bits | Input | Digits | History | Template exact / flexible | All proofs |
|---|---|---:|---:|---:|---:|
| 12 | Plain | 585 | 64 | 25 / 54 | 57 |
| 12 | After | 223 | 109 | 15 / 28 | 41 |
| 12 | Before | 350 | 61 | 11 / 20 | 26 |
| 12 | Literal | 750 | 348 | 109 / 290 | 305 |
| 14 | Plain | 731 | 153 | 56 / 135 | 137 |
| 14 | After | 382 | 629 | 203 / 267 | 323 |
| 14 | Before | 717 | 465 | 284 / 373 | 387 |
| 14 | Literal | 755 | 245 | 81 / 126 | 132 |

The literal condition made exact digit copying frequent at both lengths.
At 14 bits fewer than one third of GRPO draws began with the demonstrated
history size. The source checks cannot determine behavioral correctness.
Only unbounded formal proof earned credit.

## What to test next

Frozen SFT on literal prompts gave 30.3% and 33.9% proof rates with mixed
rewards in 85 and 81 of 96 groups. This provides room to measure learning
at both lengths. These are evaluation observations, so use fresh patterns
for a new comparison. Start from the original supervised adapters and
train on the same mixed lengths as Exp 7h using sized literal inputs.
Compare matched proof-reward and supervised continuations against frozen
starts. Test whether any gain persists when the literal size is removed.

## Verification and reproduction

| Input | Proofs | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain | 518 | 2,747 | 1,335 | 8 | 8 | 963,072 | 703,527 |
| After | 984 | 1,547 | 2,069 | 8 | 8 | 1,009,152 | 704,008 |
| Before | 1,012 | 1,907 | 1,663 | 26 | 26 | 1,009,152 | 717,671 |
| Literal | 1,487 | 2,961 | 157 | 3 | 3 | 976,896 | 699,248 |

We retained all 45 cutoffs and used the same limit of 768 new tokens.
All 18,432 responses replayed identically on CPU. Three 12-bit GRPO
seed 4 responses required the predeclared witness recovery, two in the
after condition and one literal. ABC and Yices confirmed failure with a
false hit after reset. Each received zero credit. No unknowns, timeouts
or unresolved errors remained.

Icarus independently simulated all 542 distinct proven specification and
source pairs over every binary stream of length n+1 after reset. All
12,697,600 streams and 199,786,496 clock edges agreed. See the
[protocol commands](../docs/EXP7K.md) for reproduction.
