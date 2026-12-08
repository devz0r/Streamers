"""How much eliminated teams stop making pickups once the playoffs start (Sleeper archive).

    python scripts/playoff_activity.py ARCHIVE_DIR

ARCHIVE_DIR: an unpacked ``sleeper-archive`` release (``data/sleeper_archive.py``).
Leagues whose playoffs start in weeks 14-16 and whose bracket names the whole
playoff field. Pickups (waiver claims and free-agent adds) a team-week, for
teams that made the playoffs and teams that did not, early in the season, in
the last three regular-season weeks, and in each playoff week. Aggregates only.
DECISIONS.md, "Clinched with a week to play".
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd


def main(d: str) -> int:
    lg = pd.read_parquet(f"{d}/leagues.parquet")
    tm = pd.read_parquet(f"{d}/teams.parquet")
    mv = pd.read_parquet(f"{d}/moves.parquet")
    lg = lg[(lg.playoff_week_start >= 14) & (lg.playoff_week_start <= 16)]
    tm = tm.merge(lg[["season", "league", "playoff_week_start", "playoff_teams"]], on=["season", "league"])
    tm["playoff"] = tm.finish.notna()
    chk = tm.groupby(["season", "league"]).agg(n=("playoff", "sum"), want=("playoff_teams", "first"))
    ok = chk[chk.n == chk.want].index
    tm = tm.set_index(["season", "league"]).loc[ok].reset_index()
    adds = (mv[(mv.kind == "add") & mv.type.isin(["waiver", "free_agent"])]
            .groupby(["season", "league", "roster_id", "week"]).size().rename("adds").reset_index())
    grid = tm[["season", "league", "roster_id", "playoff", "playoff_week_start"]].merge(
        pd.DataFrame({"week": range(1, 18)}), how="cross")
    grid = grid.merge(adds, on=["season", "league", "roster_id", "week"], how="left").fillna({"adds": 0})
    grid = grid[grid.week <= grid.playoff_week_start + 2]
    grid["phase"] = np.where(grid.week >= grid.playoff_week_start, "playoff weeks",
                             np.where(grid.week >= grid.playoff_week_start - 3, "last 3 regular weeks", "earlier"))
    print(f"{len(ok)} leagues")
    t = grid.groupby(["playoff", "phase"]).adds.agg(["mean", lambda s: (s > 0).mean()]).round(3)
    t.columns = ["pickups a team-week", "share of team-weeks with a pickup"]
    print(t.to_string())
    rel = grid[grid.week >= grid.playoff_week_start - 1].assign(rel=lambda x: x.week - x.playoff_week_start)
    print("pickups a team-week by week from the first playoff week (0):")
    print(rel.groupby(["playoff", "rel"]).adds.mean().round(2).unstack().to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
