"""Audit weekly skill forecasts using only public replay inputs and deadline-safe derived logs."""
from __future__ import annotations

import argparse
from pathlib import Path
import pickle

import numpy as np
import pandas as pd

from streamer.config import get_config
from streamer.roster import deadlines
from streamer.scoring import STAT_COLUMNS, rescore
from streamer.teams import normalize_team

POSITIONS = ("QB", "RB", "WR", "TE")
YEARS = range(2022, 2027)
KEY = ["team", "week", "player"]
GAME = ["team", "game"]
ROLE = ["team", "player", "position"]
OUT = {"OUT", "O", "IR", "IR-R", "INJURY_RESERVE"}
EXCLUDED = "00-0033897"


def calendar(root, year):
    d = pd.read_parquet(root / "schedules.parquet")
    end = 14 if year == 2026 else 17
    d = d[(d.season == year) & (d.game_type == "REG") & d.week.between(1, end)]
    if len(d) != (208 if year == 2026 else 255 if year == 2022 else 256) or d[["home_score", "away_score"]].isna().any().any():
        raise ValueError("Incomplete schedule")
    teams = pd.concat([d[["week", "game_id"]].assign(team=d[side].map(normalize_team))
                       for side in ("away_team", "home_team")]).sort_values("week")
    if teams.duplicated(["team", "week"]).any():
        raise ValueError("Ambiguous schedule")
    teams["game"] = teams.groupby("team").cumcount() + 1
    return teams


def observations(cfg, year, games):
    def read(name):
        data = pd.read_parquet(cfg.raw_dir / f"{name}_{year}.parquet")
        data["team"] = data.team.map(normalize_team)
        return data

    stats = read("player_stats")
    stats = stats[stats.game_id.isin(games.game_id) & stats.position.isin(POSITIONS)].copy()
    stats["score"] = rescore(stats, cfg._profile.get("offense_scoring"), "fantasy_points_ppr", STAT_COLUMNS)
    stats["work"] = stats.carries + np.where(stats.position == "QB", stats.attempts, stats.targets)
    stats = stats.rename(columns={"player_id": "player"})
    snaps = read("snap_counts")
    snaps = snaps[snaps.game_id.isin(games.game_id)].rename(columns={"pfr_player_id": "pfr_id"})
    # Require game-level evidence from both feeds before interpreting a missing line.
    for feed, column in [(stats, "work"), (snaps, "offense_snaps")]:
        totals = feed.groupby(["game_id", "team"])[column].sum()
        if (set(totals.index) != set(zip(games.game_id, games.team)) or totals.min() <= 0
                or feed[column].isna().any()):
            raise ValueError(f"Incomplete {year} {column} feed")
    if not np.isfinite(stats.score).all() or stats.duplicated(KEY).any():
        raise ValueError("Ambiguous stats")
    roster = read("rosters_weekly").rename(columns={"gsis_id": "player"})
    roster = roster[roster.player.notna() & roster.week.isin(games.week)]
    roster = roster[~roster.duplicated(KEY, keep=False)].copy()
    roster.loc[roster.duplicated(["week", "team", "pfr_id"], keep=False), "pfr_id"] = None
    joined = roster[KEY + ["pfr_id", "position", "status"]].merge(
        snaps.loc[snaps.pfr_id.notna(), ["team", "week", "pfr_id", "offense_snaps"]],
        on=["team", "week", "pfr_id"], how="left", validate="m:1")
    joined = joined.rename(columns={"position": "roster_pos", "status": "listing"})
    d = stats[KEY + ["score", "work", "position"]].merge(joined, on=KEY, how="outer", validate="1:1")
    d["position"] = d.position.fillna(d.roster_pos)
    d["source"] = np.select([d.score.notna(), d.offense_snaps.notna(), d.listing.eq("INA").fillna(False)],
                            ["stats", "snap_zero", "inactive"], default="unknown")
    d.loc[d.source.isin(["snap_zero", "inactive"]), ["score", "work"]] = 0.
    return d.merge(games, on=["team", "week"], validate="m:1")


def forecasts(cfg, weekly, year):
    if year == 2026:
        data = deadlines.read(cfg.results_dir / "skill_log.parquet", cfg)
        data = data[(data.season == year) & data.week.between(3, 14) & data.position.isin(POSITIONS)]
        data = data.dropna(subset=["nfl_id"]).sort_values("logged_at").drop_duplicates(["week", "nfl_id"], keep="last")
        d = data.rename(columns={"nfl_id": "player", "blended_projection": "forecast"})
        d = d[KEY + ["position", "status", "forecast"]].copy()
    else:
        d = pd.DataFrame([dict(week=w, team=p.team, player=p.player_id, position=p.position,
                               status=p.status, forecast=p.projection)
                          for w in range(1, 18) for p in weekly[year, w] if p.position in POSITIONS])
    d["team"] = d.team.map(normalize_team)
    if d.duplicated(["player", "week"]).any() or not np.isfinite(d.forecast).all():
        raise ValueError("Invalid forecasts")
    return d


def features(forecast, obs, games):
    """Use prior games only. Join target outcomes after defining every cohort."""
    f = forecast.merge(games, on=["team", "week"], validate="m:1")
    hist = obs[(obs.offense_snaps > 0) & obs.position.isin(POSITIONS)].sort_values("game").copy()
    groups = hist.groupby(ROLE)
    for col in ["work", "score"]:
        hist["prior_" + col] = groups[col].transform(lambda x: x.shift().rolling(3).mean())
    hist["game"] += 1
    h = hist.rename(columns={"work": "last_work", "score": "last_score"})
    f = f.merge(h[ROLE + ["game", "last_work", "last_score", "prior_work", "prior_score"]],
                on=ROLE + ["game"], how="left", validate="1:1")
    f["breakout"] = (f.last_score >= 20) & (f.prior_score < 8)
    diff = f.last_work - f.prior_work
    threshold = np.where(f.position == "QB", 8, 4)
    f["rise"] = diff >= threshold
    f["fall"] = diff <= -threshold
    f["late"] = f.week >= 13
    f["late_rise"] = f.late & f.rise
    f["early_rise"] = ~f.late & f.rise

    # Sum only previously observed chances for the same franchise and position.
    prev = pd.concat([obs[ROLE + ["game", "work"]].assign(game=obs.game + lag)
                      for lag in (1, 2, 3)], ignore_index=True)
    totals = prev.groupby(ROLE + ["game"]).work.sum().rename("recent").reset_index()
    f = f.merge(totals, on=ROLE + ["game"], how="left", validate="1:1")
    f["absent"] = (f.status.isin(OUT) & (f.game > 3)
                   & (f.recent >= 3 * f.position.map({"QB": 20, "RB": 8, "WR": 4, "TE": 4})))
    unit = GAME + ["position"]
    f = f.sort_values(["forecast", "player"], ascending=[False, True])
    available = ~f.status.isin(OUT)
    lead = f[available].groupby(unit).head(1).index
    f["injury"] = f.index.isin(lead) & f.groupby(unit).absent.transform("any")
    f = f[(f.player != EXCLUDED) & (f.forecast >= np.where(f.position == "QB", 12, 5))]
    return f.merge(obs[KEY + ["source", "score", "offense_snaps"]], on=KEY, how="left",
                   validate="1:1").fillna({"source": "unknown"})


def build(folder):
    rows = []
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        # Only use local inputs produced by championship_inputs.py.
        weekly = pickle.loads((folder / f"{profile}-weekly.pkl").read_bytes())
        for year in YEARS:
            games = calendar(cfg.raw_dir, year)
            obs = observations(cfg, year, games)
            f = features(forecasts(cfg, weekly, year), obs, games)
            rows.append(f.assign(profile=profile, year=year))
    return pd.concat(rows, ignore_index=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.folder).to_parquet(args.output, index=False)
