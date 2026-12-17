"""Season-forward replay of separate downside and upside adjustments."""

from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.config import get_config
from streamer.roster import disagreement as spread, league_replay as lr, lineup, outcome
from streamer.roster import projections as pj, ros_backtest as rb
from streamer.roster import tails
from streamer.teams import normalize_team

if __package__:
    from . import grade_disagreement as replay
    from .fit_outcome_model import _standardised_shape
    from .grade_league_odds import weekly_projections
else:
    import grade_disagreement as replay
    from fit_outcome_model import _standardised_shape
    from grade_league_odds import weekly_projections

WEEKS = range(5, 18)
YEARS = range(2021, 2026)


def seed_projections(cfg, path):
    """Initial calibration year. Use only a trusted local cache."""
    if path.exists():
        return pickle.loads(path.read_bytes())
    history = pj._read_history(cfg, [2019, 2020, 2021], 2021)
    if set(history.season) != {2019, 2020, 2021}:
        raise ValueError("Incomplete seed history")
    roster, injuries = rb.rosters(cfg, 2021), rb.injuries(cfg, 2021)
    result = {}
    for week in WEEKS:
        status = rb.statuses(roster, injuries, week)
        result[2021, week] = rb.project(history, cfg, 2021, week, status, lines=True)
        print("seed", week, flush=True)
    path.write_bytes(pickle.dumps(result))
    return result


def fit_shapes(history, year, cfg):
    """Match fit_outcome_model's base residual curves without test seasons."""
    conf = cfg.raw["roster"]
    past = history.loc[history.season.lt(year)].sort_values(["player_id", "season", "week"])
    feats = pj._trailing_features(past, int(conf["trailing_games"]), int(conf.get("long_games", 17)),
                                  float(conf.get("volume_halflife_games", 2.5)))
    mean, eff = pj.position_rates(past)
    feats["proj"] = pj._blend(feats, feats.position.map(mean), feats.position.map(eff), conf)
    feats = feats.dropna(subset=["proj"]).copy()
    feats["level"] = np.digitize(feats.proj, pj.SD_BUCKETS[1:-1])
    feats["resid"] = feats.fantasy_points_ppr - feats.proj
    feats["z"] = feats.resid / feats.groupby(["position", "level"]).resid.transform("std")

    def curve(g):
        fit = _standardised_shape(g.z.dropna().to_numpy())
        return np.interp(spread.PROBS, fit["p"], fit["z"])

    shapes = {(p, None): curve(g) for p, g in feats.groupby("position")}
    for (p, level), g in feats.groupby(["position", "level"]):
        if len(g) >= 300:
            shapes[p, level] = curve(g)
    return shapes


def historical_frame(weekly, schedules, hist, year):
    schedule = schedules.loc[(schedules.season == year) & (schedules.game_type == "REG")
                             & schedules.week.isin(WEEKS)]
    if schedule.result.isna().any() or set(schedule.week) != set(WEEKS):
        raise ValueError("Unfinished or missing regular-season game")
    opponents = {}
    for g in schedule.itertuples():
        a, b = normalize_team(g.home_team), normalize_team(g.away_team)
        opponents[g.week, a], opponents[g.week, b] = b, a
    stats = hist.loc[hist.season.eq(year) & hist.week.isin(WEEKS)]
    if set(opponents) - set(zip(stats.week, stats.team)):
        raise ValueError("Missing team stats")
    if stats.duplicated(["week", "player_id"]).any() or stats.fantasy_points_ppr.isna().any():
        raise ValueError("Ambiguous scoring history")
    points = {(p.week, p.player_id): p.fantasy_points_ppr for p in stats.itertuples()}
    rows = []
    for w in WEEKS:
        for p in weekly[year, w]:
            team = normalize_team(p.team)
            if (p.status or (p.projection or 0.) < 3 or p.position not in pj.SKILL
                    or (w, team) not in opponents):
                continue
            if not p.projection_sd or not np.isfinite(p.projection_sd):
                raise ValueError("Missing player spread")
            key = w, p.player_id
            rows.append(dict(season=year, week=w, nfl_id=p.player_id, position=p.position, team=team,
                             opponent=opponents[w, team], mean_points=p.projection, sd=p.projection_sd,
                             actual=points.get(key, 0.), no_stat=key not in points, checkpoint="sunday"))
    frame = pd.DataFrame(rows)
    if frame.duplicated(["week", "nfl_id"]).any():
        raise ValueError("Duplicate forecasts")
    return frame.sort_values(["week", "nfl_id"]).reset_index(drop=True)


def reference(frame, shapes):
    result = []
    for r in frame.itertuples():
        key = r.position, outcome.level(r.mean_points)
        z = shapes.get(key, shapes[r.position, None])
        result.append(np.maximum(0., r.mean_points + z * r.sd))
    return np.asarray(result)


def grade_players(frame, curves):
    scored = frame[["season", "week", "position", "no_stat", "mean_points", "actual"]].copy()
    for key, q in curves.items():
        for metric, values in tails.losses(q, frame.actual.to_numpy()).items():
            scored[key + "_" + metric] = values
    return scored


def grade_matchups(frame, curves, fmt, sims, seed):
    parts = []
    year = frame.season.iloc[0]
    for week, pool in frame.groupby("week"):
        q = {arm: grid[pool.index] for arm, grid in curves.items()}
        results = replay.matchup_results(pool, q, fmt, sims=sims, seed=seed)
        parts.append(results.assign(season=year))
    return pd.concat(parts, ignore_index=True)


def run(profile, directory, weekly_path, seed_path):
    cfg = get_config(profile)
    lineup.use_profile(cfg)
    fmt = lr.FORMATS[profile]
    weekly = weekly_projections(cfg, str(weekly_path))
    weekly.update(seed_projections(cfg, seed_path))
    history = pj._read_history(cfg, list(range(2019, 2026)), 2025)
    if set(history.season) != set(range(2019, 2026)):
        raise ValueError("Missing public history")
    schedules = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    results, matchups, fits = [], [], []
    model = tails.Calibration()
    for year in [*YEARS, 2026]:
        if year < 2026:
            frame = historical_frame(weekly, schedules, history, year)
            q = reference(frame, fit_shapes(history, year, cfg))
            sample = frame.index
        else:
            archived = replay.archive(cfg)
            frame = archived.loc[archived.week.ge(6)].reset_index(drop=True)
            frame["no_stat"] = frame.label.ne("stat")
            q = spread.reference(frame)
            sample = frame.index[frame.checkpoint.eq("kickoff")]
        if year > 2021:
            for pos in sorted(model.count):
                lo, hi = model.pair(pos, False)
                fits.append(dict(season=year, position=pos, n=model.count[pos],
                                 shared=model.pair(pos, True)[0], lower=lo, upper=hi))
            curves = model.forecast(frame.position.to_numpy(), q)
            selected = {k: v[sample] for k, v in curves.items()}
            results.append(grade_players(frame.loc[sample], selected))
            contests = frame.loc[frame.checkpoint.eq("sunday")]
            matchups.append(grade_matchups(contests, curves, fmt, 16384, 2000))
            if year == 2026:
                large = grade_matchups(contests, curves, fmt, 65536, 9000)
                large.to_parquet(directory / "large.parquet", index=False)
        if year < 2026:
            for pos, g in frame.groupby("position"):
                model.update(pos, q[g.index], g.actual.to_numpy())
        print(profile, year, len(sample), "complete", flush=True)
    pd.concat(results).to_parquet(directory / "players.parquet", index=False)
    pd.concat(matchups).to_parquet(directory / "matches.parquet", index=False)
    pd.DataFrame(fits).to_csv(directory / "fits.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("output", type=Path)
    parser.add_argument("weekly", type=Path, help="Trusted 2022–2025 weekly projection cache")
    parser.add_argument("seed_cache", type=Path, help="Trusted 2021 weekly projection cache")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    run(args.profile, args.output, args.weekly, args.seed_cache)
