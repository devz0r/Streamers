"""Public regular-season deadlines for forecast storage and grading."""
from __future__ import annotations

from functools import lru_cache

import pandas as pd

from ..teams import normalize_team
from .locked import kickoff_utc


def utc(value):
    """Only an unambiguous instant can establish pregame evidence."""
    try:
        t = pd.Timestamp(value)
        return t.tz_convert("UTC") if t.tzinfo else pd.NaT
    except (ValueError, TypeError, OverflowError):
        return pd.NaT


def instants(values):
    """:func:`utc` over a Series, worked out once per distinct value: a log
    stamps every row of a refresh with the same instant."""
    codes, known = pd.factorize(values, use_na_sentinel=False)
    found = pd.to_datetime(pd.Series([utc(v) for v in known], dtype=object), utc=True)
    return pd.Series(found.array.take(codes), index=values.index, name=values.name)


def calendar(cfg, season):
    """Return unique team-week games and complete weekly deadlines.

    Missing clocks invalidate the whole week's first kickoff, but not other
    teams' individual deadlines. Scores only veto new writes.
    """
    path = cfg.raw_dir / "schedules.parquet"
    if not path.exists():
        return {}, {}
    seen = path.stat()
    games, weeks = _calendar(path, seen.st_mtime_ns, seen.st_size, int(season))
    return dict(games), dict(weeks)


@lru_cache(maxsize=8)
def _calendar(path, _changed, _size, season):
    """:func:`calendar` read once per copy of the file: a refresh asks for it
    some forty times."""
    try:
        schedule = pd.read_parquet(path)
    except (OSError, ValueError):
        return {}, {}
    if not {"season", "week", "gameday", "gametime"} <= set(schedule):
        return {}, {}
    schedule = schedule[schedule.season.eq(season)]
    if "game_type" in schedule:
        schedule = schedule[schedule.game_type.eq("REG")]
    games, weeks = {}, {}
    for week, group in schedule.groupby("week"):
        times = []
        started = False
        for g in group.itertuples():
            kick = kickoff_utc(str(g.gameday)[:10], g.gametime)
            scored = any(pd.notna(getattr(g, c, None)) for c in ("home_score", "away_score"))
            started |= scored
            times.append(kick)
            home, away = (normalize_team(getattr(g, c, None)) for c in ("home_team", "away_team"))
            if not home or not away or home == away:
                continue
            for team, opp in ((home, away), (away, home)):
                key = (int(week), team)
                games[key] = None if key in games or not kick else (
                    kick, opp, getattr(g, "game_id", None), scored)
        if all(times):
            weeks[int(week)] = (min(times), started)
    return games, weeks


def latest(frame, cut, key, now=None):
    """Filter before deduplication. Legacy rows have only the current schedule."""
    if frame.empty or "logged_at" not in frame:
        return frame.iloc[:0]
    stamp = instants(frame.logged_at)
    cuts = instants(pd.Series(cut, index=frame.index))
    valid = stamp.notna() & (stamp < cuts)
    if "deadline" in frame:
        saved = instants(frame.deadline)
        valid &= frame.deadline.isna() | (stamp < saved)
    if now is not None:
        valid &= stamp <= utc(now)
    return (frame[valid].assign(_stamp=stamp[valid]).sort_values("_stamp", kind="stable")
            .drop_duplicates(key, keep="last").drop(columns="_stamp"))


def capture(snapshot, cfg, now, *, individual=False):
    """Combine independent locks, observed points, player clocks and schedule."""
    games, _ = calendar(cfg, snapshot.season)
    limits = {}
    for (week, team), game in games.items():
        if game and week == snapshot.week:
            kick, opp, gid, scored = game
            if not scored and now < kick:
                limits[team] = (utc(kick), opp, gid)
    out = {}
    for p in snapshot.all_players():
        team = normalize_team(p.team)
        if team not in limits:
            continue
        kick, opp, gid = limits[team]
        if p.kickoff:
            other = utc(p.kickoff)
            kick = min(kick, other) if pd.notna(other) else pd.NaT
        if p.locked or p.actual_points is not None or not now < kick:
            if not individual:
                limits.pop(team)
        elif individual:
            out[p.player_id] = (kick, opp, gid)
        else:
            limits[team] = (kick, opp, gid)
    return out if individual else limits


def eligible(frame, cfg, key, now=None):
    if frame.empty or "logged_at" not in frame:
        return frame.iloc[:0]
    schedules = {s: calendar(cfg, s) for s in frame.season.unique()}
    cuts = []
    fields = frame.columns.intersection(["season", "week", "team", "opponent", "game_id"])
    for r in frame[fields].itertuples():
        games, weeks = schedules[r.season]
        if key == SEASON or (key == AUX and pd.isna(getattr(r, "team", None))):
            cuts.append(weeks.get(r.week, (None,))[0])
            continue
        game = games.get((r.week, normalize_team(getattr(r, "team", None))))
        opp, gid = getattr(r, "opponent", None), getattr(r, "game_id", None)
        if (not game or (pd.notna(opp) and normalize_team(opp) != game[1])
                or (pd.notna(gid) and gid != game[2])):
            cuts.append(None)
        else:
            cuts.append(game[0])
    view = latest(frame, cuts, key, now)
    if "ros_value" in view and "ros_logged_at" in view:
        ros = instants(view.ros_logged_at)
        cut = pd.Series(pd.to_datetime(cuts, utc=True), index=frame.index).loc[view.index]
        valid = ros.lt(cut)
        if "deadline" in view:
            valid &= view.deadline.isna() | ros.lt(instants(view.deadline))
        view = view.copy()
        view.loc[~valid, "ros_value"] = float("nan")
    return view


AUX = ["season", "week", "nfl_id"]
SEASON = ["season", "week", "team_id"]
SKILL = ["season", "week", "player_id"]
UNIT = ["season", "week", "position", "team"]


def save(path, new, key, cfg, now):
    """Keep a compact latest view and retain superseded evidence for reschedules."""
    if new.empty:
        return 0
    archive = path.with_name(path.stem + "_prior.parquet")
    frames = [pd.read_parquet(p) for p in (archive, path) if p.exists()]
    all_rows = pd.concat([*frames, new], ignore_index=True).drop_duplicates(key + ["logged_at"])
    view = eligible(all_rows, cfg, key, now)
    prior = all_rows.drop(index=view.index)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not prior.empty or archive.exists():
        prior.to_parquet(archive, index=False, compression="zstd")
    view.to_parquet(path, index=False)
    return int((view.index >= sum(map(len, frames))).sum())


def read(path, cfg, key=SKILL):
    archive = path.with_name(path.stem + "_prior.parquet")
    frames = [pd.read_parquet(p) for p in (archive, path) if p.exists()]
    return eligible(pd.concat(frames, ignore_index=True), cfg, key)


def auxiliary(frame, cfg):
    """Older player logs without teams can only prove eligibility before week start."""
    if "at" in frame:
        return eligible(frame.rename(columns={"at": "logged_at"}), cfg, AUX).rename(columns={"logged_at": "at"})
    return eligible(frame, cfg, AUX)
