# Exp 7b — paired module skeleton study

Frozen 2026-12-22 before sampling. The previous Qwen3-1.7B calibration obtained no proofs in
768 samples. This new comparison uses fresh patterns. Previous samples are excluded.

**Question.** Does supplying a valid clocked module shell improve the chance of generating a
provably correct overlapping detector? This measures end-to-end behavior. Reaching formal
verification is a separate diagnostic. Improvements in syntax alone cannot support the claim.

**Design.** Use the same Qwen3-1.7B revision as Exp 7,
`70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. Select 12 patterns of each length 8, 9, 10 and
11 by deterministic hash ordering. Exclude every reversal and complement orbit in the entire
previous suite, then use each new orbit once. Both sampling protocols use each pattern.
The paired manifest SHA-256 is
`04b34c63c802dd9c7416c0b7fedc80a53a3dae78234129d8b4a2408cc5855845`.

- Control uses the original behavioral prompt and module header.
- Skeleton appends the same header in a complete module with a rising-edge process, reset
  priority, output clearing on reset and on invalid cycles, and empty sections for state
  declarations, state reset and the transition/output logic. It supplies no matching algorithm.
  Both arms must return full RTL. No automatic insertion, repair, extra reward or retries.
- Eight draws per arm per specification, 768 per arm. Paired request seeds, adjacent positions
  alternating order in batches of 64, one model load, bfloat16, thinking off, temperature 1,
  top-p 1, no top-k, 768 completion tokens, 2,048 context. Report actual token use. The
  skeleton necessarily adds prompt tokens. All attempts count, including cutoffs.

**Decision.** Success requires the existing unbounded reset-aware equivalence proof.
The primary statistic is skeleton minus control proof rate across all draws. Under exchangeability,
swap all paired arm labels together per pattern including both protocols and all draws.
Use the exact one-sided sign-flip distribution over 48 patterns, counting ties in the upper tail.
Support requires a positive difference and p < .05. Otherwise report no support. Above 2%
unresolved (timeout or unknown) in either arm report inconclusive. Incomplete draws or tool
errors invalidate the analysis until recovered from the original responses. No new sampling
after seeing outcomes.

Report by arm and cell the status counts, cutoff count, number reaching a decisive formal
verdict, proof rate given a decisive verdict, mixed and solved group fractions, distinct
successful source hashes and token usage. Conditional rates are descriptive because each
arm can send different candidates to the solver. No claim about unseen families, optimization
or training. This comparison does not authorize a training run or a change in model size.

## Reproduction

Run from the repository root in the study image with its fixed model snapshot available
locally. Use a fresh output directory. Sampling and analysis run in separate processes.

```bash
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
pytest -q tests/test_exp7b.py
mkdir -p results/raw/exp7b
/opt/rl/bin/python -m experiments.exp7b sample results/raw/exp7b/draws.jsonl --jobs 6
python -m experiments.exp7b analyze results/raw/exp7b/draws.jsonl
```
