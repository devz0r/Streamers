"""Replay paired drafts from trusted local caches made by championship_inputs.py."""
from __future__ import annotations

import argparse
import logging
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

from streamer.config import get_config
from streamer.data import nflverse
from streamer.roster import championship_replay as cr
from streamer.roster import league_replay as lr
from streamer.roster import ros_backtest as rb
from streamer.roster.projections import _read_history

YEARS = range(2022, 2026)
DRAFTS = range(601, 609)
WEEKS = range(1, 18)


def inputs(folder, profile, year):
    cfg = get_config(profile)
    schedule = pd.read_parquet(cfg.raw_dir / "schedules.parquet")
    games = nflverse.team_games(schedule)
    slate = games[(games.season == year) & games.week.isin(WEEKS) & games.game_type.eq("REG")]
    if len(slate) != (510 if year == 2022 else 512) or slate.team_score.isna().any():
        raise ValueError("Incomplete NFL schedule")
    history = _read_history(cfg, list(range(min(2021, year), year + 1)), year)
    actual = history[history.season == year]
    if not np.isfinite(actual.fantasy_points_ppr).all():
        raise ValueError("Invalid player scores")
    seen = set(zip(actual.week, actual.team))
    keys = set(zip(slate.week, slate.team))
    if keys - seen:
        raise ValueError("Missing team skill results")
    points = lr.points_by_week(history, year)
    unit = pd.read_parquet(folder / f"{profile}-units.parquet").query("season == @year")
    for pos in lr.UNIT_SLOTS:
        frame = unit[unit.position == pos]
        if pos == "K" and (frame.zero_attempts.isna().any()
                           or frame.loc[frame.zero_attempts, "fantasy_points"].ne(0).any()):
            raise ValueError("Unverified no-attempt game")
        if (len(frame) != len(keys) or set(zip(frame.week, frame.team)) != keys
                or not np.isfinite(frame[["fantasy_points", "expected_points", "floor", "ceiling"]]).all().all()):
            raise ValueError(f"Incomplete {pos} results")
    units, actuals = lr.unit_rows(unit.assign(baseline_points=unit.expected_points), year)
    points.update(actuals)
    weekly = pickle.loads((folder / f"{profile}-weekly.pkl").read_bytes())
    rows = {w: weekly[year, w] for w in WEEKS}
    if any(not ps or any(p.actual_points is not None or p.locked or p.projection is None
                         or not np.isfinite(p.projection) for p in ps) for ps in rows.values()):
        raise ValueError("Missing or postgame player features")
    return SimpleNamespace(cfg=cfg, year=year, rows=rows, history=history, points=points, games=games,
                           units=units, bye=rb.byes(schedule, year, list(WEEKS)))


def coverage(data):
    """Audit participation before interpreting simulated championships."""
    available = {(w, p.player_id) for w, rows in data.rows.items() for p in rows}
    scores = lr.points_by_week(data.history[data.history.week.isin(WEEKS)], data.year)
    high = {k for k, v in scores.items() if v >= 15}
    points = sum(v for k, v in scores.items() if k in available)
    return dict(profile=data.cfg.profile, season=data.year, projected=len(available),
                matched=len(available & scores.keys()), actual=len(scores),
                high_matched=len(available & high), high=len(high),
                percent_points=round(100 * points / sum(scores.values()), 2))


def run(task):
    folder, profile, year, start, stop = task
    logging.disable(logging.WARNING)
    data = inputs(folder, profile, year)
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for i in range(start, stop):
            seed = year * 1000 + i
            path = folder / f"draft-{profile}-{seed}.csv"
            if path.exists():
                continue
            result = cr.replay(data, seed, i % lr.FORMATS[profile].n_teams)
            pd.DataFrame(result).to_csv(path.with_suffix(".tmp"), index=False)
            path.with_suffix(".tmp").replace(path)
            print(profile, year, i, "complete", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--coverage", action="store_true", help="Audit inputs without simulating")
    parser.add_argument("--resume", action="store_true",
                        help="Reuse completed drafts only with unchanged inputs, source and configuration")
    args = parser.parse_args()
    if args.coverage:
        rows = [coverage(inputs(args.folder, p, y)) for p in lr.FORMATS for y in YEARS]
        print(pd.DataFrame(rows).to_csv(index=False), end="")
        raise SystemExit(0)
    if not args.resume and any(args.folder.glob("draft-*.csv")):
        parser.error("Use a fresh folder or --resume with identical inputs")
    jobs = [(args.folder, p, y, i, i + 2) for i in DRAFTS[::2] for p in lr.FORMATS for y in YEARS]
    with ProcessPoolExecutor(args.workers) as executor:
        list(executor.map(run, jobs))
