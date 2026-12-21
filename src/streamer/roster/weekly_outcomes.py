"""Verified weekly skill scoring shared by replay and live grading."""

import numpy as np
import pandas as pd

from ..scoring import STAT_COLUMNS, rescore
from ..teams import normalize_team

POSITIONS = ("QB", "RB", "WR", "TE")
KEY = ["team", "week", "player"]


def observations(cfg, year, games):
    def read(name):
        data = pd.read_parquet(cfg.raw_dir / f"{name}_{year}.parquet")
        data["team"] = data.team.map(normalize_team)
        return data

    stats = read("player_stats")
    stats = stats[stats.game_id.isin(games.game_id) & stats.position.isin(POSITIONS)].copy()
    stats["score"] = rescore(
        stats, cfg._profile.get("offense_scoring"), "fantasy_points_ppr", STAT_COLUMNS
    )
    stats["work"] = stats.carries + np.where(stats.position == "QB", stats.attempts, stats.targets)
    stats = stats.rename(columns={"player_id": "player"})
    snaps = read("snap_counts")
    snaps = snaps[snaps.game_id.isin(games.game_id)].rename(columns={"pfr_player_id": "pfr_id"})
    # Require game-level evidence from both feeds before interpreting a missing line.
    for feed, column in [(stats, "work"), (snaps, "offense_snaps")]:
        totals = feed.groupby(["game_id", "team"])[column].sum()
        if (
            set(totals.index) != set(zip(games.game_id, games.team))
            or totals.min() <= 0
            or feed[column].isna().any()
        ):
            raise ValueError(f"Incomplete {year} {column} feed")
    if not np.isfinite(stats.score).all() or stats.duplicated(KEY).any():
        raise ValueError("Ambiguous stats")
    roster = read("rosters_weekly").rename(columns={"gsis_id": "player"})
    roster = roster[roster.player.notna() & roster.week.isin(games.week)]
    roster = roster[~roster.duplicated(KEY, keep=False)].copy()
    roster.loc[roster.duplicated(["week", "team", "pfr_id"], keep=False), "pfr_id"] = None
    joined = roster[KEY + ["pfr_id", "position", "status"]].merge(
        snaps.loc[snaps.pfr_id.notna(), ["team", "week", "pfr_id", "offense_snaps"]],
        on=["team", "week", "pfr_id"],
        how="left",
        validate="m:1",
    )
    joined = joined.rename(columns={"position": "roster_pos", "status": "listing"})
    d = stats[KEY + ["score", "work", "position"]].merge(
        joined, on=KEY, how="outer", validate="1:1"
    )
    d["position"] = d.position.fillna(d.roster_pos)
    d["source"] = np.select(
        [d.score.notna(), d.offense_snaps.notna(), d.listing.eq("INA").fillna(False)],
        ["stats", "snap_zero", "inactive"],
        default="unknown",
    )
    d.loc[d.source.isin(["snap_zero", "inactive"]), ["score", "work"]] = 0.0
    return d.merge(games, on=["team", "week"], validate="m:1")
