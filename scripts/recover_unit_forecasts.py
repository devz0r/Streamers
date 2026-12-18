"""Recover 2026 Weeks 1–15 from the last revision before forecast freezing.

Run in a full checkout with the public schedule and 2026 play-by-play cache.
Only writes to a separate output directory. Week 15 is open and never scored.
"""
from __future__ import annotations

import argparse
import io
import subprocess
from dataclasses import replace
from pathlib import Path

import pandas as pd

from streamer import calibrate
from streamer import unit_forecasts as forecasts
from streamer.config import get_config
from streamer.data.nflverse import team_games
from streamer.teams import normalize_team_series

BASE = "fc43edd0fe70f45499d7086ceb164e8308c09239"
SEASON = 2026


def git(*args):
    return subprocess.check_output(["git", *args])


def recover(profile, calendar):
    """Use commit time as an upper bound on when the forecast existed."""
    path = f"results/{profile}/predictions.parquet"
    revisions = git("log", "--first-parent", "--reverse", "--format=%H %ct",
                    BASE, "--", path).decode().splitlines()
    frames = []
    for line in revisions:
        rev, stamp = line.split()
        frame = pd.read_parquet(io.BytesIO(git("show", f"{rev}:{path}")))
        frame["team"] = normalize_team_series(frame.team)
        frame["opponent"] = normalize_team_series(frame.opponent)
        recorded = pd.Timestamp(int(stamp), unit="s", tz="UTC")
        rows = forecasts.snapshot(frame, calendar, recorded, revision=rev)
        if not rows.empty:
            frames.append(rows)
    archive = pd.concat(frames, ignore_index=True)
    if archive.duplicated(forecasts.KEY + ["recorded"]).any():
        raise ValueError("Ambiguous commit timestamps")
    return archive


def rebuild(cfg, dest, games, plays):
    out = replace(cfg, root=dest)
    out.results_dir.mkdir(parents=True, exist_ok=True)
    out.reports_dir.mkdir(parents=True, exist_ok=True)
    calendar = forecasts.schedule(games)
    archive = recover(cfg.profile, calendar)
    picks, grades = [], []
    for week, cal in calendar.groupby("week"):
        selected = forecasts.select(archive, cal)
        if len(selected) != len(cal)*2 or selected.slate_expected_points.isna().any():
            raise ValueError(f"Week {week} lacks complete pregame coverage")
        picks.append(selected)
        if week == 15:
            continue
        actuals = forecasts.outcomes(games[games.week == week], plays, cfg)
        scores = {}
        for pos, predictions in selected.groupby("position"):
            scores[pos], merged = calibrate.score_week(predictions, actuals[pos], pos, cfg)
            if len(merged) != len(cal) or merged.model_rank.isna().any():
                raise ValueError(f"Incomplete grade for {week} {pos}")
            grades.append(merged)
        # Preserve contemporaneous ledger and adjustment text, without re-fitting.
        filename = f"week_{week}_review.md"
        (out.reports_dir / filename).write_bytes(git("show", f"{BASE}:reports/{cfg.profile}/{filename}"))
        review = calibrate.UpdateResult(SEASON, week, scores, {}, pd.concat(grades), pd.DataFrame(),
                                        scored_from_stored=False)
        calibrate.write_week_review(review, out, recovered=True)
    selected = pd.concat(picks, ignore_index=True)
    history = pd.concat(grades, ignore_index=True)
    if len(history) != 832 or len(selected) != 896:
        raise ValueError("Unexpected schedule count")
    history["scored_at"] = pd.Timestamp.now(tz="UTC").isoformat()
    history = history.reindex(columns=calibrate.HISTORY_COLUMNS)
    archive.to_parquet(forecasts.forecast_path(out), index=False)
    selected.to_parquet(calibrate.predictions_path(out), index=False)
    history.to_parquet(calibrate.history_path(out), index=False)
    print(cfg.profile, "eligible snapshots", len(archive), "selected", len(selected),
          "graded", len(history), "kicker status", history.starter_status.value_counts().to_dict())
    print(history.groupby("position").abs_error.mean().round(6).to_dict())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        parser.error("Full Git history required")
    if args.output.resolve() == get_config().root.resolve():
        parser.error("Use a separate directory to avoid overwriting live records")
    schedule = pd.read_parquet(get_config().raw_dir / "schedules.parquet")
    games = team_games(schedule.query("season == 2026 and game_type == 'REG' and week <= 15"))
    plays = forecasts.public_plays(get_config(), SEASON)
    for profile in ("espn", "yahoo"):
        rebuild(get_config(profile), args.output.resolve(), games, plays)
