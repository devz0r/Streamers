"""Paired weekly projection and start/sit replay using public historical inputs."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.config import get_config
from streamer.roster import league_replay as lr, lineup, ros_backtest, situational_usage as su
from streamer.roster.players import normalize_name
from streamer.scoring import STAT_COLUMNS, rescore
from streamer.teams import normalize_team

YEARS = (2022, 2023, 2024, 2025)
POLICIES = ("base", *su.FEATURES)


def schedule(schedules, year):
    games = schedules.loc[schedules.season.eq(year) & schedules.game_type.eq("REG")]
    times = pd.to_datetime(games.gameday + " " + games.gametime).dt.tz_localize("America/New_York")
    lines, weeks = {}, defaultdict(list)
    for game, time in zip(games.itertuples(), times):
        for team, sign in ((game.home_team, 1), (game.away_team, -1)):
            team = normalize_team(team)
            lines[team, game.week] = (time, sign * game.spread_line)
            weeks[team].append(game.week)
    return lines, weeks


def labels(stats, snaps, scoring):
    """Keep stat rows and verified offensive appearances, never fill general gaps."""
    stats = stats.loc[stats.season_type.eq("REG")].copy()
    stats["points"] = rescore(stats, scoring, "fantasy_points_ppr", STAT_COLUMNS)
    scores = {(normalize_team(r.team), r.week, r.player_id): r.points for r in stats.itertuples()}
    seen = {(r.week, r.player_id) for r in stats.itertuples()}
    snapped = Counter()
    for r in snaps.loc[snaps.game_type.eq("REG") & snaps.offense_snaps.gt(0)].itertuples():
        snapped[normalize_team(r.team), r.week, normalize_name(r.player)] += 1
    # A stat under another ID with the same name is not a verified zero.
    for r in stats.itertuples():
        snapped.pop((normalize_team(r.team), r.week, normalize_name(r.player_display_name)), None)
    return scores, seen, snapped, stats


def season_rows(cfg, year, weekly, schedules):
    def read(source, **kwargs):
        return pd.read_parquet(cfg.raw_dir / f"{source}_{year}.parquet", **kwargs)

    stats = read("player_stats")
    scores, seen, snapped, scored = labels(stats, read("snap_counts"), cfg._profile.get("offense_scoring"))
    pbp = su.games(read("pbp", columns=su.PBP))
    lines, weeks = schedule(schedules, year)
    if not set(lines).issubset(pbp):
        raise ValueError(f"Incomplete public play-by-play for {year}")
    reports = read("injuries")
    reports = reports.loc[reports.game_type.eq("REG")].copy()
    reports["team"] = reports.team.map(normalize_team)
    absent = {(team, w): su.outs(g, lines[team, w][0])
              for (team, w), g in reports.groupby(["team", "week"]) if (team, w) in lines}
    rows = []
    for w in range(5, 18):
        groups = defaultdict(list)
        names = Counter()
        for p in weekly[year, w]:
            team = normalize_team(p.team)
            if p.position in su.POSITIONS and (team, w) in lines:
                groups[team, p.position].append(p)
                names[team, normalize_name(p.name)] += 1
        for (team, position), group in groups.items():
            missing = absent.get((team, w), set())
            inputs = su.features(pbp, team, w, weeks[team], {p.player_id for p in group},
                                 missing, lines[team, w][1])
            for p in group:
                pid = p.player_id
                if p.status or pid in missing or not (p.projection and p.projection >= 3):
                    continue
                name = normalize_name(p.name)
                verified = ((w, pid) not in seen and bool(name) and names[team, name] == 1
                            and snapped[team, w, name] == 1)
                actual = 0. if verified else scores.get((team, w, pid), np.nan)
                rows.append(dict(season=year, week=w, player=pid, position=position, base=p.projection,
                                 actual=actual, verified=verified, **inputs[pid]))
    return pd.DataFrame(rows), lr.points_by_week(scored.assign(fantasy_points_ppr=scored.points), year)


def forecasts(frame):
    if frame.duplicated(["season", "week", "player"]).any():
        raise ValueError("Duplicate player-week")
    parts = []
    for (_, year), test in frame.groupby(["position", "season"]):
        train = frame.loc[frame.season.ne(year) & frame.position.eq(test.position.iloc[0])
                          & frame.actual.notna()]
        if train.empty:
            raise ValueError("Empty fold")
        pred = su.predict(train, test.drop(columns="actual"))
        parts.append(test.join(pred.drop(columns="base")))
    return pd.concat(parts).sort_index()


def replay(cfg, fmt, year, weekly, points, schedules, predictions):
    """Measure each alternative one lineup at a time against the unchanged opponent."""
    forecasts = {(r.week, r.player): r for r in predictions.itertuples()}
    byes = ros_backtest.byes(schedules, year, list(range(1, 18)))
    totals = {key: Counter() for key in POLICIES}

    def score(w, players):
        return round(sum(points.get((w, p.player_id), 0.) for p in players), 6)

    def choose(week, roster, opponent):
        base = lr.best_lineup(roster, fmt.slot_counts)
        if week < 5:
            return base
        vs = score(week, opponent)
        for policy in POLICIES:
            team = []
            for p in roster:
                row = forecasts.get((week, p.player_id))
                team.append(replace(p, projection=getattr(row, policy)) if row else p)
            starters = lr.best_lineup(team, fmt.slot_counts)
            got = score(week, starters)
            changed = {p.player_id for p in starters} != {p.player_id for p in base}
            totals[policy].update(n=1, changed=int(changed), points=got,
                                  wins=float(got > vs) + .5 * (got == vs))
        return base

    for i in range(8):
        lr.play(year, year * 1000 + i, {w: weekly[year, w] for w in range(1, 18)},
                points, byes, cfg, fmt=fmt, checkpoints=(), win_sims=10,
                chooser={t: choose for t in range(fmt.n_teams)})
    return [dict(season=year, policy=k, **v) for k, v in totals.items()]


def main():
    from grade_league_odds import weekly_projections

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=lr.FORMATS)
    parser.add_argument("weekly", help="Trusted local projection pickle, built if missing")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    cfg = get_config(args.profile)
    lineup.use_profile(cfg)
    weekly = weekly_projections(cfg, args.weekly)
    schedules = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    frames, points = {}, {}
    for year in YEARS:
        frames[year], points[year] = season_rows(cfg, year, weekly, schedules)
        print(year, len(frames[year]), "eligible", flush=True)
    frame = pd.concat(frames.values(), ignore_index=True)
    predicted = forecasts(frame)
    args.out.mkdir(parents=True, exist_ok=True)
    predicted.to_parquet(args.out / "predictions.parquet", index=False)
    rows = []
    for year in YEARS:
        rows.extend(replay(cfg, lr.FORMATS[args.profile], year, weekly, points[year], schedules,
                           predicted.loc[predicted.season.eq(year)]))
        print(year, "lineups replayed", flush=True)
    pd.DataFrame(rows).to_csv(args.out / "lineups.csv", index=False)


if __name__ == "__main__":
    main()
