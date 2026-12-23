# Exp 7p — does the invalid-cycle instruction change the implemented behavior?

[Exp 7o](../results/exp7o.md) reached 93.4% on valid-gated detectors after
paired supervision. The port list alone identified the correct construction.
This study holds the entire interface fixed. We ask whether changing just
the invalid-cycle instruction induces a corresponding behavior change.
No training, answer prefix, feedback or repair.

## Four specifications per target

Every detector has the same clock, synchronous active-high reset, data
input, valid input and registered hit output. Reset discards history and
clears hit even if valid is low. Valid edges sample the current bit and
update hit immediately, recognizing the full pattern with overlap.
Invalid edges always ignore the data input. Two independent instructions
specify what else to do on a non-reset invalid edge.

| Identifier | Sample history | Registered hit |
|---|---|---|
| `hold_clear` | Preserve | Set to zero |
| `hold_keep` | Preserve | Keep the last value |
| `flush_clear` | Discard | Set to zero |
| `flush_keep` | Discard | Keep the last value |

The first rule is the Exp 7o supervised behavior. Only the invalid-edge
sentence changes within a target. The common text explicitly scopes
the other output decisions to sampling edges and counts samples since
history was last discarded. This avoids contradictory instructions for
the new rules. The familiar rule is a control with the new common
wording. We retain the English target format. Input sizes are 245, 244,
246 and 245 tokens respectively at 12 bits, and two more tokens each
at 14 bits.

## Frozen inputs and matching

Use the three paired Exp 7o Qwen3-1.7B adapters and their three
pre-continuation Exp 7l SFT starts for seeds 2, 3 and 4. Freeze each
weight and configuration pair by SHA-256 in the [runner](../experiments/exp7p.py).
The earlier every-edge repetition control is omitted. The pre-continuation
adapters provide a descriptive check on behavior before gated supervision.

Take 24 fresh patterns each at 12 and 14 bits, six per combination of
leading bit and proper self-overlap. Exclude prior assignments through
Exp 7o up to reversal and complement. Preserve the original sealed splits.
Neither length appeared in fine-tuning. Both were evaluated previously.
Pretraining exposure is unknown.

Manifest `bd08da14b0171d9cd9040e56b6f7a8d00a2e10ba8ee5b43c725604c9e937da77`.

Use the [Exp 7i inference settings](EXP7I.md). Match the same eight
sampling seeds per pattern across all four rules and six adapters.
Rotate starting adapters and the order of rules over blocks of 16
requests for two patterns. Each rule occupies each position three
times per adapter and length. Batch 32 at a time within an adapter.
Each rule by method and length has 576 draws for 9,216 responses total.
Keep all draws, including duplicates, rejected outputs, missing code and
cutoffs at the 768-token limit.

## Scoring and behavior identification

Only unbounded sequential equivalence to the requested rule earns credit.
Use the existing reset-aware proof gate and narrow witness recovery.
Replay every response on CPU. For each decisive verdict, simulate the
synthesized design on a trace that distinguishes all four rules. It
contains a stall after a hit, a stall just before the final bit, reset
while invalid, overlap checks and seeded inputs. Compare every output
with a separate Python history and output oracle.

For a failed answer that passes the directed trace for another rule,
require a new unbounded proof against that rule before labeling its
behavior. A requested-rule proof already identifies its behavior. An
answer with no established match is unclassified. The four rules are
mutually exclusive for these patterns. No correct implementation of
one can pass another's distinguishing trace. An alternative match
never changes the original verdict or reward.

Independently compile each distinct requested-rule success by task and
source with Icarus. Enumerate every n+1-bit sample stream after reset,
vary valid during reset, insert a stall with opposite data before one
sample at a position determined by the stream index and stall after
the final bit. Use the corresponding history and output oracle. Formal
proof covers arbitrary stall schedules. Stop for disagreement, unresolved
tool errors, incomplete data or inconclusive alternative proof attempts.

## Decisions fixed before inference

For each of the three changed rules, compare how often the **same
changed behavior** is formally established under its own prompt and
under the familiar `hold_clear` prompt. A model that returns a particular
changed implementation regardless of the instruction gets no benefit
from that constant behavior. The denominator includes all attempts.

On the paired SFT adapters require, separately at **both** lengths,
an increase of at least five percentage points, no seed declining
and exact one-sided p below .05/3. Use sign flips under exchangeability
of pattern totals with all 24 paired draws kept together, including
ties in the upper tail. The threshold adjusts for three claims. More
than 2% unknowns plus timeouts for any compared seed at either length
makes the claim inconclusive. Inference is conditional on these fits.

Also report absolute accuracy, behavior counts by requested rule,
seed counts, mixed and solved groups, statuses, token use, cutoffs and
declaration widths. Report how often all four answers in a matched
set are correct and how often all four implement the same proven rule.
These summaries and all frozen-start comparisons are descriptive.
A change in frequency does not imply reliable accuracy or general
understanding of unseen state machines.

## Reproduction

Supply the Exp 7l run as `$STARTS` and the Exp 7o run as `$FITS`.
Use fresh staging and output directories and the pinned images.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7p audit --jobs 3
python -m experiments.exp7p stage "$ADAPTERS" --starts "$STARTS" --fits "$FITS"
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7p sample "$D/draws.jsonl" --adapters "$ADAPTERS" --jobs 6
python -m experiments.exp7p verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7p crosscheck "$D/verified" --jobs 3
python -m experiments.exp7p analyze "$D/verified"
```
