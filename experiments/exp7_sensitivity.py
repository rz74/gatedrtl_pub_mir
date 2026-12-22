"""Prospective simulation only. These invented probabilities are not model measurements."""
import numpy as np


def main():
    rng = np.random.default_rng(701)
    # 2,000 hypothetical replications, shared random sign matrix for all trials.
    flips = rng.choice([-1, 1], size=(48, 20_000)).astype("f")
    for effect in (0, .03, .05, .075, .10):
        p = rng.uniform(.20, .50, (2000, 48, 1))
        delta = effect + rng.choice([-.06, .06], size=p.shape) + np.array([-.03, 0, .03])
        base = rng.binomial(8, p, size=delta.shape)
        change = rng.binomial(8, p+delta) - base
        spec = change.sum(axis=2).astype("f")
        obs = spec.sum(axis=1)
        pval = (1 + ((spec @ flips) >= obs[:, None]).sum(axis=1))/20001
        keep = (pval < .05) & (obs >= .05*48*3*8) & (change.sum(axis=1).min(axis=1) >= 0)
        print(f"mean effect {effect:.3f}, H7 supported {keep.mean():.3f}")


if __name__ == "__main__":
    main()
