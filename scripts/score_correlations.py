"""Offline paired distribution comparisons. Negative deltas favor the first model."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

MODELS = ("current", "independent", "half")


def paired(delta, games):
    """Cluster the paired mean by game, retaining pair weights."""
    mean = delta.mean()
    sums = (delta - mean).groupby(games).sum()
    n = len(sums)
    return mean, np.sqrt((sums**2).sum() * n/(n-1))/len(delta) if n > 1 else np.nan


def summary(g):
    valid = g.dropna(subset=["left", "right", "predicted"])
    observed = valid.left.corr(valid.right) if len(valid) >= 2 else np.nan
    result = dict(pairs=len(g), games=g.game.nunique(), residual_pairs=len(valid),
                  predicted=valid.predicted.mean(), observed=observed)
    for name in MODELS:
        for col in [name, name+"_sum", name+"_diff"]:
            result[col] = g[col].mean()
    for a, b in [("current", "independent"), ("half", "current"), ("half", "independent")]:
        key = a + "_minus_" + b
        result[key], result[key+"_se"] = paired(g[a]-g[b], g.game)
    return result


def score(d):
    d = d.copy()
    for name in MODELS:
        parts = d[[name+"_sum", name+"_diff"]]
        if not np.isfinite(parts).all().all() or (parts < 0).any().any():
            raise ValueError("Invalid paired loss")
        d[name] = parts.mean(axis=1)
    rows = []
    for profile, batch in d.groupby("profile"):
        for period, sample in [("history", batch[batch.year < 2026]), *batch.groupby("year")]:
            def add(group, band, g):
                rows.append(dict(profile=profile, period=period, group=group, band=band, **summary(g)))

            add("all", "all", sample)
            for name, g in sample.groupby("pair"):
                add(name, "all", g)
            for band, g in sample.groupby("band"):
                add("all", band, g)
                if period == "history":
                    for name, subset in g.groupby("pair"):
                        add(name, band, subset)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    results = score(pd.read_csv(args.panel))
    if args.save:
        results.to_csv(args.save, index=False, float_format="%.8f")
    print(results.query("group=='all' and band=='all'").round(6).to_string(index=False))
