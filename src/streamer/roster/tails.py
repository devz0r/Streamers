"""Paired mean-preserving recalibration of simulated weekly scores."""

from itertools import product

import numpy as np

from .disagreement import PROBS, metrics

GRID = np.array(sorted(product((1., .9, 1.1, .8, 1.2), repeat=2),
                       key=lambda pair: sum((round(v * 10) - 10)**2 for v in pair)))
SHARED = GRID[:, 0] == GRID[:, 1]


def adjust(base, lower, upper):
    """Stretch around the original mean, translating without going below zero.

    For ordered scores v and target sum S, the shift is the smallest of
    (S - sum(v[-k:])) / k over nonempty suffixes. The maximizing positive
    support of sum(max(v + shift, 0)) is always one of these suffixes.
    """
    if lower == upper == 1.:
        return base.copy()
    if lower <= 0 or upper <= 0:
        raise ValueError("Positive multipliers required")
    d = base - base.mean(axis=1, keepdims=True)
    v = np.where(d < 0, d * lower, d * upper)
    suffix = np.cumsum(v[:, ::-1], axis=1)
    k = np.arange(1, base.shape[1] + 1)
    shift = ((base.sum(axis=1, keepdims=True) - suffix) / k).min(axis=1)
    return np.maximum(v + shift[:, None], 0.)


def losses(q, y):
    """Proper distribution, interval and tail scores on exactly the same rows."""
    result = metrics(q, y)
    for p, key in ((.15, "low"), (.85, "high")):
        error = y - np.quantile(q, p, axis=1)
        result[key] = np.maximum(p * error, (p - 1) * error)
    result["bust"] = ((q <= 5).mean(axis=1) - (y <= 5))**2
    return result


class Calibration:
    """Store cumulative training losses only. Update after the season closes."""

    def __init__(self):
        self.cost = {}
        self.count = {}

    def update(self, pos, q, y):
        if len(y) == 0:
            return
        if q.shape != (len(y), len(PROBS)) or not np.isfinite(y).all() or not np.isfinite(q).all():
            raise ValueError("Incomplete player outcomes or distributions")
        sums = self.cost.setdefault(pos, np.zeros(len(GRID)))
        for i, (lo, hi) in enumerate(GRID):
            scores = adjust(q, lo, hi)
            # Midpoint quantile integration equals empirical CRPS for this grid.
            err = y[:, None] - scores
            sums[i] += 2 * (PROBS * err - np.minimum(err, 0.)).mean(axis=1).sum()
        self.count[pos] = self.count.get(pos, 0) + len(y)

    def pair(self, pos, shared):
        n = self.count.get(pos, 0)
        if not n:
            return 1., 1.
        cost = np.where(SHARED, self.cost[pos], np.inf) if shared else self.cost[pos]
        best = GRID[np.flatnonzero(cost <= cost.min() + 1e-10)[0]]
        return tuple(1 + (best - 1) * n / (n + 300))

    def forecast(self, positions, q):
        result = {"base": q, "control": q.copy(), "candidate": q.copy()}
        for pos in np.unique(positions):
            which = positions == pos
            for arm in ("control", "candidate"):
                result[arm][which] = adjust(q[which], *self.pair(pos, shared=arm == "control"))
        for scores in result.values():
            np.testing.assert_allclose(scores.mean(axis=1), q.mean(axis=1), atol=1e-10, rtol=0)
        return result
