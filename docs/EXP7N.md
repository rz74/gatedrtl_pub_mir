# Exp 7n — can detector models adapt to a change in the sampling rule?

[Exp 7m](../results/exp7m.md) showed strong performance when an explicit
length appeared in prose. Most proven answers tracked the demonstrated
construction. Here a correct answer must also change when the history
advances. No further training, answer prefix, repair or demonstrations.

## Paired tasks

Use the nine [Exp 7m checkpoints](../experiments/exp7m.py) with the same
Qwen3-1.7B revision and the English target wording. Freeze each adapter
and configuration by SHA-256. Both fine-tuning stages used every-edge
detectors. The starting SFT adapters saw 7, 10, 11 and 13 bits. The two
continuations saw 10, 11 and 13. Earlier evaluations used both evaluation
lengths. Pretraining exposure is unknown.

Generate 24 fresh 12-bit and 24 fresh 14-bit patterns. At each width take
six per first-bit and proper self-overlap combination, excluding prior
orbits through Exp 7m under reversal and complement. Keep original
holdouts sealed. Each pattern appears twice.

* **Plain** samples every non-reset rising edge.
* **Valid** adds one input. On a non-reset edge with valid low, ignore
  the data bit, preserve all history and clear the registered output.
  Otherwise sample as usual. Synchronous active-high reset takes priority
  even when valid is low. In both tasks a hit must appear on the edge
  that completes the full pattern, including overlapping occurrences.

The prompt supplies the interface and behavior, including a target such
as `the 12-bit pattern 001010011011`. Plain requests use 214 and 216 tokens
at the two lengths. Valid requests use 239 and 241. The intervention
includes the extra port and longer instructions. A drop alone cannot
isolate the contribution of transition logic versus interface handling.

Manifest `854bde4b58f5a4a5ec882c088341fde27fc81824b077e9018d755f6bfddbac5e`.

## Sampling and credit

Use one engine and the [Exp 7i settings](EXP7I.md). Each 32-request
block contains four patterns and eight draws per pattern. Rotate the
starting adapter and alternate which rule comes first, balanced within
each adapter and length. Use the same sampling seed for a given pattern
and draw across all nine adapters and both rules. Keep the task key
specific to the actual rule for scoring and replay. Each cell has 576
draws, giving 6,912 responses in total.

Keep all draws including duplicates, rejections, missing code and
cutoffs at 768 new tokens. Only unbounded sequential equivalence after
reset earns credit. Score the gated port without restricting valid.
Apply the existing witness procedures, replay every response on CPU and
stop on missing draws, unresolved errors or disagreement. More than 2%
unknowns plus timeouts for any relevant seed at either length makes that
claim inconclusive.

## Decisions fixed before sampling

1. Assess each method's ability to generate valid-gated solutions in
   absolute terms. Our descriptive reliability criterion requires at
   least 50% proven draws at each length and at least 12 of 24 patterns
   solved once or more in eight draws for every seed at each length.
   Report smaller successes and mixed groups even if the criterion fails.
2. Test two improvement claims on **valid** inputs. Compare each of
   literal-trained GRPO and continued SFT to its frozen SFT starts.
   For each claim require a gain of at least five percentage points,
   no declining seed and exact one-sided p below .025 at **each** length.
   Flip pattern totals under exchangeability, retaining all 24 paired
   responses for each pattern together. Include ties in the upper tail.
   The threshold accounts for the two claims. Inference is conditional
   on these fitted adapters.

Report the paired plain and valid outcomes, seed counts, proof rates,
statuses, cutoffs, token use, history declarations, and groups containing
both rewards or any proof. The plain comparison is descriptive. This
design cannot establish a GRPO advantage over continued supervision.

## Diagnostic checks

For every valid design with a decisive verdict, simulate the synthesized
logic on a continuous target, single invalid edges with both data values
before every target bit, two stalls following a hit, reset while invalid
before the last bit and repeated stalls between samples of two successive
targets. Compare every edge with an independent string oracle. Report
the counts conditional on passing the continuous target as well as the
overall counts. A diagnostic pass has no effect on credit.

Independently compile each distinct successful source and specification
pair with Icarus. Enumerate all n+1-bit sample streams after reset.
For valid designs vary valid at reset, insert a stall with opposite data
before one sample at a position determined by the stream index, and
stall again after the last sample. This covers every data stream under
one gap schedule each. The formal proof covers arbitrary stall schedules.

## Reproduction

Use the Exp 7f starting directory and the six Exp 7l fits. Use fresh
output directories in the pinned environments.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7n audit --jobs 3
python -m experiments.exp7n stage "$ADAPTERS" --starts "$STARTS" --fits "$FITS"
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7n sample "$D/draws.jsonl" --adapters "$ADAPTERS" --jobs 6
python -m experiments.exp7n verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7n crosscheck "$D/verified" --jobs 3
python -m experiments.exp7n analyze "$D/verified"
```
