# Exp 7p — changing the output worked, discarding history failed

**With the same ports in every request, the paired models followed a new
instruction to retain the output on 1,050/1,152 attempts (91.1%). They
discarded history correctly on 0/2,304 attempts.** In 2,076 of those
2,304 misses (90.1%), a separate proof showed exactly what went wrong.
The detector obeyed the requested output rule while preserving history.

[Preregistered design](../docs/EXP7P.md) · [Aggregate](exp7p.json) ·
[Exploratory source counts](exp7p_diagnostics.json) · [Previous study](exp7o.md)

## What changed

The paired Qwen3-1.7B adapters from Exp 7o learned two detector tasks
whose interfaces differed. Here every detector has the same clock,
synchronous reset, input bit, valid flag and registered hit. We changed
only the sentence describing a non-reset edge with valid low. The
detector always ignores the data bit on that edge.

For example, consider target `101`. If a stall separates `10` from
the final `1`, preserving history produces a match and discarding it
prevents one. A stall immediately after a match distinguishes clearing
the hit from keeping it high. Reset always clears both.

We evaluated three paired adapters and their three frozen supervised
starts, without further training. Each length used 24 fresh targets
balanced by leading bit and self-overlap. Each target had eight matched
draws per adapter and instruction. Neither length was used in fine-tuning.
Both lengths were tested previously. Pretraining exposure is unknown.

## Which instruction transferred?

All counts below are unbounded proofs of the requested rule, out of
576 attempts per cell. Frozen results are descriptive.

| History on stall | Hit on stall | Paired 12 | Paired 14 | Frozen 12 | Frozen 14 |
|---|---|---:|---:|---:|---:|
| Hold | Clear | 470 | 530 | 25 | 32 |
| Hold | Keep | 525 | 525 | 37 | 32 |
| Discard | Clear | 0 | 0 | 75 | 63 |
| Discard | Keep | 0 | 0 | 49 | 37 |

The familiar hold/clear rule reached 86.8% overall under the new
common wording. Exp 7o used different words and prompts. The difference
from its 93.4% accuracy cannot be attributed to wording alone.

For each new behavior we compared its frequency under its own instruction
with its frequency under the familiar hold/clear instruction. This
controls for a model implementing a new behavior by default. On the
paired adapters, the familiar prompt elicited **zero** proofs of any
of the three alternatives at either length.

| Requested change | Bits | Gain in points | Better / tied / worse targets | Exact one-sided p |
|---|---:|---:|---:|---:|
| Keep hit | 12 | +91.15 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Keep hit | 14 | +91.15 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Discard history | 12 | 0 | 0 / 24 / 0 | 1 |
| Discard history | 14 | 0 | 0 / 24 / 0 | 1 |
| Both | 12 | 0 | 0 / 24 / 0 | 1 |
| Both | 14 | 0 | 0 / 24 / 0 | 1 |

Only keeping the hit with history held met the preregistered criteria
at both lengths. We required a five-point gain, no declining seed and
p below .05/3 at each length. Exact sign flips keep all 24 draws for
a target together, conditional on exchangeability and these fitted models.
The two hold-history prompts both elicited correct answers in 431/576
matched sets at 12 bits and 482/576 at 14 bits.

## What did the incorrect circuits implement?

Every entry in the four behavior columns has a proof. A directed trace
identified candidates for a second proof against a different rule.
Only the requested behavior earned reward. The table pools both lengths
and includes all attempts. Unclassified includes invalid answers and
circuits without a proven match.

| Models | Requested | Hold/clear | Hold/keep | Discard/clear | Discard/keep | Unclassified |
|---|---|---:|---:|---:|---:|---:|
| Paired | Hold/clear | 1,000 | 0 | 0 | 0 | 152 |
| Paired | Hold/keep | 0 | 1,050 | 0 | 0 | 102 |
| Paired | Discard/clear | 1,041 | 0 | 0 | 0 | 111 |
| Paired | Discard/keep | 13 | 1,035 | 0 | 0 | 104 |
| Frozen | Hold/clear | 57 | 92 | 7 | 5 | 991 |
| Frozen | Hold/keep | 0 | 69 | 0 | 1 | 1,082 |
| Frozen | Discard/clear | 80 | 122 | 138 | 0 | 812 |
| Frozen | Discard/keep | 0 | 166 | 41 | 86 | 859 |

No matched set had four correct responses. None had the same proven
behavior for all four requests, either. The frozen starts occasionally
discarded history correctly (224/2,304, 9.7%). The paired fits lost
that observed capability while becoming much more accurate on the
two hold-history rules. This comparison does not isolate a cause.

### How much source changed?

In a [post hoc comparison](../experiments/exp7p_diagnostics.py), we
instantiated the supervised template with the requested pattern and
width, ignoring whitespace. For the keep instruction we changed just
the invalid-edge assignment from `hit <= 0` to `hit <= hit`. This
single edit matched **1,005/1,050** paired hold/keep proofs exactly.

In 323/576 matched sets at 12 bits and 391/576 at 14 bits, all four
sources matched those two templates according to the output instruction
alone. In these 714 sets (62.0%), changing the history instruction
left the source unchanged. No frozen set matched. This supports a
narrow interpretation of the successful transfer. It does not establish
how the model chose the edit.

## Reward coverage

Each row has 192 attempts per fit seed and 72 groups of eight draws
across seeds. A solved group has at least one proof. A mixed group
contains both reward values and can supply a within-group advantage.

| Models | Bits | Requested | Proofs by seed 2 / 3 / 4 | Mixed | Solved |
|---|---:|---|---:|---:|---:|
| Paired | 12 | Hold/clear | 154 / 159 / 157 | 63 | 72 |
| Paired | 12 | Hold/keep | 177 / 174 / 174 | 37 | 72 |
| Paired | 12 | Discard/clear | 0 / 0 / 0 | 0 | 0 |
| Paired | 12 | Discard/keep | 0 / 0 / 0 | 0 | 0 |
| Paired | 14 | Hold/clear | 173 / 180 / 177 | 34 | 72 |
| Paired | 14 | Hold/keep | 178 / 176 / 171 | 40 | 72 |
| Paired | 14 | Discard/clear | 0 / 0 / 0 | 0 | 0 |
| Paired | 14 | Discard/keep | 0 / 0 / 0 | 0 | 0 |
| Frozen | 12 | Hold/clear | 9 / 6 / 10 | 19 | 19 |
| Frozen | 12 | Hold/keep | 10 / 13 / 14 | 29 | 29 |
| Frozen | 12 | Discard/clear | 20 / 30 / 25 | 48 | 48 |
| Frozen | 12 | Discard/keep | 12 / 23 / 14 | 34 | 34 |
| Frozen | 14 | Hold/clear | 9 / 11 / 12 | 25 | 25 |
| Frozen | 14 | Hold/keep | 12 / 9 / 11 | 29 | 29 |
| Frozen | 14 | Discard/clear | 16 / 27 / 20 | 47 | 47 |
| Frozen | 14 | Discard/keep | 9 / 23 / 5 | 25 | 25 |

The paired models had **zero mixed groups out of 288** for discarding
history. This evaluation provides no evidence of a useful proof-only
GRPO signal for that skill on these adapters. Training prompts may differ.
Next, teach discard/clear alongside hold/clear and hold/keep on the same
interface. Withhold discard/keep to test composition on fresh targets.
Compare against matched repetition and check retention. Measure reward
coverage separately on development prompts before considering GRPO.

## Verification and exceptions

Across 9,216 responses there were 2,400 proofs, 6,328 counterexamples,
461 rejections, 25 missing submissions, one timeout and one tool error.
All 13 length cutoffs remained in the analysis. Input and generated
tokens totaled 2,267,136 and 1,539,879 respectively. The first history
declaration matched the expected width on 4,589 paired and 4,451 frozen
attempts, including 2,050/2,050 paired and 349/350 frozen successes.

CPU replay reproduced every original status and reward. Synthesized
simulation checked all decisive outcomes. Of 3,361 further proof attempts
against alternative rules, 2,603 proved equivalent and 758 failed.

The original analysis stopped on the tool error. Both exceptional draws
were under hold/clear and had nonterminating loops. The 12-bit draw
timed out during elaboration. Its unsigned index cannot fall below zero.
The 14-bit draw crashed Yosys on replay. Its one-bit index cannot reach
14. Independent Verilator lint identified both conditions as always true.
The post hoc analysis change requires the exact affected draw, source
hash and independent lint diagnosis for the error. Both draws retain
their original status, zero reward and unclassified behavior. Even
counting both as unresolved gives at most 1/192 (0.52%) in any compared
seed, below the 2% limit.

As a sensitivity check, removing both affected targets entirely leaves
507/552 and 504/552 hold/keep proofs at 12 and 14 bits respectively,
with zero such proofs under the familiar prompt. All 23 remaining
targets at each length still improved. Neither discard rule gained.

Icarus independently agreed on all 436 distinct successful task and
source pairs across 8,732,672 streams and 153,485,312 clock edges.
The simulation enumerated all sample streams of length n+1 with the
specified stalls. The equivalence proofs cover arbitrary stall schedules.

The [runner](../experiments/exp7p.py) and [reproduction commands](../docs/EXP7P.md#reproduction)
use the pinned tools. For the exploratory counts, run
`python -m experiments.exp7p_diagnostics "$D/verified"` in the same environment.
