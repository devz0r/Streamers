"""Safety checks for live advice. Historical grading reads snapshots directly."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from ..teams import CURRENT_TEAMS

#: Must outlast the wait for the next scheduled refresh. GitHub skips and delays
#: scheduled runs: the longest wait in 300 of them was 22.7 hours (DECISIONS.md,
#: "Advice no longer expires between refreshes"). A failed sync still pauses at once.
MAX_AGE = timedelta(hours=24)
EASTERN = ZoneInfo("America/New_York")
EXPIRED = "Yahoo session has expired. The league connection needs to be renewed."
INCOMPLETE = "The league returned incomplete data."
UNAVAILABLE = "The platform could not be reached or read."
CONFIG = "League access is not configured."
SCHEDULE = "The NFL schedule or kickoff times are incomplete."
WIRE = "The free-agent list is incomplete."
ROSTERS = "The league rosters are incomplete or inconsistent."
WRONG_WEEK = "There is no matching league snapshot for this season and week."
BAD_TIME = "The roster sync time could not be verified."
STALE = f"The roster sync is at least {MAX_AGE // timedelta(hours=1)} hours old."
NO_STATUS = "The latest sync attempt could not be verified."
PROJECTIONS = "Player projections or game locks could not be verified."


def safe_error(error: object) -> str:
    """Only fixed messages may reach sync logs, committed status or the page."""
    text = str(error)
    if text.startswith("Yahoo session has expired"):
        return EXPIRED
    if text.startswith("Yahoo rejected the refresh token"):
        return "Yahoo rejected the refresh token. Reconnect the league."
    if text.endswith(" is not set") or text.startswith("Yahoo credentials missing"):
        return CONFIG
    if text in (INCOMPLETE, CONFIG, SCHEDULE, WIRE, ROSTERS, WRONG_WEEK, BAD_TIME):
        return text
    return UNAVAILABLE


def instant(value: object) -> datetime | None:
    try:
        stamp = datetime.fromisoformat(str(value))
        return stamp.astimezone(UTC) if stamp.tzinfo else None
    except (ValueError, OverflowError):
        return None


def eastern(value: object) -> str:
    stamp = instant(value)
    return stamp.astimezone(EASTERN).strftime("%b %-d, %Y at %-I:%M %p ET") if stamp else "unknown"


def snapshot_issue(snap, cfg, season, week, now: datetime) -> str:
    """Run before replacing a good snapshot and again before giving advice."""
    from .store import platform_for

    if (snap.season, snap.week, snap.profile, snap.platform) != (season, week, cfg.profile, platform_for(cfg)):
        return WRONG_WEEK
    at = instant(snap.synced_at)
    if not at or at > now:
        return BAD_TIME
    if now - at >= MAX_AGE:
        return STALE
    teams = {t.team_id for t in snap.teams}
    if (len(teams) != cfg.league["teams"] or len(teams) != len(snap.teams) or not all(teams)
            or sum(t.is_mine for t in snap.teams) != 1 or not snap.starting_slots
            or any(len(t.roster) < sum(snap.starting_slots.values()) for t in snap.teams)):
        return ROSTERS
    m = snap.matchup
    if m and (m.week != week or m.my_team_id != snap.my_team.team_id
              or m.opponent_team_id not in teams - {m.my_team_id}):
        return ROSTERS
    # A playoff bye can legitimately leave a manager without an opponent.
    if not m and week <= int(snap.rules.get("regular_season_weeks") or 14):
        return ROSTERS
    required = {"QB", "RB", "WR", "TE", "K", "DST"} & snap.starting_slots.keys()
    if required - {p.position for p in snap.free_agents}:
        return WIRE
    ids = [p.player_id for p in snap.all_players()]
    if not all(ids) or len(ids) != len(set(ids)):
        return ROSTERS
    return ""


def advice_issue(snap, status, cfg, season, week, now: datetime) -> str:
    from .store import platform_for

    if not isinstance(status, dict) or (status.get("profile"), status.get("platform")) != (
            cfg.profile, platform_for(cfg)):
        return NO_STATUS
    if status.get("ok") is False:
        return safe_error(status.get("error"))
    if snap is None or status.get("week") != week:
        return WRONG_WEEK
    issue = snapshot_issue(snap, cfg, season, week, now)
    if issue:
        return issue
    attempt = instant(status.get("at"))
    # Legacy status timestamps were truncated to seconds.
    if (status.get("ok") is not True or not attempt or attempt > now
            or attempt < instant(snap.synced_at).replace(microsecond=0)
            or status.get("synced_at", snap.synced_at) != snap.synced_at):
        return NO_STATUS
    return ""


def schedule_teams(games, season, week) -> set[str]:
    """A lost fixture must never turn two teams into byes."""
    from ..roster.locked import kickoff_utc

    regular = games[(games.season == season) & (games.game_type == "REG")]
    counts = regular.groupby("team").size()
    slate = regular[regular.week == week]
    if (set(counts.index) != set(CURRENT_TEAMS) or not counts.eq(17 if season >= 2021 else 16).all()
            or slate.empty or slate.team.duplicated().any()
            or any(not kickoff_utc(g.gameday, g.gametime) for g in slate.itertuples())):
        raise RuntimeError(SCHEDULE)
    return set(slate.team)


def slate_issue(snap, rankings) -> str:
    """Check current games only. Completed games may already have left the rankings."""
    from ..roster.locked import kickoff_utc

    games = getattr(rankings.context, "games", None)
    if games is None or games.empty:
        return SCHEDULE
    slate = games[(games.season == snap.season) & (games.week == snap.week)]
    if (slate.empty or slate.team.duplicated().any()
            or set(slate.team) != set(snap.extra.get("playing", slate.team))
            or any(not kickoff_utc(g.gameday, g.gametime) for g in slate.itertuples())):
        return SCHEDULE
    pending = set(slate.loc[slate.team_score.isna(), "team"])
    for frame in (rankings.dst, rankings.kicker):
        if pending and (frame is None or frame.empty or pending - set(frame.team)
                        or not all(math.isfinite(x) for x in frame.expected_points)):
            return "D/ST or kicker projections are incomplete."
    return ""


def projection_issue(snap, projected, rankings) -> str:
    games = rankings.context.games
    slate = games[(games.season == snap.season) & (games.week == snap.week)]
    playing = set(slate.team)
    final = set(slate.loc[slate.team_score.notna(), "team"])
    if not projected.projected:
        return PROJECTIONS
    for t in snap.teams:
        for p in t.roster:
            if p.team in playing and (not instant(p.kickoff) or p.on_bye):
                return PROJECTIONS
            if p.starting and p.team in final and p.actual_points is None and not p.is_out:
                return "Final scores are still awaiting player statistics."
    return ""
