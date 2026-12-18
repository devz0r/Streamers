"""Time-stamped D/ST and kicker forecasts, independent of the live page.

Points use the last eligible forecast for each team-game. Ordering uses one
complete run before the first kickoff. Recheck the current schedule on read.
"""
from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pandas as pd

from .roster.locked import kickoff_utc

GAME = ["season", "week", "team", "opponent", "game_id"]
KEY = [*GAME, "position"]
FIELDS = ["player_id", "player_name", "display_name", "expected_points", "floor",
          "ceiling", "p_top12", "rank", "baseline_points", "rationale", "two_week_hold"]
SLATE_FIELDS = ["expected_points", "baseline_points", "player_id", "player_name",
                "rank", "recorded", "source", "revision"]


def schedule(games):
    """Keep unknown deadlines present so they disqualify a full-slate comparison."""
    g = games.loc[games.game_type.eq("REG")] if "game_type" in games else games
    out = g[GAME].copy()
    out["kickoff"] = pd.to_datetime([
        kickoff_utc(getattr(r, "gameday", None), getattr(r, "gametime", None))
        for r in g.itertuples()
    ], utc=True)
    out["finished"] = g.team_score.notna()
    if "opp_score" in g:
        out["finished"] |= g.opp_score.notna()
    ambiguous = out.duplicated(["season", "week", "team"], keep=False)
    out.loc[ambiguous, "kickoff"] = pd.NaT
    return out.drop_duplicates(GAME)


def snapshot(frame, calendar, now, revision=None):
    """Only Git recovery may join unkeyed historical rows to completed games."""
    if frame.empty:
        return pd.DataFrame()
    keys = GAME if revision is None else GAME[:-1]
    new = frame.reindex(columns=keys + ["position", *FIELDS]).merge(
        calendar.dropna(subset=GAME + ["kickoff"]), on=keys, validate="m:1")
    new = new[(new.kickoff > now) & (new.position.isin(["DST", "K"]))
              & np.isfinite(new.expected_points) & ~new.duplicated(KEY, keep=False)]
    if revision is None:
        new = new[~new.finished]
    return new.drop(columns="finished").assign(
        recorded=now, source="git" if revision else "live", revision=revision or "")


def select(archive, calendar, now=None):
    """Select one week. A rescheduled game must pass both time cutoffs."""
    if archive.empty or calendar.empty:
        return pd.DataFrame()
    now = now or datetime.now(UTC)
    week = archive.merge(calendar[GAME + ["kickoff"]].rename(columns={"kickoff": "current_kickoff"}),
                         on=GAME, validate="m:1")
    week = week[(week.recorded <= now) & (week.recorded < week.kickoff)
                & (week.recorded < week.current_kickoff)]
    if week.empty:
        return pd.DataFrame()
    week = week.sort_values("recorded", kind="stable")
    latest = week.drop_duplicates(KEY, keep="last").copy()
    # A partial refresh cannot supply any of the weekly ranking.
    run = ["position", "recorded", "source", "revision"]
    runs = week.groupby(run)
    complete = (runs.team.transform("nunique").eq(len(calendar))
                & runs["rank"].transform("nunique").eq(len(calendar))
                & runs["rank"].transform("min").eq(1)
                & runs["rank"].transform("max").eq(len(calendar)))
    slate = week[complete].drop_duplicates(KEY, keep="last")
    slate = slate[KEY + SLATE_FIELDS].rename(columns={c: "slate_" + c for c in SLATE_FIELDS})
    return latest.merge(slate, on=KEY, how="left", validate="1:1")


def forecast_path(cfg):
    return cfg.results_dir / "unit_forecasts.parquet"


def for_week(cfg, games, season, week, now=None):
    path = forecast_path(cfg)
    if not path.exists():
        return pd.DataFrame()
    rows = pd.read_parquet(path, filters=[("season", "=", season), ("week", "=", week)])
    return select(rows, schedule(games[(games.season == season) & (games.week == week)]), now)


def record(frame, games, cfg, now=None):
    """Archive eligible rows and return a materialized view of this week's picks."""
    now = now or datetime.now(UTC)
    periods = frame[["season", "week"]].drop_duplicates()
    if len(periods) != 1:
        raise ValueError("Archive one week per run")
    season, week = periods.iloc[0]
    calendar = schedule(games[(games.season == season) & (games.week == week)])
    new = snapshot(frame, calendar, now)
    path = forecast_path(cfg)
    rows = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    if not new.empty:
        rows = pd.concat([rows, new], ignore_index=True) if not rows.empty else new
        rows = rows.drop_duplicates(KEY + ["recorded"], keep="first")
        path.parent.mkdir(parents=True, exist_ok=True)
        rows.to_parquet(path, index=False)
    return select(rows, calendar, now)


def ranking_view(rows):
    """Use the simultaneous slate for comparisons of ordering."""
    if rows.empty or "slate_expected_points" not in rows:
        return rows
    out = rows.dropna(subset=["slate_expected_points"]).copy()
    for col in SLATE_FIELDS:
        if "slate_" + col in out:
            out[col] = out["slate_" + col]
    return out


def public_plays(cfg, year):
    """Read the same cache as build_slate, including the terminal evidence."""
    from .data.nflverse import PBP_COLUMNS, normalize_pbp

    cols = [*PBP_COLUMNS, "desc", "total_home_score", "total_away_score"]
    return normalize_pbp(pd.read_parquet(cfg.raw_dir / f"pbp_{year}.parquet", columns=cols))


def outcomes(games, plays, cfg):
    """Require a complete slate before updating the week and its rank metrics."""
    from .actuals import dst_game_lines, kicker_game_lines, validated_kicks

    if (games.empty or games[["team_score", "opp_score"]].isna().any().any()
            or games.duplicated(["season", "week", "team"]).any()
            or not games.groupby("game_id").size().eq(2).all()):
        raise ValueError("Incomplete or ambiguous schedule")
    g = games.drop_duplicates("game_id")
    pbp = plays[plays.game_id.isin(g.game_id)].copy()
    if (pbp.empty or pbp.duplicated(["game_id", "play_id"]).any()
            or pbp.groupby("game_id")[["field_goal_attempt", "extra_point_attempt"]].count().eq(0).any().any()
            or not pbp.groupby("game_id").qtr.nunique().ge(4).all()
            or not pd.MultiIndex.from_frame(games[["game_id", "team"]]).isin(
                pd.MultiIndex.from_frame(pbp[["game_id", "posteam"]])).all()):
        raise ValueError("Incomplete or duplicate plays")
    attempts = validated_kicks(pbp, g)
    # A missing scoring play can leave the final score and end marker intact.
    for side in ("home", "away"):
        score = pbp[f"total_{side}_score"]
        changes = score - score.groupby(pbp.game_id).shift(fill_value=0)
        own = pbp.posteam.eq(pbp[f"{side}_team"])
        for kind, result, points in [("field_goal", "made", 3), ("extra_point", "good", 1)]:
            made = own & pbp[f"{kind}_attempt"].eq(1) & pbp[f"{kind}_result"].eq(result)
            if (changes.eq(points) != made.fillna(False)).any():
                raise ValueError("Scoring changes disagree with kicking plays")
    lines = kicker_game_lines(attempts, cfg)
    totals = lines.groupby(["game_id", "team"]).agg(
        fantasy_points=("fantasy_points", "sum"), kickers=("player_id", "nunique"),
        actual_kicker=("player_id", "first"))
    slots = games[GAME].join(totals, on=["game_id", "team"])
    slots["fantasy_points"] = slots.fantasy_points.fillna(0.)
    slots["kickers"] = slots.kickers.fillna(0).astype(int)
    slots.loc[slots.kickers != 1, "actual_kicker"] = None
    return {"K": slots, "DST": dst_game_lines(pbp, games, cfg)}
