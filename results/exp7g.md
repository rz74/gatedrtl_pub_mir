# Exp 7g — proof reward improved 13-bit detectors, with a loss at other lengths

**On new 13-bit sequences, GRPO raised the proof rate from 21.2% to 93.6%.
Continued supervised training reached 96.9%.** Both treatments solved all
48 fresh patterns at least once in each of three seeds. On the neighboring
12- and 14-bit lengths, GRPO fell from 16.8% to 2.2% and continued SFT to 2.0%.

The model learned to apply a detector construction to new bit strings of the
trained length. It often kept the same 13-bit logic when the required length
changed. The study supports learning from a correctness reward after supervised
initialization. It leaves open whether proof reward alone can teach a base model
this skill or improve general FSM design.

[Protocol and infrastructure amendment](../docs/EXP7G.md) · [Aggregates](exp7g.json) · [Starting adapters](exp7f.md)

## Comparison

We started each seed from its own diverse Qwen3-1.7B adapter from Exp 7f.
One copy stayed frozen. The two continuations received the same 96 fresh
13-bit prompts in the same order, two per update for 48 optimizer updates.
Continued SFT received one verified answer per prompt. GRPO sampled eight
answers per prompt and received one point only for unbounded formal proof.
It saw no solution, diagnostic or repair hint during continuation.

All three methods received the same eight sampling seeds per evaluation pattern
and the same completion limit. The 96 fresh evaluation patterns exclude earlier
assignments, reversals and complements. Training compute differs because GRPO
used 2,304 sampled responses while SFT used 288 labeled examples across seeds.
The experiment compares the two procedures at equal numbers of prompts and
updates. It provides no comparison at equal training compute.

## Primary outcome

| Starting seed | Frozen SFT | Continued SFT | Proof-reward GRPO |
|---|---:|---:|---:|
| 2 | 101/384 | 371/384 | 368/384 |
| 3 | 74/384 | 368/384 | 355/384 |
| 4 | 69/384 | 377/384 | 355/384 |
| **Total** | **244/1,152** | **1,116/1,152** | **1,078/1,152** |
| **Proof rate** | **21.2%** | **96.9%** | **93.6%** |

**First test supported.** GRPO gained 72.40 percentage points over frozen
SFT. Each seed improved, and summing over seeds and draws gave a positive
difference on every one of the 48 patterns. The exact one-sided sign-flip
probability under the preregistered exchangeability assumption is 2⁻⁴⁸
(about 3.55 × 10⁻¹⁵). Each pattern contributes one sign. The three fitted
seeds and eight attempts per pattern are kept together.

**Second test did not establish GRPO superiority.** GRPO scored 3.30 points
below continued SFT (one-sided p = 0.999999). It did worse on 24 patterns,
tied on 21 and did better on three. Continued SFT scored higher in all three seeds. The one-sided test
was specified for GRPO superiority. These results do not establish equivalence
or constitute a prespecified test of the reverse direction.

| 13-bit evaluation | Frozen SFT | Continued SFT | GRPO |
|---|---:|---:|---:|
| Pattern and seed groups with any proof, out of 144 | 117 | 144 | 144 |
| Groups with both rewards, out of 144 | 117 | 33 | 60 |
| Distinct proven source hashes | 54 | 56 | 202 |
| Counterexamples | 594 | 17 | 46 |
| Rejected by policy or tools | 304 | 15 | 25 |
| No extracted code | 10 | 4 | 3 |

## Transfer and retention

The rates below are descriptive. The same prompts were paired across all arms.
Each familiar length had eight fresh patterns. Each neighboring length had 16.

| Length | Frozen SFT | Continued SFT | GRPO |
|---|---:|---:|---:|
| 10 | 123/192 (64.1%) | 50/192 (26.0%) | 93/192 (48.4%) |
| 11 | 105/192 (54.7%) | 10/192 (5.2%) | 39/192 (20.3%) |
| 12 | 37/384 (9.6%) | 13/384 (3.4%) | 16/384 (4.2%) |
| 14 | 92/384 (24.0%) | 2/384 (0.5%) | 1/384 (0.3%) |

At 10–11 bits GRPO retained 132/384 proofs (34.4%), compared with 60/384
(15.6%) for continued SFT and 228/384 (59.4%) for frozen SFT. Retention
varied substantially by seed. GRPO earned 58, 14 and 60 proofs out of 128,
respectively. The small number of distinct patterns limits extrapolation.

## What changed in the RTL?

The preregistered whitespace-insensitive comparison found exact template
matches in 221/244 frozen, 1,109/1,116 continued SFT and 554/1,078 GRPO primary
proofs. Source diversity alone can be misleading. In a follow-up check we
allowed just the fill-counter declaration width to vary and required the
remaining source to match the demonstrated 13-bit construction, including the
requested digits. This accounted for 1,058/1,078 GRPO proofs. Among those
matches, 504 used a wider counter than the demonstrated four bits. A wider
declaration can still implement the correct behavior. The reward measures
correctness and gives no incentive to minimize area.

The same exploratory check on the 12- and 14-bit prompts counted how often
the model copied the requested digits into that fixed 13-bit construction.

| Responses matching the 13-bit construction | Frozen SFT | Continued SFT | GRPO |
|---|---:|---:|---:|
| 12-bit prompt | 43/384 | 354/384 | 322/384 |
| 14-bit prompt | 62/384 | 367/384 | 352/384 |
| **Combined** | **105/768** | **721/768** | **674/768** |

None of these fixed-width matches proved correct on the neighboring lengths.
This is consistent with specialization to one width. The source check is a
descriptive diagnostic added after seeing responses and has no role in scoring.

## Training and verification

| GRPO seed | Proofs in successive quarters, each out of 192 | Mixed groups out of 96 |
|---|---|---:|
| 2 | 124, 173, 177, 185 | 54 |
| 3 | 66, 164, 164, 180 | 61 |
| 4 | 89, 152, 174, 181 | 64 |

Quarter counts cover different shuffled prompts as training proceeds. The
fresh-pattern evaluation is the basis for the learning claim.

An initial attempt stopped before the nineteenth GRPO update because a witness
converter lost the output signal after ABC found a failure. No evaluation ran
on that attempt. We documented a narrow repair requiring two independent failure
checks and a concrete mismatch after initialization. We restarted all six fits
from the original adapters. The restart used the same seeds and protocol.
The first supervised fit's mean loss differed slightly on restart, 0.00188
versus 0.00194, so the runs were not bitwise identical. No interrupted outputs
were pooled with the completed study.

All 2,304 training rewards and 6,912 evaluation verdicts replayed on CPU with
identical statuses, rewards and extracted hashes. The completed run required no
witness recovery. Across all evaluation arms there were 3,019 proofs, 2,900
counterexamples, 968 rejections and 25 responses without code. There were no
timeouts, unknowns or tool errors. All 16 token-limit cutoffs were retained.
The evaluation used 1,441,728 prompt and 1,058,570 completion tokens.

Icarus independently simulated the 288 distinct successful specification and
source pairs on every binary stream of length n+1 after reset. All 4,308,992
streams and 64,827,392 clock edges agreed with the oracle. The formal checker
alone determined correctness credit.

## Next question

Can proof reward teach the model to choose a width from the specification?
Use the same model with multiple lengths interleaved in each continuation,
hold out at least one interior and one longer length, and retain a frozen
comparison. Score each length separately. An explicit length hint in a
separate diagnostic could distinguish counting difficulty from difficulty
translating a known length into consistent RTL dimensions.

## Reproduction

Follow the [protocol](../docs/EXP7G.md) and run
`python -m experiments.exp7g_diagnostics "$D"` after replay. The aggregate
contains the frozen results, training statistics and descriptive diagnostics.
The primary tests and prompt sets were fixed before training. The fill-width
and source checks beyond the exact template comparison are exploratory.
