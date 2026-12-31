"""Where a current signing is listed, as each source shows it at the time.

The held-out test on the signing history ("Veteran signing rebuild and
predeclared tests (week 15)") found the first weekly roster status --
active roster or practice squad -- the strongest signal for whether a
veteran signed in season ever plays, but kept it display only: nflverse's
weekly files for past seasons may already reflect moves made after the
signing, and there is no archive of what was listed when. This log is that
archive, from now on. Each refresh, for every player priced as a signing, it
records what three public sources say right then:

* nflverse's weekly roster for the current season (status, e.g. ACT / DEV,
  and its description code, for the latest week listing him with the club);
* Sleeper's player database (team and status);
* the platform's own listing (team, status tag, and whether it projects him).

A row is added only when what the sources say changes for that player and
club, so the log is a dated timeline (practice squad, then promoted, ...).
Graded once enough of these signings have resolved: does the status known
at the time predict a debut as well as the weekly files did in hindsight?
Display and audit only; nothing here feeds a projection.
"""

from __future__ import annotations

import logging
from datetime import datetime

import pandas as pd

from ..config import Config

log = logging.getLogger(__name__)

LOG = "signing_status_log.parquet"
#: The weekly roster file is re-fetched when older than this (it moves within a week).
ROSTER_MAX_AGE_HOURS = 6.0
FIELDS = ("nfl_week", "nfl_status", "nfl_code", "sleeper_team", "sleeper_status",
          "platform_team", "platform_status", "platform_projects")


def log_path(cfg: Config):
    return cfg.results_dir.parent / LOG


def _weekly_rosters(cfg: Config, season: int) -> pd.DataFrame:
    from ..data.cache import cached_frame

    def build():
        from ..data.nflverse import _nflreadpy

        return _nflreadpy().load_rosters_weekly(seasons=[season]).to_pandas()

    return cached_frame(cfg.raw_dir / f"rosters_weekly_live_{season}.parquet", build,
                        max_age_hours=ROSTER_MAX_AGE_HOURS)


_LIVE: dict = {}


def live_landing(cfg: Config, season: int, week: int, name: str, position: str, team: str | None) -> str | None:
    """ACT or DEV: how nflverse's current weekly roster lists him with the club,
    when it lists him for this week or last; None otherwise (no listing, a
    reserve or inactive tag, or a source outage), and the 17-case curve prices him."""
    from ..teams import normalize_team
    from .players import normalize_name

    if not team:
        return None
    if season not in _LIVE:
        try:
            r = _weekly_rosters(cfg, int(season))
            _LIVE[season] = r.assign(_n=r["full_name"].map(normalize_name), _t=r["team"].map(normalize_team))
        except Exception as exc:  # noqa: BLE001 - one source down: the legacy curve prices him
            log.warning("weekly rosters for signing pricing unavailable: %s", type(exc).__name__)
            _LIVE[season] = pd.DataFrame()
    r = _LIVE[season]
    if r.empty:
        return None
    hit = r[(r._n == normalize_name(name)) & (r.position == position) & (r._t == normalize_team(team))]
    if hit.empty:
        return None
    last = hit.sort_values("week").iloc[-1]
    status = str(last.status or "")
    return status if status in ("ACT", "DEV") and int(last.week) >= int(week) - 1 else None


def observe(players, season: int, profile: str, rosters: pd.DataFrame, sleeper_db: dict, now: datetime) -> list[dict]:
    """One row per signing-priced player: what each source lists right now."""
    from ..teams import normalize_team
    from .players import normalize_name

    sleeper = {}
    for q in (sleeper_db or {}).values():
        if isinstance(q, dict) and q.get("full_name"):
            sleeper[(normalize_name(q["full_name"]), q.get("position"))] = q
    if not rosters.empty:
        rosters = rosters.assign(_n=rosters["full_name"].map(normalize_name),
                                 _t=rosters["team"].map(normalize_team))
    rows = []
    for p in players:
        if p.signing_team is None or p.position not in ("QB", "RB", "WR", "TE"):
            continue
        key, club = normalize_name(p.name), normalize_team(p.signing_team)
        row = dict(season=int(season), name=p.name, position=p.position, team=club, profile=profile,
                   first_seen=p.signing_seen or "", observed_at=now.isoformat(),
                   nfl_week=None, nfl_status="", nfl_code="")
        if not rosters.empty:
            hit = rosters[(rosters._n == key) & (rosters.position == p.position) & (rosters._t == club)]
            if len(hit):
                last = hit.sort_values("week").iloc[-1]
                row.update(nfl_week=int(last.week), nfl_status=str(last.status or ""),
                           nfl_code=str(last.get("status_description_abbr") or ""))
        s = sleeper.get((key, p.position)) or {}
        row.update(sleeper_team=normalize_team(str(s.get("team") or "")) or "", sleeper_status=str(s.get("status") or ""),
                   platform_team=normalize_team(p.team or "") or "", platform_status=str(p.status or ""),
                   platform_projects=bool(p.platform_projection and p.platform_projection > 0))
        rows.append(row)
    return rows


def record(path, rows: list[dict]) -> int:
    """Append rows whose sources say something new for that player, club and
    season (across both leagues, the platform fields aside). Returns rows added."""
    if not rows:
        return 0
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    last: dict = {}
    if not old.empty:
        for r in old.sort_values("observed_at").itertuples():
            # A week read back blank is pd.NA, which cannot be compared: None, as observed.
            last[(r.name, r.position, r.team, int(r.season), r.profile)] = tuple(
                None if pd.isna(v := getattr(r, f)) else v for f in FIELDS)
    new = []
    for r in rows:
        k = (r["name"], r["position"], r["team"], r["season"], r["profile"])
        sig = tuple(r[f] for f in FIELDS)
        if last.get(k) != sig:
            last[k] = sig
            new.append(r)
    if new:
        out = pd.concat([old, pd.DataFrame(new)], ignore_index=True) if not old.empty else pd.DataFrame(new)
        out["nfl_week"] = pd.to_numeric(out["nfl_week"], errors="coerce").astype("Int64")
        path.parent.mkdir(parents=True, exist_ok=True)
        out.to_parquet(path, index=False)
    return len(new)


def run(snapshot, cfg: Config, now: datetime, allow_network: bool = True) -> int:
    """Observe and log every signing on the snapshot. Never raises."""
    players = [p for p in snapshot.all_players() if p.signing_team is not None]
    if not players or not allow_network:
        return 0
    try:
        from ..data import sleeper

        rosters = pd.DataFrame()
        try:
            rosters = _weekly_rosters(cfg, int(snapshot.season))
        except Exception as exc:  # noqa: BLE001 - one source down still logs the others
            log.warning("weekly rosters for signing status unavailable: %s", type(exc).__name__)
        rows = observe(players, int(snapshot.season), str(snapshot.profile), rosters, sleeper.players(cfg), now)
        return record(log_path(cfg), rows)
    except Exception as exc:  # noqa: BLE001 - a log; never block the page
        log.warning("signing status not logged: %s", type(exc).__name__)
        return 0
