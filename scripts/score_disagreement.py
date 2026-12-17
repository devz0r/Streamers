"""Report paired scores from grade_disagreement.py."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.roster.disagreement import ARMS


def table(headers, rows):
    print("|", " | ".join(headers), "|")
    print("|---|" + "---:|" * (len(headers) - 1))
    for row in rows:
        print("|", " | ".join(map(str, row)), "|")
    print()


def groups(df):
    return [*df.groupby("week"), ("All", df)]


def scores(g, metric):
    return " / ".join(f"{g[arm + '_' + metric].mean():.6f}" for arm in ARMS)


def compare(df, metric, arm, ref):
    delta = df[arm + "_" + metric] - df[ref + "_" + metric]
    by_week = delta.groupby(df.week).mean()
    return float(delta.mean()), int(by_week.lt(-1e-10).sum()), int(by_week.gt(1e-10).sum())


def decisions(players, matches):
    for arm, ref in [("control", "base"), ("candidate", "base"), ("candidate", "control")]:
        change, better, worse = compare(players, "crps", arm, ref)
        interval = compare(players, "interval", arm, ref)[0]
        matchup = compare(matches, "brier", arm, ref)[0]
        ok = change < 0 and better >= 2 and worse <= 1 and interval <= 0 and matchup <= 0
        yield (f"{arm} vs {ref}", f"{change:+.6f}", better, worse,
               f"{interval:+.6f}", f"{matchup:+.6f}", "pass" if ok else "defer")


def report(players, matches):
    if (set(players.week) != set(range(6, 15)) or set(matches.week) != set(range(9, 15))
            or not matches.groupby("week").size().eq(128).all() or matches.isna().any().any()
            or players.drop(columns="gap").isna().any().any()):
        raise ValueError("Incomplete paired replay")
    table(["Week", "N", "2+ sources", "Slope", "CRPS", "Interval score", "20+ Brier"],
          [(wk, len(g), g.gap.count(), f"{g.beta.iloc[0]:+.4f}" if wk != "All" else "—",
            scores(g, "crps"), scores(g, "interval"), scores(g, "brier")) for wk, g in groups(players)])
    table(["Arm", "Coverage", "Below floor", "Above ceiling", "Width"],
          [(arm, *(f"{players[arm + '_' + k].mean():.2%}" for k in ("coverage", "floor", "ceiling")),
            f"{players[arm + '_width'].mean():.4f}") for arm in ARMS])
    table(["Gap", "N", "Mean gap", "Bias", "Residual SD", "CRPS", "Coverage"],
          [(key, len(g), f"{g.gap.mean():.3f}" if key != "missing" else "—",
            f"{err.mean():+.4f}", f"{err.std():.4f}", scores(g, "crps"), scores(g, "coverage"))
           for key, g in players.groupby("group") for err in [(g.actual - g.mean_points) / g.sd]])
    table(["Gap", "Below floor", "Above ceiling"],
          [(key, *(" / ".join(f"{g[arm + '_' + tail].mean():.2%}" for arm in ARMS)
                   for tail in ("floor", "ceiling"))) for key, g in players.groupby("group")])
    table(["Week", "N", "Win Brier", "Log loss", "Default wins", "FLEX wins"],
          [(wk, len(g), scores(g, "brier"), scores(g, "log"), f"{g.won.sum():g}",
            " / ".join(f"{g[arm + '_wins'].sum():g}" for arm in ARMS))
           for wk, g in groups(matches)])
    table(["Side", "N", "Default wins", "FLEX wins", "Changed", "Net wins vs base"],
          [(key, len(g), f"{g.won.sum():g}",
            " / ".join(f"{g[arm + '_wins'].sum():g}" for arm in ARMS),
            g.candidate_swap.ne(g.base_swap).sum(), f"{(g.candidate_wins - g.base_wins).sum():+g}")
           for key, g in [("Favorite", matches[matches.base_p >= .5]),
                          ("Underdog", matches[matches.base_p < .5]), ("All", matches)]])
    table(["Comparison", "Δ CRPS", "Better", "Worse", "Δ interval", "Δ win Brier", "Rule"],
          decisions(players, matches))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    report(pd.read_parquet(args.path / "players.parquet"), pd.read_parquet(args.path / "matches.parquet"))
