"""Build the two scoring profiles' replay inputs from local public NFL caches."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

import grade_kicker_zero as kick
from grade_league_odds import weekly_projections
from streamer.backtest import walk_forward
from streamer.config import get_config
from streamer.data import nflverse
from streamer.features.build import build_dst_features

YEARS = (2022, 2023, 2024, 2025)
COLUMNS = kick.KEY + ["position", "opponent", "expected_points", "floor", "ceiling", "fantasy_points"]


def kickers(cfg, teams, attempts, proxy):
    """Use the pre-week proxy for accuracy, then score the whole team's slot."""
    pool, slots = kick.examples(teams, attempts, proxy, cfg)
    pool = pool.loc[~pool.zero]
    out = []
    for (year, week), rows in slots.groupby(["season", "week"]):
        if year not in YEARS or week > 17:
            continue
        past = pool[kick.week_start(pool) < year * 100 + week]
        train = past[past.season >= year - 5]
        features = list(kick.KickerModel.FEATURES)
        factors = kick.multipliers_for(train, features, "fantasy_points", "K", year, week, cfg)
        model = kick.KickerModel.fit(train, cfg, current_season=year, multipliers=factors, compute_weights=False)
        projected = model.predict(rows[kick.KEY + features], past).frame
        projected["fantasy_points"] = rows.fantasy_points.to_numpy()
        projected["zero_attempts"] = rows.zero.to_numpy()
        out.append(projected)
    return pd.concat(out, ignore_index=True).merge(
        teams[kick.KEY + ["opponent"]], on=kick.KEY, validate="1:1").assign(position="K")


def units(folder):
    root = get_config().raw_dir
    teams, attempts = kick.read_history(root)
    proxy = kick.starters(teams, attempts)
    # A prior kicker may have moved. Each unknown gets league-prior accuracy,
    # never the identity of the kicker who actually came on that week.
    unknown = proxy.player_id.isna()
    print("unresolved K", sum(unknown & proxy.season.isin(YEARS) & proxy.week.le(17)), flush=True)
    proxy.loc[unknown, "player_id"] = "unknown-" + proxy.game_id + "-" + proxy.team
    games = nflverse.team_games(pd.read_parquet(root / "schedules.parquet"))
    # No current-season rows. The backtest refits for each decision week.
    pbp = nflverse.normalize_pbp(pd.concat([
        pd.read_parquet(root / f"pbp_{y}.parquet").filter(items=nflverse.PBP_COLUMNS).assign(season=y)
        for y in range(2021, 2026)], ignore_index=True))
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        sel = json.loads((cfg.results_dir / "model_selection.json").read_text())["DST"]
        dst = walk_forward(build_dst_features(pbp, games[games.season <= 2025], cfg), "DST",
                           list(YEARS), cfg, max_week=17, kind=sel["estimator"],
                           alpha=sel.get("ridge_alpha"), two_stage=sel.get("two_stage", False))
        k = kickers(cfg, teams, attempts, proxy)
        out = pd.concat([dst[COLUMNS].assign(zero_attempts=False), k[COLUMNS + ["zero_attempts"]]])
        print(profile, len(dst), len(k), int(k.zero_attempts.sum()), flush=True)
        out.to_parquet(folder / f"{profile}-units.parquet", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("input", choices=["espn", "yahoo", "units"])
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    if args.input == "units":
        units(args.folder)
    else:
        path = args.folder / f"{args.input}-weekly.pkl"
        if path.exists():
            parser.error("Use a fresh folder to rebuild weekly inputs")
        cfg = get_config(args.input)
        weekly_projections(cfg, str(path))
