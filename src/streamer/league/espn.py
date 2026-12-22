"""ESPN Fantasy Football adapter.

Uses ``espn-api`` (``espn_api.football``). Private leagues need two cookies
from a logged-in browser session, ``espn_s2`` and ``SWID``; public leagues
need neither. Both are read from the environment (``ESPN_S2``, ``ESPN_SWID``)
alongside ``ESPN_LEAGUE_ID`` and, optionally, ``ESPN_TEAM_ID``.

The network call is confined to :func:`fetch_snapshot`. Everything that turns
ESPN's objects into a :class:`~streamer.league.model.LeagueSnapshot` is a pure
function over plain attributes, so it is unit-tested against stand-ins without
touching ESPN at all -- which is also the only way it *can* be tested from an
environment that cannot reach ESPN.
"""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Any

from ..teams import normalize_team
from .model import (
    LeagueSnapshot,
    Matchup,
    PlayerRow,
    TeamRow,
    canonical_position,
    canonical_slot,
    canonical_status,
)
from .start_rates import percentage

log = logging.getLogger(__name__)

PLATFORM = "espn"


def credentials() -> dict[str, str | None]:
    """ESPN settings from the environment (``.env`` is loaded by the caller)."""
    return {
        "league_id": os.environ.get("ESPN_LEAGUE_ID", "").strip() or None,
        "espn_s2": os.environ.get("ESPN_S2", "").strip() or None,
        "swid": os.environ.get("ESPN_SWID", "").strip() or None,
        "team_id": os.environ.get("ESPN_TEAM_ID", "").strip() or None,
    }


# ---------------------------------------------------------------------------
# Pure normalisation over espn-api objects (duck-typed, so stand-ins work)
# ---------------------------------------------------------------------------
def _attr(obj: Any, name: str, default: Any = None) -> Any:
    return getattr(obj, name, default) if obj is not None else default


def normalize_player(player: Any, week: int, box: bool = False) -> PlayerRow:
    """Turn an ``espn_api`` ``Player``/``BoxPlayer`` into a :class:`PlayerRow`.

    ``BoxPlayer`` (from ``box_scores``) carries ``projected_points`` for the
    week directly; a roster/free-agent ``Player`` carries a ``stats`` dict
    keyed by scoring period, from which the week's projection is read.
    """
    stats = _attr(player, "stats", {}) or {}
    week_stats = stats.get(week, {}) if isinstance(stats, dict) else {}

    if box and _attr(player, "projected_points") is not None:
        platform_projection = float(_attr(player, "projected_points") or 0.0)
    else:
        raw = week_stats.get("projected_points") if isinstance(week_stats, dict) else None
        platform_projection = float(raw) if raw is not None else None

    season_avg = _attr(player, "avg_points")
    slot = canonical_slot(_attr(player, "slot_position") or _attr(player, "lineupSlot"))
    eligible = [canonical_slot(s) for s in (_attr(player, "eligibleSlots") or [])]
    eligible = [s for s in eligible if s in ("QB", "RB", "WR", "TE", "K", "DST",
                                             "FLEX", "WR/RB", "WR/TE", "SUPERFLEX")]

    return PlayerRow(
        player_id=str(_attr(player, "playerId")),
        name=str(_attr(player, "name", "")),
        position=canonical_position(_attr(player, "position")),
        team=normalize_team(_attr(player, "proTeam")),
        status=canonical_status(_attr(player, "injuryStatus")),
        slot=slot,
        eligible_slots=sorted(set(eligible)),
        on_bye=bool(_attr(player, "on_bye_week", False)),
        platform_projection=platform_projection,
        season_avg=float(season_avg) if season_avg is not None else None,
        percent_started=percentage(_attr(player, "percent_started")),
        percent_owned=(
            float(_attr(player, "percent_owned"))
            if _attr(player, "percent_owned") not in (None, -1) else None
        ),
    )


def normalize_slots(position_slot_counts: dict[str, int]) -> tuple[dict[str, int], int]:
    """ESPN's ``settings.position_slot_counts`` -> (starting slots, bench size)."""
    slots: dict[str, int] = {}
    bench = 0
    for label, count in (position_slot_counts or {}).items():
        n = int(count or 0)
        if n <= 0:
            continue
        canon = canonical_slot(label)
        if canon in ("BN",):
            bench += n
        elif canon in ("IR", "NA", ""):
            continue
        else:
            slots[canon] = slots.get(canon, 0) + n
    return slots, bench


def _deadline(ms: Any) -> str | None:
    """ESPN's trade deadline (epoch milliseconds; 0 when none) as an ISO
    date, US Eastern -- the platform's clock."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    try:
        ms = int(ms or 0)
    except (TypeError, ValueError):
        return None
    if ms <= 0:
        return None
    return datetime.fromtimestamp(ms / 1000, ZoneInfo("America/New_York")).date().isoformat()


def ir_slot_count(position_slot_counts: dict[str, int]) -> int:
    """IR slots on each roster, from ``settings.position_slot_counts``."""
    return sum(int(n or 0) for label, n in (position_slot_counts or {}).items()
               if canonical_slot(label) == "IR")


#: ESPN's player position ids (``defaultPositionId``), which key
#: ``rosterSettings.positionLimits`` -- not the lineup-slot ids
#: (``lineupSlotCounts``, where 4 is WR and 6 TE). Read with the slot ids,
#: this league's TE limit of 3 came out as "WR 3" and every roster looked over.
_LIMIT_POSITIONS = {"1": "QB", "2": "RB", "3": "WR", "4": "TE", "5": "K", "16": "DST"}


def position_limits(league: Any) -> dict[str, int]:
    """Most players a roster may hold at each position (IR slots not
    counted), from ``rosterSettings.positionLimits``; 0 there is no limit.
    ``espn_api`` does not read it, so the settings are fetched as ESPN sends
    them. Empty when unavailable."""
    try:
        raw = league.espn_request.league_get(params={"view": "mSettings"})
        limits = (((raw or {}).get("settings") or {}).get("rosterSettings") or {}).get("positionLimits") or {}
    except Exception as exc:  # noqa: BLE001 - a refinement; never block the sync
        log.warning("ESPN position limits unavailable: %s", exc)
        return {}
    return {_LIMIT_POSITIONS[str(k)]: int(v) for k, v in limits.items()
            if str(k) in _LIMIT_POSITIONS and int(v or 0) > 0}


def identify_my_team(teams: list[Any], swid: str | None, team_id: str | None) -> str | None:
    """Work out which team is the user's.

    Preference: an explicit ``ESPN_TEAM_ID``; otherwise match the SWID cookie
    against each team's owner ids, which ESPN exposes on ``team.owners``.
    """
    if team_id:
        return str(team_id)
    if swid:
        wanted = swid.strip().upper().strip("{}")
        for team in teams:
            for owner in _attr(team, "owners", []) or []:
                oid = owner.get("id") if isinstance(owner, dict) else str(owner)
                if oid and str(oid).upper().strip("{}") == wanted:
                    return str(_attr(team, "team_id"))
    return None


#: ESPN playoff-seed tiebreakers that use points scored.
_POINTS_TIEBREAK = ("TOTAL_POINTS_SCORED", "POINTS_FOR")


def week_scores(box_scores: list[Any] | None) -> dict[str, float]:
    """Team id -> points, from ``espn_api`` box scores (a bye has no away team)."""
    out: dict[str, float] = {}
    for bs in box_scores or []:
        for side in ("home", "away"):
            team = _attr(bs, f"{side}_team")
            score = _attr(bs, f"{side}_score")
            tid = _attr(team, "team_id", None) if team not in (None, 0) else None
            if tid is not None and score is not None:
                out[str(tid)] = float(score)
    return out


def playoff_results(schedule: list[dict], reg: int, length: int, week: int) -> list[dict]:
    """ESPN matchup periods span whole rounds. A decided winner outranks
    points (including commissioner rulings). Only bank per-week scores
    for the completed legs of a multi-week matchup.
    """
    rows = []
    for game in schedule:
        period = int(game["matchupPeriodId"])
        if period <= reg or game.get("playoffTierType") != "WINNERS_BRACKET":
            continue
        start = reg + 1 + (period - reg - 1) * length
        end = start + length - 1
        sides = [game.get(k) or {} for k in ("home", "away")]
        if start > week or not all(s.get("teamId") for s in sides):
            continue  # bye or unassigned
        teams = [str(s["teamId"]) for s in sides]
        winner = game.get("winner")
        if end <= week and winner in ("HOME", "AWAY"):
            rows.append(dict(week=end, teams=teams, winner=teams[int(winner == "AWAY")]))
            continue
        for w in range(start, min(week, end)):
            scores = {t: (s.get("pointsByScoringPeriod") or {}).get(str(w)) for t, s in zip(teams, sides)}
            rows.append(dict(week=w, teams=teams, scores=scores))
    return rows


def _postseason(snap, league):
    rules = snap.rules
    reg = rules["regular_season_weeks"]
    if not reg or snap.week <= reg:
        return
    n = rules["playoff_teams"]
    ranked = sorted((int(t.standing or 0), str(t.team_id)) for t in league.teams
                    if 0 < int(getattr(t, "standing", 0) or 0) <= n)
    if n and [s for s, _ in ranked] == list(range(1, n + 1)):
        rules["playoff_seeds"] = [tid for _, tid in ranked]
    try:
        data = league.espn_request.league_get(params={"view": "mMatchupScore"})
        rules["playoff_results"] = playoff_results(data["schedule"], reg, rules["playoff_round_weeks"], snap.week)
    except Exception as exc:
        log.warning("ESPN playoff scoreboard unavailable (%s)", type(exc).__name__)


def settle_from_box_scores(snap, league: Any, week: int, last_week_box: list[Any] | None = None) -> bool:
    """When ESPN's standings are a week behind, count the finished week from
    its scoreboard (:func:`~streamer.league.model.settle_lagging_week`):
    ``last_week_box`` when the sync already holds it, else one more request."""
    from .model import settle_lagging_week

    counted = min((t.wins + t.losses + t.ties for t in snap.teams), default=0)
    if week < 2 or counted != week - 2 or week - 1 > int(snap.rules.get("regular_season_weeks") or 14):
        return False
    box = last_week_box if last_week_box is not None else league.box_scores(week - 1)
    return settle_lagging_week(snap, week_scores(box), week - 1)


def scheduled_opponent_id(rules: dict, week: int, my_id: str) -> str | None:
    """Your opponent in ``week`` from the league schedule ([week, a, b] rows)."""
    for w, a, b in rules.get("schedule") or []:
        if int(w) == int(week) and my_id in (str(a), str(b)):
            return str(b) if str(a) == my_id else str(a)
    return None


def league_rules(league: Any) -> dict[str, Any]:
    """Season structure from ``espn_api``: length, playoffs, waivers, schedule.

    Every team's ``schedule`` lists its opponent for each matchup period in
    order (the team itself on a bye), so the regular season is the first
    ``reg_season_count`` entries of each.
    """
    settings = _attr(league, "settings")
    reg = int(_attr(settings, "reg_season_count", 0) or 0)
    pairs: set[tuple[int, str, str]] = set()
    for team in _attr(league, "teams", []) or []:
        tid = str(_attr(team, "team_id"))
        for i, opp in enumerate((_attr(team, "schedule", []) or [])[:reg]):
            oid = str(_attr(opp, "team_id", opp))
            if oid and oid != tid:
                a, b = sorted((tid, oid))
                pairs.add((i + 1, a, b))
    tiebreak = str(_attr(settings, "playoff_seed_tie_rule", "") or "").upper()
    game_tie = str(_attr(settings, "playoff_tie_rule", "") or "").upper()
    return {
        "regular_season_weeks": reg,
        "playoff_teams": int(_attr(settings, "playoff_team_count", 0) or 0),
        "playoff_round_weeks": int(_attr(settings, "playoff_matchup_period_length", 1) or 1),
        # Seeds go by record; this is how ties in record are broken.
        "tiebreak": "points" if tiebreak in _POINTS_TIEBREAK else "h2h",
        # A tied playoff game: season points scored where the league says so,
        # else the higher seed (ESPN's playoffMatchupTieRule, kept as read).
        "playoff_tiebreak": "points" if game_tie in _POINTS_TIEBREAK else "higher seed",
        "playoff_tie_rule": game_tie,
        "median_game": bool(_attr(settings, "median_scoring", False)),
        "waiver": "faab" if _attr(settings, "faab", False) else "priority",
        "faab_budget": float(_attr(settings, "acquisition_budget", 0) or 0),
        "ir_slots": ir_slot_count(_attr(settings, "position_slot_counts", {}) or {}),
        "position_limits": position_limits(league) if hasattr(league, "espn_request") else {},
        "trade_deadline": _deadline(_attr(settings, "trade_deadline", 0)),
        "schedule": sorted([list(p) for p in pairs]),
    }


def build_snapshot(
    league: Any,
    week: int,
    profile: str,
    my_team_id: str | None,
    box_scores: list[Any] | None = None,
    free_agents: list[Any] | None = None,
) -> LeagueSnapshot:
    """Assemble a snapshot from already-fetched ``espn_api`` objects."""
    slots, bench = normalize_slots(_attr(_attr(league, "settings"), "position_slot_counts", {}))

    # Box scores carry each side's week lineup with projections; prefer them.
    lineup_by_team: dict[str, list[Any]] = {}
    matchup: Matchup | None = None
    week_pairs: set[tuple[int, str, str]] = set()
    for bs in box_scores or []:
        home, away = _attr(bs, "home_team"), _attr(bs, "away_team")
        if home is not None and away is not None and _attr(home, "team_id") is not None \
                and _attr(away, "team_id") is not None:
            a, b = sorted((str(_attr(home, "team_id")), str(_attr(away, "team_id"))))
            if a != b:
                week_pairs.add((int(week), a, b))
        for side, lineup in ((home, _attr(bs, "home_lineup", [])), (away, _attr(bs, "away_lineup", []))):
            if side is not None and _attr(side, "team_id") is not None:
                lineup_by_team[str(_attr(side, "team_id"))] = list(lineup or [])
        ids = {str(t.team_id) for t in (home, away) if _attr(t, "team_id") is not None}
        if my_team_id and str(my_team_id) in ids and len(ids) == 2:
            i_am_home = str(_attr(home, "team_id")) == str(my_team_id)
            me, opp = (home, away) if i_am_home else (away, home)
            matchup = Matchup(
                week=week,
                my_team_id=str(_attr(me, "team_id")),
                opponent_team_id=str(_attr(opp, "team_id")),
                my_platform_projection=_attr(bs, "home_projected" if i_am_home else "away_projected"),
                opp_platform_projection=_attr(bs, "away_projected" if i_am_home else "home_projected"),
                my_points=float(_attr(bs, "home_score" if i_am_home else "away_score", 0.0) or 0.0),
                opp_points=float(_attr(bs, "away_score" if i_am_home else "home_score", 0.0) or 0.0),
            )

    teams: list[TeamRow] = []
    for team in _attr(league, "teams", []) or []:
        tid = str(_attr(team, "team_id"))
        source = lineup_by_team.get(tid)
        roster_objs = source if source is not None else (_attr(team, "roster", []) or [])
        roster = [normalize_player(p, week, box=source is not None) for p in roster_objs]
        owners = _attr(team, "owners", []) or []
        owner = ""
        if owners:
            first = owners[0]
            owner = first.get("displayName", "") if isinstance(first, dict) else str(first)
        teams.append(TeamRow(
            team_id=tid,
            name=str(_attr(team, "team_name", tid)),
            owner=owner,
            wins=int(_attr(team, "wins", 0) or 0),
            losses=int(_attr(team, "losses", 0) or 0),
            ties=int(_attr(team, "ties", 0) or 0),
            points_for=float(_attr(team, "points_for", 0.0) or 0.0),
            roster=roster,
            is_mine=(my_team_id is not None and tid == str(my_team_id)),
            waiver_rank=int(_attr(team, "waiver_rank", 0) or 0) or None,
            faab_spent=float(_attr(team, "acquisition_budget_spent", 0) or 0),
            acquisitions=int(_attr(team, "acquisitions", 0) or 0),
            division=str(_attr(team, "division_id")) if _attr(team, "division_id") is not None else None,
        ))

    fas = [normalize_player(p, week) for p in (free_agents or [])]
    for fa in fas:
        fa.slot = "FA"

    settings = _attr(league, "settings")
    return LeagueSnapshot(
        platform=PLATFORM,
        profile=profile,
        league_id=str(_attr(league, "league_id", "")),
        league_name=str(_attr(settings, "name", "") or ""),
        season=int(_attr(league, "year", 0) or 0),
        week=int(week),
        slots=slots,
        bench_size=bench,
        teams=teams,
        free_agents=fas,
        matchup=matchup,
        synced_at=datetime.now(UTC).isoformat(),
        extra={"nfl_week": _attr(league, "nfl_week"), "current_week": _attr(league, "current_week")},
        rules=_with_week_pairs(league_rules(league), week_pairs),
    )


def _with_week_pairs(rules: dict[str, Any], pairs: set[tuple[int, str, str]]) -> dict[str, Any]:
    """Add this week's games from the box scores to the schedule. The team
    schedules ESPN returns stop at the regular season, so in the playoffs
    every view but yours had no opponent (an ESPN league-mate's team showed
    no matchup in week 15). These rows also cross-check the playoff bracket."""
    have = {(int(w), str(a), str(b)) for w, a, b in rules.get("schedule") or []}
    rules["schedule"] = sorted([list(p) for p in have | set(pairs)])
    return rules


# ---------------------------------------------------------------------------
# The one function that talks to ESPN
# ---------------------------------------------------------------------------
def fetch_snapshot(
    season: int,
    week: int,
    profile: str,
    free_agent_size: int = 200,
) -> LeagueSnapshot:
    """Pull the league from ESPN and normalise it.

    Raises with a clear message if the league id is missing. A private league
    without cookies raises whatever ``espn-api`` raises (usually a 401).
    """
    from espn_api.football import League  # imported lazily: optional dependency

    creds = credentials()
    if not creds["league_id"]:
        raise RuntimeError("ESPN_LEAGUE_ID is not set")

    league = League(
        league_id=int(creds["league_id"]),
        year=int(season),
        espn_s2=creds["espn_s2"],
        swid=creds["swid"],
    )
    my_team_id = identify_my_team(league.teams, creds["swid"], creds["team_id"])
    if my_team_id is None:
        names = ", ".join(f"{t.team_id}={t.team_name}" for t in league.teams)
        raise RuntimeError(
            "could not tell which ESPN team is yours; set ESPN_TEAM_ID to one of: " + names
        )

    box_scores = league.box_scores(week)
    # Right after Monday night ESPN moves the scoring week on but keeps the
    # matchup week (and the standings) on the one just played for a few
    # hours; asked for the new week's box scores it returns the old week's,
    # finished. Those are last week's final scores, not this week's game
    # (2026: the week-13 game, 93.78-57.46 against last week's opponent, read
    # as week 14 from 12:25 to about 6 AM ET Tuesday).
    current = int(_attr(league, "current_week", week) or week)
    last_week_box = box_scores if current < week else None
    if last_week_box is not None:
        box_scores = []
        log.info("ESPN: matchup week still %d (asked for %d): its box scores are last week's", current, week)
    free_agents: list[Any] = []
    for position in ("QB", "RB", "WR", "TE", "K", "D/ST"):
        try:
            free_agents.extend(league.free_agents(week=week, size=free_agent_size, position=position))
        except Exception as exc:
            from .freshness import WIRE

            raise RuntimeError(WIRE) from exc

    snap = build_snapshot(league, week, profile, my_team_id, box_scores, free_agents)
    if current == week:
        try:
            # Box scores often omit ownership entirely. Keep the supplement
            # separate so it cannot change player values or recommendation inputs.
            snap._roster_rates = roster_rates(league, week, snap)
            snap.synced_at = datetime.now(UTC).isoformat()
        except Exception as exc:
            log.warning("ESPN roster start rates unavailable (%s)", type(exc).__name__)
    _postseason(snap, league)
    if snap.matchup is None and my_team_id is not None:
        opp = scheduled_opponent_id(snap.rules or {}, week, str(my_team_id))
        if opp:
            snap.matchup = Matchup(week=week, my_team_id=str(my_team_id), opponent_team_id=opp)
    try:
        settled = settle_from_box_scores(snap, league, week, last_week_box)
        if settled:
            log.info("ESPN: week %d counted from the scoreboard (the standings had not counted it yet)", week - 1)
    except Exception as exc:  # noqa: BLE001 - the simulation plays the week out without it, as before
        log.warning("ESPN scoreboard for the week before unavailable: %s", exc)
    try:
        waived, complete = waiver_ids(league, week)
        for p in snap.free_agents:
            p.on_waivers = True if p.player_id in waived else False if complete else None
        log.info("ESPN waiver list: %d entries, complete=%s", len(waived), complete)
    except Exception as exc:  # noqa: BLE001 - unknown is the old behaviour (every add a claim)
        log.warning("ESPN waiver status unavailable (%s)", type(exc).__name__)
    try:
        # Transient until store.sync reduces team IDs to anonymous slots.
        snap._executed_adds = executed_adds(league, week)
    except Exception as exc:  # optional feed, never log the response
        log.warning("ESPN executed additions unavailable (%s)", type(exc).__name__)
    return snap


def roster_rates(league, week, snap):
    """One player-list request, matched strictly by rostered platform ID."""
    import json

    ids = {p.player_id for team in snap.teams for p in team.roster
           if p.percent_started is None or p.percent_owned is None}
    if not ids:
        return {}
    filters = {"players": {
        "filterIds": {"value": sorted(map(int, ids))},
        "filterSlotIds": {"value": []}, "limit": len(ids),
        "sortPercOwned": {"sortPriority": 1, "sortAsc": False},
        "sortDraftRanks": {"sortPriority": 100, "sortAsc": True, "value": "STANDARD"},
    }}
    data = league.espn_request.league_get(
        params={"view": "kona_player_info", "scoringPeriodId": week},
        headers={"x-fantasy-filter": json.dumps(filters)},
    )
    rates = {}
    for row in data["players"]:
        player = row["player"]
        pid = str(player.get("id"))
        if pid in ids:
            ownership = player.get("ownership") or {}
            rates[pid] = (percentage(ownership.get("percentStarted")),
                          percentage(ownership.get("percentOwned")))
    return rates


def waiver_ids(league: Any, week: int, size: int = 300) -> tuple[set[str], bool]:
    """Ids of the unowned players on waivers (a claim, not an instant add):
    ``espn-api``'s free-agent call asks for both kinds and keeps no status,
    so the waivers are asked for on their own. A full or repeating page
    cannot establish that an unlisted player is available instantly."""
    import json

    # The filter as espn-api builds it for free agents (a bare one is refused, HTTP 400).
    filters = {"players": {"filterStatus": {"value": ["WAIVERS"]}, "filterSlotIds": {"value": []},
                           "limit": size, "sortPercOwned": {"sortPriority": 1, "sortAsc": False},
                           "sortDraftRanks": {"sortPriority": 100, "sortAsc": True, "value": "STANDARD"}}}
    ids = set()
    for page in range(6):
        filters["players"]["offset"] = page * size
        try:
            data = league.espn_request.league_get(params={"view": "kona_player_info", "scoringPeriodId": week},
                                                  headers={"x-fantasy-filter": json.dumps(filters)})
            rows = data["players"]
        except Exception:
            if ids:
                return ids, False
            raise
        found = {str(e["id"]) for e in rows if e.get("status") == "WAIVERS"}
        if len(found) != len(rows) or ids.intersection(found):
            return ids | found, False
        ids.update(found)
        if len(rows) < size:
            return ids, True
    return ids, False


def executed_adds(league: Any, week: int) -> list[tuple[str, str, int, str]]:
    """Executed pickups only. Proposed time is never evidence of processing."""
    import json

    filters = {"transactions": {"filterType": {"value": ["FREEAGENT", "WAIVER"]}}}
    data = league.espn_request.league_get(params={"view": "mTransactions2", "scoringPeriodId": week},
                                         headers={"x-fantasy-filter": json.dumps(filters)})
    out = []
    # ESPN leaves the list out altogether in a week with none yet.
    for tx in data.get("transactions") or []:
        kind, ms = tx.get("type"), tx.get("processDate")
        if (kind not in ("FREEAGENT", "WAIVER") or tx.get("status") != "EXECUTED"
                or not isinstance(ms, int) or ms <= 0 or tx.get("teamId") is None):
            continue
        for item in tx.get("items") or []:
            if item.get("type") == "ADD" and item.get("playerId") is not None:
                out.append((str(item["playerId"]), str(tx["teamId"]), ms, kind))
    return out
