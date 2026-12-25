# Exp 7s — varied wording helped the taught rules but left the fourth unsolved

**With paraphrased instructions and the output clause first, all three
methods scored 0/1,152 on discard history and retain hit.** Continued
supervised fine-tuning (SFT) improved the chance of getting all three
taught rules right from 9.0% to 32.8%. Proof-only GRPO reached 31.6%,
but a single fit accounted for 363 of its 364 successes. Only SFT over
frozen on the taught rules met the preregistered criteria.

[Protocol](../docs/EXP7S.md) · [Aggregate](exp7s.json) ·
[Runner](../experiments/exp7s.py) · [Wording study](exp7r.md)

## What the model had to combine

The detector has two independent choices on an invalid clock edge.
It can hold or discard previous samples. It can also clear the output
or keep its previous value. Training covered three combinations. Only
hold history appeared with keep hit. The fourth combination requires
breaking that association. For example, the changed instruction reads

> On non-reset edges with valid=0, retain the previous value of hit, ignore din and forget all earlier samples.

Each of three Qwen3-1.7B adapters from [Exp 7q](exp7q.md) was evaluated
unchanged and after two separate 48-step continuations. Both used the
same 96 prompts with a mix of four wordings on 11- and 13-bit training
targets. SFT used one proven answer per prompt. GRPO sampled eight and
received only a binary proof reward. The methods matched prompt slots
and updates, with different amounts of generation and supervision.
All wordings appeared during continuation. Discard/keep never did.

We used 48 fresh words at 12 and 14 bits. We asked for each behavior
separately using matched sampling seeds. **Seen** requires proofs on
all three taught rules for a given word, fit and draw. **Held** requires
a proof on discard/keep. **Four** requires both. Counts in each row
are out of 1,152 matched sets, including all failures. The first four
outcomes are individual proofs. Changed uses both wording changes.

| Format | Method | Hold/clear | Hold/keep | Discard/clear | Held | Seen | Four |
|---|---|---:|---:|---:|---:|---:|---:|
| Changed | Frozen | 789 | 810 | 371 | 0 | 104 | 0 |
| Changed | SFT | 818 | 1,128 | 702 | 0 | 378 | 0 |
| Changed | GRPO | 752 | 1,131 | 749 | 0 | 364 | 0 |
| Original | Frozen | 1,088 | 1,118 | 1,121 | 717 | 1,033 | 666 |
| Original | SFT | 1,132 | 1,148 | 1,098 | 400 | 1,074 | 380 |
| Original | GRPO | 1,057 | 1,128 | 754 | 87 | 715 | 85 |

**Retention also suffered.** With the original phrasing, withheld
proofs fell from 62.2% frozen to 34.7% after SFT and 7.6% after GRPO.
Even SFT, which improved the taught rules in aggregate, lost many of
the original successes on the fourth combination. These comparisons
are descriptive. No continuation with only the original wording was
included, so the effect of wording diversity alone is unidentified.

## Why the seed requirement mattered

Each entry below counts matched sets with three proofs on Changed,
out of 192 per seed or 576 overall at that length.

| Bits | Method | Seed 2 | Seed 3 | Seed 4 | Total |
|---|---|---:|---:|---:|---:|
| 12 | Frozen | 26 | 5 | 30 | 61 |
| 12 | SFT | 53 | 60 | 87 | 200 |
| 12 | GRPO | 187 | 0 | 1 | 188 |
| 14 | Frozen | 18 | 4 | 21 | 43 |
| 14 | SFT | 55 | 52 | 71 | 178 |
| 14 | GRPO | 176 | 0 | 0 | 176 |

On Changed, we required at least five percentage points of improvement,
no seed decline and exact one-sided p below .05/6 at **each** length.
The paired tests flip the sign of each word's total difference over
fits and draws. They condition on the fitted adapters. The following
contrasts are for Seen. All three Held contrasts tied at zero with
p = 1 at both lengths.

| Contrast | 12-bit change (pp) | p | 14-bit change (pp) | p | Supported |
|---|---:|---:|---:|---:|---|
| SFT minus frozen | +24.13 | 5.96e-08 | +23.44 | 5.96e-08 | Yes |
| GRPO minus frozen | +22.05 | 5.96e-08 | +23.09 | 1.19e-07 | No |
| GRPO minus SFT | -2.08 | 0.954 | -0.35 | 0.624 | No |

GRPO seed 3 failed every discard/clear request on Changed (0/384).
Seed 4 proved only 3/384 hold/clear requests. The two fits failed on
different instructions. A small paired p for the pooled improvement
over frozen cannot establish consistency across training seeds.

## Which behavior did the wrong answers implement?

On Changed, independent proofs classified the withheld responses as
follows. We require a proof of the alternative rule for classification.

| Method | Hold/clear | Hold/keep | Discard/clear | Discard/keep | Unclassified |
|---|---:|---:|---:|---:|---:|
| Frozen | 71 | 864 | 0 | 0 | 217 |
| SFT | 0 | 1,132 | 0 | 0 | 20 |
| GRPO | 0 | 1,132 | 0 | 0 | 20 |

Both continuations implemented the requested output hold while
incorrectly retaining the history in 98.3% of attempts. In an
exploratory check, the withheld answer even had the same normalized
RTL source hash as a proven hold/keep answer under the matched seed
in 759 frozen, 1,111 SFT and 984 GRPO cases. We can observe the output
association directly. The model's internal strategy remains unknown.

To repeat the exploratory count on verified draws, use the same
word, fit and sampling seed for the two requests.

```python
from collections import Counter
from pathlib import Path
from experiments.exp7s import read, schedule

seen = {}
held = {}
for row, (problem, meta) in zip(read(Path("verified/draws.jsonl")), schedule(), strict=True):
    if meta["condition"] != "both":
        continue
    key = (meta["arm"], problem.task.pattern, meta["sample_seed"])
    if meta["rule"] == "hold_keep" and row["reward"]:
        seen[key] = row["rtl_hash"]
    if meta["rule"] == "flush_keep":
        held[key] = row.get("rtl_hash")
print(Counter(k[0].split("_")[0] for k, h in seen.items() if h == held[k]))
```

## Training and verification

Each GRPO fit sampled 768 responses. Only groups containing both
proofs and failures provided within-group reward differences. Of
288 groups, 58 were mixed, 56 had no proofs and 174 had eight proofs.

| Seed | Proven | No proofs | Mixed | Eight proofs | Generated tokens |
|---|---:|---:|---:|---:|---:|
| 2 | 743 | 0 | 21 | 75 | 133,348 |
| 3 | 403 | 41 | 17 | 38 | 126,612 |
| 4 | 611 | 15 | 20 | 61 | 131,998 |

Each supervised fit used 16,288 answer tokens. All six continuations
changed 392 adapter tensors. Training replay matched all 2,304 GRPO
scores. The [aggregate](exp7s.json) includes per-rule solved and mixed
group rates, per-seed effects, behavior counts and training statistics.

Evaluation consumed 6,835,968 prompt and 4,743,216 generated tokens.
Local replay matched all 27,648 responses. There were 18,098 proofs,
8,970 counterexamples, 555 rejections, 23 missing answers and two
conversion errors. All 23 token cutoffs remained in the denominator.
There were no timeouts or unknowns. Of 8,251 alternative proof attempts
on counterexamples, 8,237 succeeded.

The two conversion errors came from the same source in two 14-bit
requests to frozen seed 3. Bounded checking and remapped ABC produced
counterexamples to each request. A separate unbounded proof confirmed
hold/clear in both cases. Each retained its original error status,
unclassified behavior and zero reward. Each affected cell had one
error in 192 draws, below the 2% threshold.

Independent Icarus simulation matched the stream oracle for all
857 distinct successful task and source pairs, covering 17,268,736
streams and 303,628,288 clock edges.

## Next test

Rotate which rule is withheld across four supervised training sets
from a common starting point without prior task-specific exposure to
the pairs. Include an all-four control and balance the wording. If
the wrong answer tracks the only partner seen with a given action,
that would help distinguish a learned association from a specific
difficulty discarding history while retaining the output.
