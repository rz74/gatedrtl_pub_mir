# Exp 7o — paired examples taught valid-gated sampling and preserved every-edge detection

**Replacing 48 repeated examples with 48 verified gated solutions raised
gated correctness from 1/1,152 to 1,076/1,152 (93.4%).** The same paired
models proved 1,116/1,152 every-edge responses (96.9%). The frozen starts
proved 11 gated and 1,117 every-edge responses on those same requests.

Both adaptation comparisons, the gated reliability criterion and the
every-edge retention checks passed at both lengths. The retention result
depends on the specified baseline. Repeating only every-edge examples
produced a perfect every-edge score in this evaluation.

[Preregistered design](../docs/EXP7O.md) · [Aggregate](exp7o.json) ·
[Exploratory template counts](exp7o_diagnostics.json) · [Previous rule test](exp7n.md)

## What the comparison tested

When valid is low, a detector must preserve history, ignore the input
bit and clear its output. Reset always takes priority. The every-edge
detector samples on every non-reset rising edge. [Exp 7n](exp7n.md)
found almost no spontaneous transfer between these rules.

We started from the three Qwen3-1.7B literal-trained supervised adapters
from [Exp 7l](exp7l.md). For each seed we kept a frozen control and
trained two continuations on the same 48 previously seen words, 16 each
at 10, 11 and 13 bits. Both continuations used English length wording,
96 demonstrations and 48 optimizer updates.

* **Repeat** saw each every-edge solution twice.
* **Paired** saw one every-edge solution and one gated solution for each
  word. The gated answer adds a valid input and a branch that clears the
  hit while retaining history and fill count.

The same shuffle of example slots was used within each seed. The gated
examples contained more tokens. We tested the effect of substituting
gated examples in this curriculum. We did not compare pairing with an
unpaired mix of both rules. There was no reinforcement learning.

## Adaptation and retention

We held out 12 and 14 bits from all fine-tuning stages. Earlier evaluations
used these lengths. We used 24 fresh patterns per length, balanced by
leading bit and self-overlap, excluding earlier assignments up to reversal
and complement. Pretraining exposure is unknown. Each row contains 576
paired draws over three fitted starts and eight sampling seeds per target.
Every response had to generate the whole module.

| Bits | Model | Gated proofs | Every-edge proofs | Both | Gated only | Every-edge only | Neither |
|---|---|---:|---:|---:|---:|---:|---:|
| 12 | Frozen | 8 (1.39%) | 551 (95.66%) | 7 | 1 | 544 | 24 |
| 12 | Repeat | 1 (0.17%) | 576 (100.00%) | 1 | 0 | 575 | 0 |
| 12 | Paired | 549 (95.31%) | 564 (97.92%) | 537 | 12 | 27 | 0 |
| 14 | Frozen | 3 (0.52%) | 566 (98.26%) | 3 | 0 | 563 | 10 |
| 14 | Repeat | 0 (0.00%) | 576 (100.00%) | 0 | 0 | 576 | 0 |
| 14 | Paired | 527 (91.49%) | 552 (95.83%) | 504 | 23 | 48 | 1 |

### Gated improvement

Paired SFT improved the number of proofs on **every pattern** against
both controls at both lengths. All three seeds gained at each length.

| Bits | Paired minus | Gain in percentage points | Better / tied / worse | Exact one-sided p |
|---|---|---:|---:|---:|
| 12 | Frozen | +93.92 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| 12 | Repeat | +95.14 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| 14 | Frozen | +90.97 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| 14 | Repeat | +91.49 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |

Each comparison required a gain of at least five percentage points,
no declining seed and p below .025 at both lengths. We used exact
sign flips of pattern totals under exchangeability, keeping all 24
paired observations per pattern together. Each tail is 1 in 2²⁴ because
every difference was positive. The two claims are conditional on these
starts and fitted adapters.

The paired models also passed the absolute reliability criterion of
50% proven draws and at least half of patterns solved by each seed at
each length. Each seed solved all 48 gated patterns at least once.

### Every-edge retention

| Bits | Paired proof rate | Change from frozen | Worst seed change from frozen | Change from repeat |
|---|---:|---:|---:|---:|
| 12 | 97.92% | +2.26 | −0.52 | −2.08 |
| 14 | 95.83% | −2.43 | −3.65 | −4.17 |

Changes are in percentage points. We required a proof rate of at least
90%, with at most a five-point loss overall and ten points per seed
relative to frozen at each length. These are operational thresholds.
They do not establish equivalence. The loss at 14 bits is visible even
though the pooled difference from frozen is only one response.

## Scope of transfer

A post hoc comparison removed whitespace and checked for the exact
demonstrated solution instantiated with the evaluation word and width.
Of the paired models' gated proofs, 531/549 at 12 bits and 504/527 at
14 bits matched exactly. Together that is **1,035/1,076 (96.2%)**.
On every-edge inputs the corresponding counts were 553/564 and 524/552.

The models learned to select and resize familiar implementations. The
presence of a valid port alone identifies which template to use here.
A stronger test would keep the port list fixed and vary only the required
behavior on an invalid edge. This would help distinguish use of the
behavioral specification from selection by interface.

## Replication and checks

Cells report proofs for seeds 2, 3 and 4 out of 192 each, followed by
mixed / solved groups out of 72. Each group has eight draws for a single
pattern and seed. Mixed groups contain both rewards. Solved groups
contain at least one proof.

| Bits | Model | Gated | Every edge |
|---|---|---|---|
| 12 | Frozen | 2, 2, 4 · 8/8 | 180, 182, 189 · 17/72 |
| 12 | Repeat | 0, 0, 1 · 1/1 | 192, 192, 192 · 0/72 |
| 12 | Paired | 183, 181, 185 · 24/72 | 188, 188, 188 · 12/72 |
| 14 | Frozen | 1, 0, 2 · 3/3 | 189, 188, 189 · 9/72 |
| 14 | Repeat | 0, 0, 0 · 0/0 | 192, 192, 192 · 0/72 |
| 14 | Paired | 175, 176, 176 · 36/72 | 186, 184, 182 · 22/72 |

All 144 gated groups for the paired models had at least one proof.
Sixty were mixed, and the other 84 were perfect. Training and evaluation
used distinct word sets. The [aggregate](exp7o.json) includes the full
per-seed statuses, declaration counts, directed stall probes, training
losses and adapter update checks.

| Rule | Proofs | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Every edge | 3,385 | 44 | 27 | 0 | 0 | 743,040 | 521,641 |
| Valid | 1,088 | 2,286 | 82 | 0 | 0 | 829,440 | 554,733 |

Only unbounded sequential equivalence earned credit. All 192 supervised
and evaluation controls proved correct, with an independent reference
check covering 40,070 clock edges. Each fit used all 96 demonstrations,
completed 48 updates and changed 392 adapter tensors.

All 6,912 draws replayed on CPU with identical extracted hashes,
verdicts and rewards. No unknowns, timeouts, formal tool recoveries
or unresolved errors occurred. Icarus independently checked the 277
distinct successful design and specification pairs. Every one of
5,906,432 streams and 97,943,552 clock edges agreed with the oracle.
The simulation enumerated all n+1-bit sample streams after reset and
used the [Exp 7n stall schedule](../docs/EXP7N.md#diagnostic-checks)
for gated designs. The unbounded proofs cover arbitrary stalls.

Follow the [protocol](../docs/EXP7O.md#reproduction) to regenerate the
primary aggregate. Run `python -m experiments.exp7o_diagnostics "$D/verified"`
to regenerate the separate template counts.
