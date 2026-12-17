"""Offline test of source dispersion as a predictor of score uncertainty."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import outcome

ARMS = ("base", "control", "candidate")
PROBS = (np.arange(512) + .5) / 512


def reference(frame: pd.DataFrame) -> np.ndarray:
    """Midpoint quantiles of the lineup simulator for healthy skill players."""
    curves = {}
    grid = []
    for player in frame.itertuples():
        key = player.position, outcome.level(player.mean_points)
        if key not in curves:
            curves[key] = np.interp(PROBS, *outcome.shape(player.position, player.mean_points))
        grid.append(np.maximum(0., player.mean_points + player.sd * curves[key]))
    return np.asarray(grid)


def widen(base, multiplier):
    """Change only the spread, preserving the mean even when the floor binds."""
    center = base.mean(axis=1, keepdims=True)
    result = np.maximum(0., center + (base - center) * multiplier[:, None])
    total = result.mean(axis=1, keepdims=True)
    result *= np.divide(center, total, out=np.ones_like(total), where=total > 0)
    return np.where(multiplier[:, None] == 1, base, result)


def metrics(grid, y):
    """Equal-weight empirical CRPS, central interval and 20-point probabilities."""
    absolute = np.abs(grid - y[:, None]).mean(axis=1)
    ranks = (2 * np.arange(grid.shape[1]) + 1) / grid.shape[1] - 1
    low, high = np.quantile(grid, [.15, .85], axis=1)
    width = high - low
    interval = width + (np.maximum(low - y, 0) + np.maximum(y - high, 0)) / .15
    chance = (grid >= 20).mean(axis=1)
    return dict(crps=absolute - grid @ ranks / grid.shape[1], interval=interval, width=width,
                coverage=(low <= y) & (y <= high), floor=(y < low), ceiling=(y > high),
                brier=(chance - (y >= 20)) ** 2)


def design(frame, sources):
    observed = sources.notna()
    x = pd.DataFrame({pos: frame.position.eq(pos).astype(float) for pos in ("RB", "WR", "TE")})
    x["projection"] = frame.mean_points
    x["scale"] = frame.sd
    x = x.join(observed.astype(float))
    x["gap"] = sources.std(axis=1, ddof=0).div(frame.sd).where(observed.sum(axis=1).ge(2))
    return x


def fit(train, response, test):
    """Augment identical controls with one extra regressor. No test label input."""
    ok = train.gap.notna() & np.isfinite(response)
    x = train.loc[ok]
    if x.empty:
        return {key: np.ones(len(test)) for key in ARMS}, 0.
    mu = x.mean()
    scale = x.std(ddof=0).replace(0., 1.)

    def matrix(rows):
        z = ((rows - mu) / scale).clip(-3, 3).fillna(0.)
        return np.column_stack((np.ones(len(z)), z))

    a, b = matrix(x), matrix(test)
    result = {"base": np.ones(len(test))}
    for arm, n in (("control", a.shape[1] - 1), ("candidate", a.shape[1])):
        cols = a[:, :n]
        beta = np.linalg.solve(cols.T @ cols + 300 * np.eye(n), cols.T @ response[ok])
        mult = np.clip(1. + b[:, :n] @ beta, .75, 1.25)
        result[arm] = np.where(test.gap.notna(), mult, 1.)
    return result, float(beta[-1])


def training_response(frame, grid):
    mean = frame.mean_points.to_numpy()
    expected = np.abs(grid - mean[:, None]).mean(axis=1)
    miss = np.abs(frame.actual.to_numpy() - mean)
    return np.minimum(4, miss / np.maximum(1e-8, expected)) - 1
