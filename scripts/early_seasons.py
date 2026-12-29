"""Weekly replay inputs for seasons before 2022, joined to the existing 2022-25 files.

Uses today's projection settings, which were fitted on 2021-25. Every projection still reads
only earlier games, but the settings themselves are not out of sample here.
"""

import argparse
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import championship_inputs as ci
import grade_kicker_zero as kick
import numpy as np
import pandas as pd

from streamer.backtest import walk_forward
from streamer.config import get_config
from streamer.data import nflverse
from streamer.features.build import build_dst_features
from streamer.roster import ros_backtest as rb
from streamer.roster.projections import _read_history


def dated(roster, root, year):
    """Undo hindsight in the rosters before 2016, which carry each player's final status all year.

    A player who later went on injured reserve is listed there from Week 1, even in weeks they
    played. Keep everyone active through their last game, then use the listed status.
    """
    if year >= 2016:
        return roster
    stats = pd.read_parquet(root / f"player_stats_{year}.parquet")
    seen = stats[stats.season_type.eq("REG")][["player_id", "week"]]
    snaps = pd.read_parquet(root / f"snap_counts_{year}.parquet")
    ids = roster.dropna(subset=["pfr_id", "gsis_id"]).drop_duplicates("pfr_id")
    snaps = snaps[snaps.game_type.eq("REG")]
    snaps = snaps.assign(player_id=snaps.pfr_player_id.map(ids.set_index("pfr_id").gsis_id))
    last = pd.concat([seen, snaps[["player_id", "week"]]]).groupby("player_id").week.max()
    return roster.assign(
        status=roster.status.where(~roster.week.le(roster.gsis_id.map(last)), "ACT")
    )


def finite(players):
    """A few backups without recent chances project to nothing. Count them as zero points."""
    return [
        p if np.isfinite(p.projection) else replace(p, projection=0.0, model_projection=0.0)
        for p in players
    ]


def week_rows(job):
    profile, year = job
    cfg = get_config(profile)
    history = _read_history(cfg, list(range(year - 2, year + 1)), year)
    roster = dated(rb.rosters(cfg, year), cfg.raw_dir, year)
    injuries = rb.injuries(cfg, year)
    return {
        (year, w): finite(
            rb.project(history, cfg, year, w, rb.statuses(roster, injuries, w), lines=True)
        )
        for w in range(1, 18)
    }


def units(profile, years):
    cfg = get_config(profile)
    root = cfg.raw_dir
    ci.YEARS = tuple(years)
    # Kicker models need earlier seasons to learn from; 2015 is the default first year.
    kick.YEARS = range(min(2015, min(years) - 4), max(years) + 1)
    teams, attempts = kick.read_history(root)
    proxy = kick.starters(teams, attempts)
    unknown = proxy.player_id.isna()
    proxy.loc[unknown, "player_id"] = "unknown-" + proxy.game_id + "-" + proxy.team
    games = nflverse.team_games(pd.read_parquet(root / "schedules.parquet"))
    span = range(min(years) - 2, max(years) + 1)
    pbp = nflverse.normalize_pbp(
        pd.concat(
            [
                pd.read_parquet(root / f"pbp_{y}.parquet")
                .filter(items=nflverse.PBP_COLUMNS)
                .assign(season=y)
                for y in span
            ],
            ignore_index=True,
        )
    )
    sel = json.loads((cfg.results_dir / "model_selection.json").read_text())["DST"]
    dst = walk_forward(
        build_dst_features(pbp, games[games.season <= max(years)], cfg),
        "DST",
        list(years),
        cfg,
        max_week=17,
        kind=sel["estimator"],
        alpha=sel.get("ridge_alpha"),
        two_stage=sel.get("two_stage", False),
    )
    k = ci.kickers(cfg, teams, attempts, proxy)
    return pd.concat(
        [dst[ci.COLUMNS].assign(zero_attempts=False), k[[*ci.COLUMNS, "zero_attempts"]]]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("existing", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--first", type=int, default=2016)
    parser.add_argument("--last", type=int, default=2021)
    a = parser.parse_args()
    a.output.mkdir()
    years = range(a.first, a.last + 1)
    jobs = [(p, y) for p in ("espn", "yahoo") for y in years]
    with ProcessPoolExecutor(4) as ex:
        extra = [ex.submit(units, p, years) for p in ("espn", "yahoo")]
        rows = dict(zip(jobs, ex.map(week_rows, jobs)))
        for profile, future in zip(("espn", "yahoo"), extra):
            old = pickle.loads((a.existing / f"{profile}-weekly.pkl").read_bytes())
            for y in years:
                old.update(rows[profile, y])
            (a.output / f"{profile}-weekly.pkl").write_bytes(pickle.dumps(old))
            known = pd.read_parquet(a.existing / f"{profile}-units.parquet")
            pd.concat([future.result(), known]).to_parquet(
                a.output / f"{profile}-units.parquet", index=False
            )


if __name__ == "__main__":
    main()
