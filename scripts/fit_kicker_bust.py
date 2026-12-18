"""Rebuild the fixed 2019–25 fits from the public cache used by grade_kicker_zero."""
import json

import numpy as np
import pandas as pd
from grade_kicker_zero import (
    BUST, KEY, KickerModel, examples, forecast, read_history, starters, week_start,
)
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from streamer.config import get_config


def fit(rows, columns):
    scaler = StandardScaler()
    x = scaler.fit_transform(rows[columns])
    model = LogisticRegression(C=1., tol=1e-9).fit(x, rows.bust.astype(int))
    weights = model.coef_[0] / scaler.scale_
    intercept = float(model.intercept_[0] - scaler.mean_ @ weights)
    # Publish ordinary coefficients in original units, without a pickled estimator.
    logits = intercept + rows[columns].to_numpy() @ weights
    np.testing.assert_allclose(1 / (1 + np.exp(-logits)), model.predict_proba(x)[:, 1])
    return {"intercept": intercept, **dict(zip(columns, weights))}


def refit(pool, slots, cfg):
    dates = week_start(pool)
    scores = []
    for when, group in slots.groupby(week_start(slots)):
        if not 201901 <= when <= 202518:
            continue
        past = pool[(dates < when) & ~pool.zero]
        features = group[KEY + list(KickerModel.FEATURES)]
        mean, _ = forecast(past, features, cfg)
        scores.append(features.assign(expected_points=mean, bust=group.fantasy_points.le(BUST)))
    rows = pd.concat(scores, ignore_index=True)
    if len(rows) != 3742 or rows.duplicated(KEY).any():
        raise ValueError("Incomplete historical replay")
    estimates = {"mean": fit(rows, ["expected_points"])}
    if cfg.profile == "espn":
        estimates["matchup"] = fit(rows, ["expected_points", "team_implied_total",
                                         "team_spread", "is_dome"])
    return estimates


if __name__ == "__main__":
    tw, kicks = read_history(get_config().raw_dir)
    proxy = starters(tw, kicks)
    fits = {}
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        pool, slots = examples(tw, kicks, proxy, cfg)
        fits[profile] = refit(pool, slots, cfg)
    print(json.dumps(fits, indent=2, allow_nan=False))
