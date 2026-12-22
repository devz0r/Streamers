"""Display and audit only. No outputs here feed projections or rankings."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta

import pandas as pd

from ..data.news import LAST_WEEK, signing_schedule, teams_named
from .locked import EASTERN

log = logging.getLogger(__name__)
LANDING = {"ACT": "active roster", "DEV": "practice squad", "INA": "inactive", "RES": "reserve"}


def observed_landing(p, snap, cfg, table, seen):
    """Require the first roster week in the public build to match the sighting
    week. Never look ahead to a subsequent listing or promotion.
    """
    if table.empty or not seen or not p.nfl_id:
        return None
    hit = table[(table.gsis_id == p.nfl_id) & (table.season == snap.season)
                & (table.team == p.signing_team) & (table.week <= snap.week)]
    if len(hit) != 1:
        return None
    row = hit.iloc[0]
    schedule = signing_schedule(cfg, p.signing_team, snap.season)
    if schedule is None:
        return None
    days = schedule.loc[schedule.week == row.week, "gameday"]
    if len(days) != 1:
        return None
    day = pd.Timestamp(days.iloc[0]).date()
    start = day - timedelta(days=(day.weekday()-1) % 7)
    if start <= seen.date() <= day:
        return row.landed_as
    return None


def evidence(p, snap, reads, seen, now):
    """Use only explicit words in a matching, dated signing sentence."""
    if reads.empty or not seen or not p.signing_team:
        return []
    matches = reads[(reads.season == snap.season) & (reads.player_id.astype(str) == str(p.player_id))
                    & reads.signing.eq(True) & (reads.name == p.name)]
    phrases = []
    for row in matches.itertuples():
        # The latest run that found this reading standing (older logs have only the first time).
        confirmed = getattr(row, "last_seen_at", None)
        stamp = pd.to_datetime(confirmed if isinstance(confirmed, str) else row.logged_at, utc=True, errors="coerce")
        text = str(row.role_evidence).lower()
        if not seen <= stamp <= now or p.signing_team not in teams_named(str(row.role_evidence)):
            continue
        role = str(row.team_role).replace("_", " ")
        reason = str(row.why_available)
        if role in ("depth", "starter", "rotation", "practice squad") and role in text:
            phrases.append(f"reported role: {role}")
        if reason in ("injury", "suspension", "released", "retired") and reason in text:
            phrases.append(f"report mentions {reason}")
    return list(dict.fromkeys(phrases))


def context(p, snap, cfg, history, table, reads, now):
    seen = datetime.fromisoformat(p.signing_seen).astimezone(EASTERN) if p.signing_seen else None
    parts = []
    if seen:
        parts.append(f"signed by {p.signing_team}, first seen {seen:%b %d}" if p.signing_team
                     else f"signing first seen {seen:%b %d}")
    elif p.news:
        parts.append(p.news)
    past = history[(history.season < snap.season) |
                   ((history.season == snap.season) & (history.week < snap.week))]
    mine = past[past.player_id == p.nfl_id].sort_values(["season", "week"])
    if not mine.empty:
        last = mine.iloc[-1]
        parts.append(f"last played in {int(last.season)} week {int(last.week)}")
    landing = observed_landing(p, snap, cfg, table, seen)
    if landing:
        parts.append(f"first weekly roster: {LANDING[landing]} (nflverse {landing})")
    metric = {"RB": "carries", "WR": "targets", "TE": "targets"}.get(p.position)
    if metric in past and p.signing_team:
        club = past[(past.season == snap.season) & (past.team == p.signing_team)
                    & past.week.between(snap.week-3, snap.week-1) & (past.position == p.position)
                    & (past.player_id != p.nfl_id)]
        usage = club.groupby("player_display_name")[metric].sum().nlargest(2)
        names = [f"{name} {int(n)}" for name, n in usage.items() if n > 0]
        if names:
            parts.append(f"{p.signing_team} {metric} over the last three weeks: " + ", ".join(names))
    parts.extend(x for x in evidence(p, snap, reads, seen, now)
                 if not (landing and x.startswith("reported role:")))
    if landing:
        cohort = table[(table.season < snap.season) & table.complete & (table.landed_as == landing)]
        if len(cohort) and cohort.ppg.count():
            n = cohort.ppg.count()
            parts.append(f"historical {landing} veterans: {n}/{len(cohort)} played ({n/len(cohort):.0%}), "
                         f"{cohort.ppg.mean():.1f} PPR/game among those {n}")
    return parts, landing


def annotate(snap, cfg, history, now=None):
    players = [p for p in snap.all_players() if p.signing_odds is not None and p.ros_value is not None]
    if not players:
        return
    table = reads = pd.DataFrame()
    try:
        path = cfg.data_dir / "signing_history.csv"
        if path.exists():
            table = pd.read_csv(path, usecols=["season", "week", "team", "gsis_id", "landed_as", "complete", "ppg"])
        path = cfg.results_dir / "news_llm_log.parquet"
        if path.exists():
            reads = pd.read_parquet(path)
            reads = reads[[c for c in ("season", "player_id", "name", "signing", "logged_at", "last_seen_at",
                                       "why_available", "team_role", "role_evidence") if c in reads]]
    except Exception as exc:  # older logs lack the role fields
        log.debug("signing context unavailable: %s", type(exc).__name__)
    for p in players:
        parts, landing = context(p, snap, cfg, history, table, reads, now or datetime.now(UTC))
        p.signing_landing = landing
        parts.append(current_price(p))
        p.signals = ["; ".join(parts)] + [s for s in p.signals if not any(
            word in s for word in ("no value until", "not on an NFL roster", "has missed his team"))]


def current_price(p):
    where = f"for {p.signing_team}" if p.signing_team else "on a new team"
    share = p.signing_share or 0.
    basis = {"DEV": " (listed on the practice squad now: priced from practice-squad signings)",
             "ACT": " (listed on the active roster now: priced from active-roster signings)"}.get(
        getattr(p, "signing_live", None), "")
    return (f"current{basis}: {p.signing_odds:.1%} to play this NFL season, {share:.1%} of fantasy weeks "
            f"through week {LAST_WEEK}, {p.ros_value:.2f} a game {where} when he plays, "
            f"{p.ros_value*share:.2f} expected per week")


def refresh_prices(snap):
    """Keep card values in sync after any downstream season blends."""
    for p in snap.all_players():
        if p.signing_odds is not None and p.ros_value is not None and p.signals:
            prefix, marker, _ = p.signals[0].rpartition("current")
            if marker:
                p.signals[0] = prefix + current_price(p)


def record(snap, cfg):
    """Small public derived snapshot beside the league's value history."""
    rows = []
    for p in snap.all_players():
        if not p.signing_seen or p.signing_share is None or p.ros_value is None:
            continue
        row = dict(name=p.name, team=p.signing_team, seen=p.signing_seen, roster=p.signing_landing,
                   listed_now=getattr(p, "signing_live", None),
                   missed=p.signing_weeks, odds=p.signing_odds, share=p.signing_share,
                   playing=p.ros_value, expected=p.ros_value*p.signing_share)
        rows.append(row)
        log.info("%s signing: %s", cfg.profile, json.dumps(row))
    path = cfg.results_dir / "signing_values.json"
    if rows or path.exists():
        path.write_text(json.dumps(dict(week=snap.week, synced_at=snap.synced_at, values=rows), indent=2)+"\n")
