# Exp 7h — mixed-length training improved familiar lengths but missed the transfer target

**Proof-reward GRPO improved on new 10-, 11- and 13-bit patterns. It did
not establish a gain on unseen lengths.** At 12 bits the proof rate rose
from 7.3% to 9.0%. At 14 bits it fell from 14.4% to 10.9%. Continued
supervised fine-tuning (SFT) also scored below frozen SFT at both unseen
lengths. A common failure was copying the right digits into a detector
sized for a different sequence length.

[Preregistered protocol](../docs/EXP7H.md) · [Aggregate results](exp7h.json) ·
[Exploratory declaration counts](exp7h_prefix.json) · [Single-length study](exp7g.md)

## Unseen lengths

| Length | Frozen SFT | Continued SFT | Proof-reward GRPO | GRPO minus frozen | One-sided p |
|---|---:|---:|---:|---:|---:|
| 12, interpolation | 42/576 (7.3%) | 35/576 (6.1%) | 52/576 (9.0%) | +1.74 pp | 0.2021 |
| 14, extrapolation | 83/576 (14.4%) | 46/576 (8.0%) | 63/576 (10.9%) | −3.47 pp | 0.9513 |

Each length had 24 fresh patterns. The exact sign-flip test treats each
pattern as one unit, keeping the three paired training seeds and eight draws
per seed together. At 12 bits GRPO improved on six patterns, tied on 14 and
lost on four. At 14 bits it improved on six, tied on six and lost on 12.

The first comparison required at least five percentage points of gain,
p below .05 and no declining seed **at both lengths**. Neither length passed.
Seed 3 declined at 12 bits and seeds 2 and 4 declined at 14 bits. The
confirmatory comparison against continued SFT therefore remained untested.
These results do not establish equivalence. Inference is conditional on the
three fitted starts and their continuations.

## Familiar lengths

| Length | Frozen SFT | Continued SFT | GRPO | SFT minus frozen | GRPO minus frozen |
|---|---:|---:|---:|---:|---:|
| 10 | 236/384 (61.5%) | 294/384 (76.6%) | 301/384 (78.4%) | +15.10 pp | +16.93 pp |
| 11 | 210/384 (54.7%) | 261/384 (68.0%) | 265/384 (69.0%) | +13.28 pp | +14.32 pp |
| 13 | 70/384 (18.2%) | 265/384 (69.0%) | 168/384 (43.8%) | +50.78 pp | +25.52 pp |
| **All familiar** | **516/1,152 (44.8%)** | **820/1,152 (71.2%)** | **734/1,152 (63.7%)** | | |

No familiar length triggered the descriptive retention flag of a drop
greater than five points for GRPO. Continued SFT's largest advantage over
GRPO was at 13 bits. These comparisons are descriptive, with 16 patterns
per length. Exp 7g used different evaluation patterns and three times as
many 13-bit training prompts. Comparing the two studies cannot isolate
the causal effect of changing the curriculum.

## Seeds and coverage

Each cell gives proof counts for seeds 2, 3 and 4, followed by **mixed /
solved** group counts across seeds. A group contains eight draws for one
pattern and seed. Mixed groups have both rewards. Solved groups have at
least one proof and include the mixed groups.

| Bits | Draws per seed | Groups per method | Frozen SFT | Continued SFT | GRPO |
|---|---:|---:|---|---|---|
| 12 | 192 | 72 | 13, 16, 13 · 32/32 | 12, 10, 13 · 31/31 | 26, 12, 14 · 32/32 |
| 14 | 192 | 72 | 33, 25, 25 · 47/47 | 9, 23, 14 · 33/33 | 26, 26, 11 · 41/41 |
| 10 | 128 | 48 | 79, 77, 80 · 42/46 | 98, 87, 109 · 29/47 | 103, 94, 104 · 29/47 |
| 11 | 128 | 48 | 71, 70, 69 · 46/48 | 94, 77, 90 · 46/48 | 92, 105, 68 · 27/44 |
| 13 | 128 | 48 | 24, 25, 21 · 39/39 | 95, 73, 97 · 44/48 | 67, 31, 70 · 44/45 |

At 12 bits, GRPO earned ten more proofs than frozen SFT but covered the
same number of groups. At 11 bits its higher proof rate came with fewer
solved groups. A higher per-draw rate can coincide with narrower coverage.

## Where the width went wrong

The preregistered diagnostic required the entire demonstrated design to
match after whitespace removal, allowing the fill-counter declaration width
to vary and requiring the requested digits. Each row covers 576 draws.
The final column includes **all** mismatched source widths, including the
11- and 13-bit columns. The aggregate gives the full width distribution.

| Request | Method | Requested width | 11-bit source | 13-bit source | Any other width than requested |
|---|---|---:|---:|---:|---:|
| 12 | Frozen | 40 | 207 | 81 | 348 |
| 12 | SFT | 32 | 171 | 254 | 448 |
| 12 | GRPO | 47 | 243 | 114 | 374 |
| 14 | Frozen | 86 | 100 | 158 | 398 |
| 14 | SFT | 45 | 18 | 423 | 489 |
| 14 | GRPO | 65 | 60 | 319 | 447 |

None of these wrong-width matches earned a proof. They account for 374/524
GRPO failures at 12 bits and 447/513 at 14 bits. In particular, on 14-bit
requests both continuations frequently selected a complete 13-bit design.
The stricter exact template, including counter width, accounted for 36/42,
32/35 and 19/52 proofs at 12 bits, and 75/83, 45/46 and 30/63 at 14 bits,
in frozen, continued SFT and GRPO order.

### Exploratory check of the first declaration

We then matched just the module header and the first history register
declaration in the extracted RTL, ignoring whitespace. This check was
added after seeing the results. It ignores the rest of the implementation,
including the bit string. Each cell gives proofs over draws in that category.

| GRPO request | History width equals requested length | Different width | Unmatched or no code |
|---|---:|---:|---:|
| 12 | 48/52 | 1/511 | 3/13 |
| 14 | 63/73 | 0/492 | 0/11 |

The demonstrated history width appeared in just 125 of 1,152 unseen-length
GRPO draws. Of those, 111 proved correct. One design with an 11-bit history
also proved correct for a 12-bit request. It compared the previous 11 bits
together with the current input. No source matching rule affected credit.

This association suggests a useful intervention. With the same adapters,
compare ordinary prompts, an explicit numeric length and a supplied history
declaration. Match the number of draws and token limits and score the complete RTL.
The length hint tests whether stating the count helps. The declaration
tests how often the remaining logic can be completed when the first size
choice is supplied. The observed conditional success rate cannot predict the
effect of forcing a prefix. Use fresh specifications for a prospective test.

## Training and checks

Each seed started from its own [Exp 7f](exp7f.md) diverse Qwen3-1.7B
adapter, previously trained at 7, 10, 11 and 13 bits. Pretraining exposure
is unknown. We kept one copy frozen and continued two independent copies
on 32 fresh prompts each at 10, 11 and 13 bits in the same shuffled order.
Each continuation took 48 updates. SFT received one verified solution per
prompt. GRPO received eight on-policy samples per prompt with a binary
reward for unbounded proof only. It saw no solutions during continuation.
The methods matched prompts and updates, with different training compute
and supervision.

| GRPO seed | 10-bit proofs / 256 | 11-bit proofs / 256 | 13-bit proofs / 256 | Mixed groups / 96 |
|---|---:|---:|---:|---:|
| 2 | 176 | 124 | 68 | 49 |
| 3 | 156 | 147 | 42 | 62 |
| 4 | 138 | 188 | 98 | 67 |

Evaluation used 96 fresh patterns, balanced at each length by leading bit
and self-overlap. Training and evaluation excluded earlier patterns, their
reversals and complements. All arms used the same sampling seeds and limits.
We retained all 13 cutoffs. Evaluation consumed 1,438,848 prompt tokens and
1,049,160 completion tokens.

All 2,304 GRPO training rewards and 6,912 evaluation draws replayed on CPU
with matching verdicts, rewards and extracted hashes. Evaluation produced
2,391 proofs, 3,309 counterexamples, 1,196 rejections and 16 responses
without extracted code. One 10-bit GRPO draw required the predeclared
witness recovery after ABC found a failure but lost the output trace.
The second engine confirmed failure with a false hit after reset. The draw
received zero credit. No unresolved errors, timeouts or unknowns remained.

Icarus independently checked all 316 distinct successful specification and
source pairs on every binary stream of length n+1 following reset. All
3,721,216 streams and 56,164,352 clock edges agreed with the oracle.
These finite checks supplemented the unbounded formal proofs.

## Reproduction

Follow the [protocol](../docs/EXP7H.md) through CPU replay and simulation.
Generate the two aggregate files from the completed run with the following
commands.

```bash
python -m experiments.exp7h_diagnostics "$D"
python -m experiments.exp7h_prefix "$D/verified"
```

The second command is exploratory and independent of the decision procedure.
