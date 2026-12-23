# Exp 7n — a change in the sampling rule erased most detector successes

**The nine adapters proved 2,942 of 3,456 every-edge answers (85.1%)
and 22 of 3,456 valid-gated answers (0.64%).** The proof-reward GRPO
adapters fell from 1,089/1,152 (94.5%) to 12/1,152 (1.04%). Neither GRPO
nor continued supervised fine-tuning (SFT) established an improvement over
the frozen supervised starts on the gated tasks.

[Protocol](../docs/EXP7N.md) · [Aggregate](exp7n.json) ·
[Exploratory failure counts](exp7n_diagnostics.json) · [Study overview](exp7_overview.md)

## What changed

An every-edge detector samples one bit on every non-reset rising edge.
For the paired task we added a `valid` input. When it is low, the detector
must ignore the current bit, preserve history and clear the output. A
synchronous reset still takes priority. For example, if a detector looking
for `101` accepts `10`, stalls on a zero, then accepts a one, that one
must complete the match. A stall on the following edge must clear the hit.

We reused the [Exp 7m](exp7m.md) Qwen3-1.7B adapters and explicit English
length wording. The supervised starts saw every-edge solutions at 7, 10,
11 and 13 bits. Both continuations trained on every-edge tasks at 10, 11
and 13 bits. No new training or answer scaffolding was used. We paired
the same 24 fresh patterns per length, three fitted starts and eight
sampling seeds per pattern. Each row contains 576 pairs.

| Bits | Model | Every-edge proofs | Gated proofs | Both | Every-edge only | Gated only | Neither |
|---|---|---:|---:|---:|---:|---:|---:|
| 12 | Frozen SFT | 416 (72.22%) | 5 (0.87%) | 5 | 411 | 0 | 160 |
| 12 | Continued SFT | 547 (94.97%) | 1 (0.17%) | 1 | 546 | 0 | 29 |
| 12 | GRPO | 549 (95.31%) | 4 (0.69%) | 4 | 545 | 0 | 27 |
| 14 | Frozen SFT | 326 (56.60%) | 3 (0.52%) | 3 | 323 | 0 | 250 |
| 14 | Continued SFT | 564 (97.92%) | 1 (0.17%) | 1 | 563 | 0 | 12 |
| 14 | GRPO | 540 (93.75%) | 8 (1.39%) | 8 | 532 | 0 | 36 |

## Preregistered decisions

No method reached 50% gated proof rate at both lengths with at least
half the patterns solved in each seed. The 22 gated proofs covered
13 distinct patterns and 20 of 432 pattern-by-seed groups. Eighteen
groups contained one proof and two contained two. The other 412 had
constant zero reward.

For each continuation we compared gated performance with frozen SFT.
Each claim required a gain of five percentage points or more, no seed
declining and one-sided p below .025 at **each** length. We computed
exact sign-flip tails under exchangeability of paired pattern totals,
keeping the 24 observations per pattern together. These comparisons
are conditional on the fitted adapters.

| Bits | Continuation | Gain in percentage points | Patterns better / tied / worse | One-sided p |
|---|---|---:|---:|---:|
| 12 | Continued SFT | -0.69 | 1 / 19 / 4 | 0.96875 |
| 12 | GRPO | -0.17 | 2 / 19 / 3 | 0.8125 |
| 14 | Continued SFT | -0.35 | 1 / 21 / 2 | 0.875 |
| 14 | GRPO | +0.87 | 4 / 19 / 1 | 0.125 |

The every-edge comparison is descriptive. Changing the rule also added
a port and 25 prompt tokens. The comparison alone cannot isolate the
effects of interface handling and longer instructions.

## Where did the failures occur?

Of 3,456 gated answers, 3,140 reached a formal verdict. We simulated
these synthesized designs against an independent string oracle. The
continuous column counts designs that recognized the target with valid
high throughout. Each subsequent column counts how many of **those**
also passed the named probe. Counts overlap. Across all 3,140 decisive
responses, 534 passed the internal-gap test, 1,566 cleared the hit in
the post-match test, 2,580 passed the reset test and 23 passed the
repeated-stall test.

| Bits | Model | Decided | Continuous | Internal gap | Clear after hit | Reset on stall | Repeated stalls | All |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 12 | Frozen SFT | 498 | 244 | 62 | 174 | 242 | 6 | 6 |
| 12 | Continued SFT | 528 | 424 | 63 | 311 | 423 | 1 | 1 |
| 12 | GRPO | 535 | 441 | 92 | 284 | 435 | 4 | 4 |
| 14 | Frozen SFT | 490 | 276 | 69 | 182 | 263 | 3 | 3 |
| 14 | Continued SFT | 547 | 475 | 101 | 321 | 468 | 1 | 1 |
| 14 | GRPO | 542 | 483 | 122 | 293 | 472 | 8 | 8 |

Of 2,343 designs that passed the uninterrupted target, only 509 also
passed the internal-gap test and 23 passed all five probes. One of
those 23 produced a false hit after just 11 accepted bits of a 12-bit
target beginning with zero. Its fill counter was too narrow and its
guard was always true, so the zero left by reset acted like the missing
first bit. The formal counterexample and a separate shortened-word test
both revealed this fault.

A gap before each possible target bit tests whether history survives
when either data value arrives during a stall. The post-hit probe
inserts two invalid edges after a match. The reset probe interrupts
a partial match during a stall. The repeated-stall probe separates
every sample of two consecutive targets with two invalid edges.

### Exploratory formal diagnosis

After seeing preliminary 12-bit failures, we checked two alternative
specifications. Both require correct reset and overlapping detection.
**Every edge** ignores valid entirely. **Retain hit** preserves history
correctly but also holds the last output through a stall. Only unbounded
proof against the corresponding alternative earns either label. We kept
every original failure at zero reward.

| Bits | Model | Counterexamples | Every edge | Retain hit | Failed continuous | Other |
|---|---|---:|---:|---:|---:|---:|
| 12 | Frozen SFT | 493 | 166 | 52 | 254 | 21 |
| 12 | Continued SFT | 527 | 297 | 61 | 104 | 65 |
| 12 | GRPO | 531 | 231 | 81 | 94 | 125 |
| 14 | Frozen SFT | 487 | 165 | 60 | 214 | 48 |
| 14 | Continued SFT | 546 | 299 | 97 | 72 | 78 |
| 14 | GRPO | 534 | 241 | 106 | 59 | 128 |

Together the two alternative rules explain **1,856 of 3,118 gated
counterexamples (59.5%)**. We checked 1,219 distinct failures, with
190 behaving exactly like an every-edge detector and 133 retaining
the previous hit. These categories describe observable behavior and
cannot identify the model's internal reasoning.

We deduplicated by specification and extracted source for verification
and counted repeated draws in the table. Both alternatives must pass
the continuous test. Retaining the hit must also pass the internal-gap
test, while sampling every edge must fail it for at least one inserted
bit. These necessary conditions select which alternative to check.
A design that clears the output on a stall after a hit cannot implement
the retain-hit rule.

One diagnostic proof timed out on a design with a wrapping counter.
We added a simulation check before attempting every-edge equivalence.
With valid held low, an every-edge detector must still match when the
target ends just after a power-of-two sample count. Testing counts from
2⁴+1 to 2¹⁶+1 exposed the miss. We restarted the exploratory analysis
and kept the proof requirement for either label. Other failures can
include several mistakes in the same design.

## Replication and verification

The next table gives proof counts out of 192 for seeds 2, 3 and 4, then
mixed / solved groups out of 72. A group has eight draws on one pattern
and seed. A mixed group contains both rewards, and a solved group has
at least one proof. The final columns count responses with the familiar
header and requested history width out of 576. That source check has no
effect on correctness credit.

| Bits | Model | Every edge | Gated | Width every edge | Width gated |
|---|---|---|---|---:|---:|
| 12 | Frozen SFT | 130, 144, 142 · 68/72 | 1, 2, 2 · 5/5 | 510 | 520 |
| 12 | Continued SFT | 180, 180, 187 · 24/72 | 1, 0, 0 · 1/1 | 561 | 519 |
| 12 | GRPO | 183, 181, 185 · 23/72 | 0, 4, 0 · 4/4 | 567 | 542 |
| 14 | Frozen SFT | 104, 119, 103 · 70/72 | 0, 1, 2 · 3/3 | 519 | 547 |
| 14 | Continued SFT | 189, 186, 189 · 12/72 | 1, 0, 0 · 1/1 | 571 | 566 |
| 14 | GRPO | 180, 183, 177 · 30/72 | 0, 5, 3 · 6/6 | 567 | 569 |

| Rule | Proven | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Every edge | 2,942 | 406 | 104 | 4 | 4 | 743,040 | 525,670 |
| Valid | 22 | 3,118 | 312 | 4 | 4 | 829,440 | 574,200 |

All responses counted, including duplicates and cutoffs at the 768-token
limit. Only unbounded sequential equivalence earned credit.
All 6,912 responses replayed on CPU with matching extracted hashes,
verdicts and rewards. The primary checks had no timeouts, unknowns,
tool recoveries or unresolved errors. Icarus checked all 255 distinct
successful source and specification pairs, including 15 gated pairs.
All 5,652,480 streams and 89,227,264 edges agreed with the oracle.
We enumerated every n+1-bit data stream after reset. Gated simulation
also inserted one internal stall and a final stall per stream. The
formal gate covered arbitrary stall schedules.

Use the [protocol](../docs/EXP7N.md#reproduction) to reproduce the
primary results. Run `python -m experiments.exp7n_diagnostics "$D/verified" --jobs 3`
for the exploratory breakdown.

## Next question

The continuations learned to resize the demonstrated detector. They
rarely adapted it to the added sampling rule. With only 20 mixed groups
out of 432 in this evaluation, proof-only GRPO would have little
within-group reward variation on similar prompts. A useful next test
would introduce paired, verified examples of the two behaviors during
supervised training and measure both gated transfer and retention of
every-edge performance on fresh patterns.
