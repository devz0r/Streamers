"""Print the paired situational usage tables from grade_usage output."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.roster.situational_usage import FEATURES

if __package__:
    from .grade_usage import forecasts
else:
    from grade_usage import forecasts


def table(headers, rows):
    def show(fields):
        print("|", " | ".join(map(str, fields)), "|")

    show(headers)
    show(["---"] + ["---:"] * (len(headers) - 1))
    for row in rows:
        show(row)
    print()


def groups(df):
    return [*df.groupby("season"), ("All", df)]


def losses(g, key):
    errors = g[key] - g.actual
    return np.sqrt((errors ** 2).mean()), errors.abs().mean()


def compare(df, ref, key):
    change = np.array([np.subtract(losses(g, key), losses(g, ref)) for _, g in groups(df)])
    wins = (change[:-1, 0] < 0).sum()
    rmse, mae = change[-1]
    return (f"{rmse:+.5f}", f"{mae:+.5f}", wins, "pass" if wins >= 3 and rmse < 0 and mae <= 0 else "defer")


def interval(df, key):
    """Paired resampling of NFL weeks within seasons, conditional on the fits."""
    rng = np.random.default_rng(730)
    totals = np.zeros((5000, 3))
    for _, g in df.groupby("season"):
        x = pd.DataFrame({"n": np.ones(len(g)), "base": (g.base - g.actual) ** 2,
                          "new": (g[key] - g.actual) ** 2})
        blocks = x.groupby(g.week).sum().to_numpy()
        indices = rng.integers(len(blocks), size=(len(totals), len(blocks)))
        totals += blocks[indices].sum(axis=1)
    n, old, new = totals.T
    return np.quantile(np.sqrt(new / n) - np.sqrt(old / n), [.025, .975])


def report(path):
    frame = pd.read_parquet(path / "predictions.parquet")
    outcomes = pd.read_csv(path / "lineups.csv")
    df = frame.dropna(subset=["actual"])
    keys = ["base", *FEATURES, "control", *("adjusted_" + k for k in FEATURES)]
    if (set(df.season) != set(range(2022, 2026)) or frame.duplicated(["season", "week", "player"]).any()
            or not np.isfinite(frame[keys].values).all()):
        raise ValueError("Unpaired predictions")
    table(["Season", "Eligible", "Graded", "Snap zeros", "RB", "WR", "TE", *FEATURES],
          [(year, len(g), len(s), s.verified.sum(), *(s.position.eq(p).sum() for p in ("RB", "WR", "TE")),
            *(s[list(cols)].ne(0).any(axis=1).sum() for cols in FEATURES.values()))
           for year, g in groups(frame) for s in [g.dropna(subset=["actual"])]])
    for ref, prefix in [("base", ""), ("control", "adjusted_")]:
        table(["Season", ref, *FEATURES],
              [(year, *("%.5f / %.5f" % losses(g, k)
                        for k in [ref, *(prefix + name for name in FEATURES)])) for year, g in groups(df)])
    table(["Model", "Δ RMSE", "Δ MAE", "Years better", "Gate",
           "Control Δ RMSE", "Control Δ MAE", "Years better", "Gate"],
          [(name, *compare(df, "base", name), *compare(df, "control", "adjusted_" + name))
           for name in FEATURES])
    table(["Input", "Exposed", "Base RMSE", "New RMSE", "RB Δ", "WR Δ", "TE Δ"],
          [(name, len(g), f"{losses(g, 'base')[0]:.5f}", f"{losses(g, name)[0]:.5f}",
            *(f"{losses(pos, name)[0] - losses(pos, 'base')[0]:+.5f}"
              for p in ("RB", "WR", "TE") for pos in [g.loc[g.position.eq(p)]]))
           for name, cols in FEATURES.items() for g in [df.loc[df[list(cols)].ne(0).any(axis=1)]]])
    table(["Input", "RB", "WR", "TE", "Δ RMSE 2.5%", "97.5%"],
          [(name, *(g.position.eq(p).sum() for p in ("RB", "WR", "TE")),
            *(f"{v:+.5f}" for v in interval(df, name)))
           for name, cols in FEATURES.items() for g in [df.loc[df[list(cols)].ne(0).any(axis=1)]]])
    # Fit again without the undated season on either side of any fold.
    dated = forecasts(df.loc[df.season.lt(2025)].drop(columns=keys[1:]))
    table(["Dated only", "Graded", "Exposed", "Base", "Vacancy"],
          [(year, len(g), g[list(FEATURES["vacancy"])].ne(0).any(axis=1).sum(),
            *("%.5f / %.5f" % losses(g, key) for key in ["base", "vacancy"]))
           for year, g in groups(dated)])
    rows = []
    if (set(outcomes.season) != set(df.season) or outcomes.duplicated(["season", "policy"]).any()
            or outcomes.isna().any().any()):
        raise ValueError("Incomplete lineup replay")
    for year, group in groups(outcomes):
        g = group.groupby("policy").sum()
        if set(g.index) != {"base", *FEATURES} or g.n.nunique() != 1 or g.changed.base:
            raise ValueError("Unpaired lineups")
        base = g.loc["base"]
        rows.append((year, int(base.n), f"{base.wins:g}", f"{base.points:.2f}",
                     *(f"{int(p.changed)} / {p.wins - base.wins:+g} / {p.points - base.points:+.2f}"
                       for name in FEATURES for p in [g.loc[name]])))
    table(["Season", "Team-weeks", "Wins", "Points", *FEATURES], rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    report(parser.parse_args().out)
