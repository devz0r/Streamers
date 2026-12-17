"""Report historical season folds separately from the archived 2026 check."""

import argparse
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from streamer.roster.disagreement import ARMS

if __package__:
    from .score_disagreement import scores, table
else:
    from score_disagreement import scores, table


def groups(df):
    earlier = df.loc[df.season.lt(2026)]
    recent = df.loc[df.season.eq(2026)]
    if len(earlier):
        yield from earlier.groupby("season")
        yield "2022–25", earlier
    yield from ((f"W{w}", g) for w, g in recent.groupby("week"))
    yield "2026", recent


def compare(players, matches):
    for a, b, label in [("control", "base", "shared vs base"), ("candidate", "base", "split vs base"),
                        ("candidate", "control", "split vs shared")]:
        delta = players[a + "_crps"] - players[b + "_crps"]
        annual = delta.groupby(players.season).mean()
        better, worse = annual.lt(-1e-10).sum(), annual.gt(1e-10).sum()
        interval = (players[a + "_interval"] - players[b + "_interval"]).mean()
        brier = (matches[a + "_brier"] - matches[b + "_brier"]).mean()
        passes = delta.mean() < 0 and better >= 2 and worse <= 1 and interval <= 0 and brier <= 0
        yield (label, f"{delta.mean():+.6f}", better, worse, f"{interval:+.6f}", f"{brier:+.6f}",
               "pass" if passes else "defer")


def validate(players, matches, large, fits):
    for df in (players, matches, large, fits):
        if df.isna().any().any():
            raise ValueError("Missing results")
    expected = {(y, w) for y in range(2022, 2026) for w in range(5, 18)}
    actual = set(zip(players.season, players.week))
    if actual != expected | {(2026, w) for w in range(6, 15)}:
        raise ValueError("Missing or extra player week")
    for df in (matches, large):
        keys = expected if df is matches else set()
        counts = df.groupby(["season", "week"]).size()
        if set(counts.index) != keys | {(2026, w) for w in range(9, 15)} or not counts.eq(128).all():
            raise ValueError("Incomplete contests")
    if not matches.loc[matches.season.eq(2026), "won"].reset_index(drop=True).equals(large.won):
        raise ValueError("Changed matchups in second run")
    if fits.duplicated(["season", "position"]).any() or len(fits) != 20:
        raise ValueError("Incomplete training folds")


def matchup_table(matches):
    table(["Period", "N", "Win Brier", "Log loss", "Default wins", "FLEX wins", "Changed"],
          [(period, len(g), scores(g, "brier"), scores(g, "log"), f"{g.won.sum():g}",
            " / ".join(f"{g[arm + '_wins'].sum():g}" for arm in ARMS),
            g.base_swap.ne(g.candidate_swap).sum()) for period, g in groups(matches)])


def report(players, matches, large, fits):
    validate(players, matches, large, fits)
    table(["Period", "Player-weeks", "No stat", "CRPS", "Interval score", "70% coverage"],
          [(period, len(g), g.no_stat.sum(), scores(g, "crps"), scores(g, "interval"), scores(g, "coverage"))
           for period, g in groups(players)])
    table(["Period", "15th loss", "85th loss", "≤5 Brier", "≥20 Brier"],
          [(period, *(scores(g, name) for name in ("low", "high", "bust", "brier")))
           for period, g in groups(players)])
    table(["Period", "Position", "N", "CRPS", "Below floor", "Above ceiling"],
          [(period, p, len(g), scores(g, "crps"), scores(g, "floor"), scores(g, "ceiling"))
           for period, part in groups(players) if period in ("2022–25", "2026")
           for p, g in part.groupby("position")])
    table(["Period", "Position", "No stat", "N", "CRPS", "Split Δ total"],
          [(period, "QB" if qb else "RB/WR/TE", "yes" if absent else "no", len(g),
            scores(g, "crps"), f"{(g.candidate_crps - g.base_crps).sum():+.3f}")
           for period, part in groups(players) if period in ("2022–25", "2026")
           for (qb, absent), g in part.groupby([part.position.eq("QB"), "no_stat"])])
    table(["Season", "QB", "RB", "TE", "WR"],
          [(year, *(f"{r.n} · {r.shared:.3f} / {r.lower:.3f} / {r.upper:.3f}"
                    for r in part.sort_values("position").itertuples())) for year, part in fits.groupby("season")])
    matchup_table(matches)
    print("**Archived matchup sensitivity, 65,536 draws**\n")
    matchup_table(large)
    table(["Period", "Side", "N", "FLEX wins", "Changed", "Net wins"],
          [(period, label, len(g), " / ".join(f"{g[arm + '_wins'].sum():g}" for arm in ARMS),
            g.base_swap.ne(g.candidate_swap).sum(), f"{(g.candidate_wins - g.base_wins).sum():+g}")
           for period, part in groups(matches) if period in ("2022–25", "2026")
           for label, g in [("Favorite", part.loc[part.base_p.ge(.5)]), ("Underdog", part.loc[part.base_p.lt(.5)])]])
    table(["2022–25", "Δ CRPS", "Better", "Worse", "Δ interval", "Δ win Brier", "Rule"],
          compare(players.loc[players.season.lt(2026)], matches.loc[matches.season.lt(2026)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    frames = [pq.ParquetFile(args.output / f"{name}.parquet").read(use_threads=False).to_pandas()
              for name in ("players", "matches", "large")]
    report(*frames, pd.read_csv(args.output / "fits.csv"))
