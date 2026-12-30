"""Weekly projections for every player on a league snapshot.

Skill positions (QB/RB/WR/TE) are projected from nflverse history as
**opportunity times efficiency**, a formula chosen by walk-forward validation
(see DECISIONS.md):

    volume     = recent opportunity (exponentially weighted, half-life 2.5
                 games), anchored to his ~17-game opportunity with 2 games
                 of weight
    efficiency = points per expected point over ~17 games, shrunk toward the
                 position's rate, with a quarter of the weight on the last 4
    mean       = volume * efficiency * (implied_total / trailing_implied) ** 0.5

Opportunity comes from nflverse ``ff_opportunity`` -- points a player *should*
have scored given his targets, carries and field position. It is sticky, so
it gets a fast window; efficiency (touchdowns, big plays) mostly regresses, so
it gets a slow one. When a starter is ruled out, the next man up at his
position inherits part of his opportunity before he has played a snap in the
role -- measured from every absence 2021-2025.

D/ST and K come from the streaming model, which is already validated against
the Vegas baseline and knows about two-week holds.

Every projection carries a standard deviation calibrated from historical
residuals by position and projection level, which is what the lineup
simulator draws from, and a role (QB, RB1, WR2, ...) and opponent, through
which it correlates players in the same game.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..config import Config, get_config
from ..data.cache import cached_frame
from ..data.nflverse import (
    _to_pandas,
    games_frame,
    latest_available_season,
    live_max_age,
)
from ..data.odds import get_lines, lines_to_team_rows
from ..league.model import LONG_TERM_OUT_STATUSES, OUT_STATUSES, LeagueSnapshot, PlayerRow
from ..scoring import EXPECTED_COLUMNS, STAT_COLUMNS, rescore
from . import depth, level_calibration, market_calibration, outcome
from .players import build_index, match_players

log = logging.getLogger(__name__)

SKILL = ("QB", "RB", "WR", "TE")
#: The team of a player the news has signing somewhere it does not name.
FREE_AGENT = "FA"

#: Projection-level buckets for the sd calibration, per position.
SD_BUCKETS = (0.0, 5.0, 8.0, 12.0, 16.0, 20.0, 99.0)


@dataclass
class ProjectionReport:
    """What was projected, and what could not be."""

    projected: int = 0
    unmatched: list[str] = field(default_factory=list)
    line_source: str = ""
    notes: list[str] = field(default_factory=list)
    #: Players the platform projects for zero this week (not playing).
    sitting: list[str] = field(default_factory=list)
    #: What was locked in from games already played.
    lock_notes: list[str] = field(default_factory=list)
    #: QBs/RBs/TEs placed on Sleeper's depth chart.
    depth_matched: int = 0
    #: The weight this week's projection gave the platform's own number, and
    #: the graded player-weeks it was fitted on (0: the configured prior).
    platform_weight: float = 0.5
    platform_games: int = 0


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------
def _nflreadpy():
    import nflreadpy

    return nflreadpy


#: The most a platform's weekly projection can plausibly be, by position:
#: anything above is a misread column, not a projection.
PLATFORM_MAX = {"QB": 50.0, "RB": 45.0, "WR": 45.0, "TE": 40.0, "K": 25.0, "DST": 30.0}


def _initial_last(name: object) -> str:
    """'H.Butker' and 'Harrison Butker' alike: 'h butker'."""
    import re

    t = re.sub(r"[^a-z. ]", "", str(name or "").lower()).replace(".", " ").split()
    return f"{t[0][0]} {t[-1]}" if len(t) >= 2 else " ".join(t)


def _backup_kickers(players: list[PlayerRow], k_rows: dict) -> dict[str, str]:
    """Player id -> the kicker kicking for his team, for each kicker the
    platform lists on a team whose kicker kicking is listed there too, healthy."""
    kickers: dict[str, list[PlayerRow]] = {}
    for p in players:
        if p.position == "K" and p.team in k_rows:
            kickers.setdefault(p.team, []).append(p)
    out: dict[str, str] = {}
    for team, listed in kickers.items():
        name = getattr(k_rows[team], "player_name", None)
        if not name or len(listed) < 2:
            continue
        key = _initial_last(name)
        starter = [p for p in listed if _initial_last(p.name) == key and p.status not in OUT_STATUSES and not p.in_ir_slot]
        if not starter:
            continue
        for p in listed:
            if p not in starter:
                out[p.player_id] = starter[0].name
    return out


def load_history(cfg: Config | None = None) -> pd.DataFrame:
    """Weekly fantasy points and opportunity-expected points, all training
    seasons, on the league's own scoring sheet (``offense_scoring``; the
    column keeps nflverse's name, ``fantasy_points_ppr``)."""
    cfg = cfg or get_config()
    seasons = sorted(set(cfg.train_seasons) | {cfg.current_season})
    newest = latest_available_season(cfg)
    # Asked for dozens of times a build (every team's view, the lottery, the
    # comparables), always the same files: read once while they are unchanged.
    key = _history_key(cfg, seasons, newest)
    if key is not None and key in _HISTORY:
        return _HISTORY[key].copy()
    out = _read_history(cfg, seasons, newest)
    key = _history_key(cfg, seasons, newest)               # the files as they now stand
    if key is not None:
        _HISTORY.clear()                                   # one league at a time is asked for
        _HISTORY[key] = out.copy()
    return out


#: The last history read, under the files and scoring sheet it came from.
_HISTORY: dict[tuple, pd.DataFrame] = {}


def _history_key(cfg: Config, seasons: list[int], newest: int) -> tuple | None:
    """What a history read depends on -- each season's two files as they are
    on disk and the league's scoring sheet -- or None when a read would do
    more than read: a file missing, due a re-fetch, or a refresh asked for."""
    import json

    from ..data.cache import is_stale, refresh_requested

    if refresh_requested():
        return None
    files = []
    for season in seasons:
        stats_path = cfg.raw_dir / f"player_stats_{season}.parquet"
        opp_path = cfg.raw_dir / f"ff_opportunity_{season}.parquet"
        if season > newest and not stats_path.exists():
            continue
        ttl = live_max_age(season, cfg)
        for path in (stats_path, opp_path):
            if not path.exists() or is_stale(path, ttl):
                return None
            stat = path.stat()
            files.append((str(path), stat.st_mtime_ns, stat.st_size))
    sheet = json.dumps(cfg._profile.get("offense_scoring"), sort_keys=True, default=str)
    return (tuple(seasons), int(newest), sheet, tuple(files))


def _read_history(cfg: Config, seasons: list[int], newest: int) -> pd.DataFrame:
    frames = []
    for season in seasons:
        stats_path = cfg.raw_dir / f"player_stats_{season}.parquet"
        opp_path = cfg.raw_dir / f"ff_opportunity_{season}.parquet"
        if season > newest and not stats_path.exists():
            continue
        try:
            # The season being played grows every week, so its cache expires;
            # completed seasons are immutable and keep theirs.
            ttl = live_max_age(season, cfg)
            stats = cached_frame(
                stats_path,
                lambda s=season: _to_pandas(_nflreadpy().load_player_stats(seasons=[s])),
                max_age_hours=ttl,
            )
            opp = cached_frame(
                opp_path,
                lambda s=season: _to_pandas(_nflreadpy().load_ff_opportunity(seasons=[s])),
                max_age_hours=ttl,
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("player history for %s unavailable: %s", season, exc)
            continue
        stats = stats[stats["season_type"].eq("REG") & stats["position"].isin(SKILL)].copy()
        # Points on this league's own sheet (nflverse scores the standard
        # one: Yahoo here pays 6 a passing touchdown and -1 an interception).
        sheet = cfg._profile.get("offense_scoring")
        stats["fantasy_points_ppr"] = rescore(stats, sheet, "fantasy_points_ppr", STAT_COLUMNS)
        opp = opp.copy()
        opp["total_fantasy_points_exp"] = rescore(opp, sheet, "total_fantasy_points_exp", EXPECTED_COLUMNS)
        usage = [c for c in ("targets", "carries", "target_share") if c in stats.columns]
        stats = stats[["player_id", "player_display_name", "position", "season", "week",
                       "team", "fantasy_points_ppr", *usage]].copy()
        stats["season"] = stats["season"].astype(int)
        stats["week"] = stats["week"].astype(int)
        td_cols = [c for c in ("rec_touchdown_exp", "rush_touchdown_exp") if c in opp.columns]
        opp = opp[["player_id", "season", "week", "total_fantasy_points_exp", *td_cols]].copy()
        if td_cols:
            opp["xtd"] = opp[td_cols].fillna(0).sum(axis=1)
            opp = opp.drop(columns=td_cols)
        opp["season"] = opp["season"].astype(int)
        opp["week"] = opp["week"].astype(int)
        frames.append(stats.merge(opp, on=["player_id", "season", "week"], how="left"))
    if not frames:
        return pd.DataFrame(columns=["player_id", "player_display_name", "position", "season",
                                     "week", "team", "fantasy_points_ppr",
                                     "total_fantasy_points_exp"])
    out = pd.concat(frames, ignore_index=True)
    from ..teams import normalize_team_series

    out["team"] = normalize_team_series(out["team"])
    return out.sort_values(["player_id", "season", "week"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# The formula
# ---------------------------------------------------------------------------
def _trailing_features(history: pd.DataFrame, n_games: int, long_games: int = 17,
                       halflife: float = 2.5) -> pd.DataFrame:
    """Leak-free trailing sums: each row sees only the rows before it.

    Two windows -- the last ``n_games`` (current form) and the last
    ``long_games`` (roughly a season) -- plus an exponentially weighted mean
    of opportunity, which is what moves fastest when a role changes. Expected
    points fall back to actual points where nflverse has no opportunity row.
    """
    h = history.reset_index(drop=True).copy()
    h["_exp"] = h["total_fantasy_points_exp"].fillna(h["fantasy_points_ppr"])
    pid = h["player_id"]
    # Every window looks strictly backwards: shift by one game within player.
    prev_pts = h.groupby(pid, sort=False)["fantasy_points_ppr"].shift(1)
    prev_exp = h.groupby(pid, sort=False)["_exp"].shift(1)

    def roll(series: pd.Series, n: int, how: str) -> pd.Series:
        r = getattr(series.groupby(pid, sort=False).rolling(n, min_periods=1), how)()
        return r.reset_index(level=0, drop=True).sort_index()

    h["a_short"] = roll(prev_pts, n_games, "sum")
    h["e_short"] = roll(prev_exp, n_games, "sum")
    h["c_short"] = roll(prev_pts, n_games, "count")
    h["a_long"] = roll(prev_pts, long_games, "sum")
    h["e_long"] = roll(prev_exp, long_games, "sum")
    h["c_long"] = roll(prev_pts, long_games, "count")
    h["e_2"] = roll(prev_exp, 2, "sum")
    h["c_2"] = roll(prev_pts, 2, "count")
    alpha = 1.0 - 0.5 ** (1.0 / halflife)
    ew = prev_exp.groupby(pid, sort=False).ewm(alpha=alpha, adjust=True).mean()
    h["v_recent"] = ew.reset_index(level=0, drop=True).sort_index()
    h["n"] = prev_pts.notna().astype(float).groupby(pid, sort=False).cumsum()
    return h.drop(columns=["_exp"])


def position_rates(history: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Per position: mean points per game, and points per expected point."""
    exp = history["total_fantasy_points_exp"].fillna(history["fantasy_points_ppr"])
    grp = history.assign(_exp=exp).groupby("position")
    return grp["fantasy_points_ppr"].mean(), grp["fantasy_points_ppr"].sum() / grp["_exp"].sum()


def _volume_efficiency(frame: pd.DataFrame, pos_mean: pd.Series, pos_eff: pd.Series,
                       conf: dict) -> tuple[pd.Series, pd.Series]:
    """Opportunity per game, and points per unit of opportunity.

    Volume reacts quickly: an exponentially weighted mean of recent expected
    points, anchored to his ~17-game volume with ``volume_prior_games`` of
    weight. Efficiency reacts slowly: long-run points per expected point,
    shrunk toward the position rate with ``efficiency_prior_points``, and only
    ``recent_efficiency_weight`` on the last few games. Walk-forward 2022-2025
    this beat the production blend in every season on start/sit accuracy and
    MAE, and at every position on rank correlation -- opportunity changes
    persist, scoring streaks mostly do not.
    """
    k = float(conf["shrink_games"])
    k_vol = float(conf.get("volume_prior_games", 2.0))
    m_eff = float(conf.get("efficiency_prior_points", 150.0))
    m_rec = float(conf.get("recent_efficiency_prior_points", 60.0))
    w_rec = float(conf.get("recent_efficiency_weight", 0.25))

    c_long = frame["c_long"].fillna(0.0)
    e_long = frame["e_long"].fillna(0.0)
    vol_long = (e_long + k * pos_mean) / (c_long + k)
    c_short = frame["c_short"].fillna(0.0)
    vol = (c_short * frame["v_recent"] + k_vol * vol_long) / (c_short + k_vol)
    vol = vol.where(frame["v_recent"].notna(), vol_long)
    eff_long = (frame["a_long"].fillna(0.0) + m_eff * pos_eff) / (e_long + m_eff)
    eff_rec = (frame["a_short"].fillna(0.0) + m_rec * eff_long) / (frame["e_short"].fillna(0.0) + m_rec)
    eff = (1.0 - w_rec) * eff_long + w_rec * eff_rec
    # No games at all: nothing to project from.
    none = c_long <= 0
    return vol.mask(none), eff.mask(none)


def _blend(frame: pd.DataFrame, pos_mean: pd.Series, pos_eff: pd.Series, conf: dict) -> pd.Series:
    """The per-game projection before any matchup scaling: volume x efficiency."""
    vol, eff = _volume_efficiency(frame, pos_mean, pos_eff, conf)
    return vol * eff


TABLE_COLUMNS = ["player_id", "player_display_name", "position", "team", "blend", "vol", "eff",
                 "n", "last_season", "last_week", "recent_exp", "prior_exp", "first_season",
                 "team_games", "old_team", "vol_all_teams", "vol_ros", "vol_before_back", "back_from",
                 "back_week"]


def _window_volume(last: pd.DataFrame, weight, exp, conf: dict, pos_mean: pd.Series) -> pd.Series:
    """Per player: the volume :func:`_volume_efficiency` gives from his window
    of games (``last``: his last ``long_games``, with ``age`` = how many of
    his games ago), each counting ``weight`` at expected points ``exp`` --
    so a correction can say how far re-weighting or re-reading some of his
    games moves it."""
    k, k_vol = float(conf["shrink_games"]), float(conf.get("volume_prior_games", 2.0))
    alpha = 1.0 - 0.5 ** (1.0 / float(conf.get("volume_halflife_games", 2.5)))
    n_short = int(conf["trailing_games"])
    wt = np.asarray(weight, float)
    x = np.asarray(exp, float)
    age = last["age"].to_numpy()
    ew = (1.0 - alpha) ** age * wt
    f = pd.DataFrame({"player_id": last["player_id"].to_numpy(), "ew": ew, "ewx": ew * x, "wt": wt, "wtx": wt * x,
                      "short": np.where(age < n_short, wt, 0.0),
                      "pos_mean": last["position"].map(pos_mean).to_numpy()})
    s = f.groupby("player_id").agg(ew=("ew", "sum"), ewx=("ewx", "sum"), c_long=("wt", "sum"),
                                   e_long=("wtx", "sum"), c_short=("short", "sum"), pos_mean=("pos_mean", "first"))
    recent = s["ewx"] / s["ew"].where(s["ew"] > 1e-9)
    vol_long = (s["e_long"] + k * s["pos_mean"]) / (s["c_long"] + k)
    vol = (s["c_short"] * recent + k_vol * vol_long) / (s["c_short"] + k_vol)
    return vol.where(recent.notna(), vol_long)


def _team_discount(prior: pd.DataFrame, target: pd.DataFrame, teams: dict[str, str] | None,
                   conf: dict, pos_mean: pd.Series) -> pd.DataFrame:
    """A player's games for another team say less about his role on this one.

    For every player with games for another team among his last
    ``long_games``, volume is recomputed with those games counting
    ``old_team_weight`` as much, and his volume scaled by the ratio of that
    to the same computation with every game counting fully -- so a player
    who has not moved is untouched. Efficiency (points per opportunity) is
    his own and keeps every game.

    Measured on 2022-2025, every player-week of a player with old-team games
    in his window (2,580 projected 5+): the model had them 0.9 a game too
    high, most of all in their first games for the new team (1.6 with none
    yet, 2.2 for a mid-season signing). Old-team games at a fifth of the
    weight was the best in every held-out season, average miss 3.13 -> 2.99.
    Zach Ertz, a practice-squad stopgap in Philadelphia, was being valued on
    his two seasons as Washington's starter.

    ``teams`` (nflverse id -> current team) overrides the team of his last
    game, so a player who has just signed somewhere is caught before he has
    played for them.
    """
    from ..teams import normalize_team

    w_old = float(conf.get("old_team_weight", 1.0))
    n_long = int(conf.get("long_games", 17))
    out = target.copy()
    out["vol_all_teams"] = out["vol"]
    current = out.set_index("player_id")["team"].map(normalize_team)
    for pid, team in (teams or {}).items():
        if pid in current.index and normalize_team(team):
            current[pid] = normalize_team(team)
        elif pid in current.index and team == FREE_AGENT:
            current[pid] = FREE_AGENT       # signing somewhere not yet named: every game is old-team
    out["team"] = out["player_id"].map(current).fillna(out["team"])
    last = prior[prior["player_id"].isin(out["player_id"])].sort_values(["season", "week"])
    last = last.groupby("player_id").tail(n_long).copy()
    if last.empty:
        return out
    last["_team"] = last["team"].map(normalize_team)
    last["same"] = last["_team"].to_numpy() == last["player_id"].map(current).to_numpy()
    last["age"] = last.groupby("player_id").cumcount(ascending=False)
    team_games = last.groupby("player_id")["same"].sum()
    out["team_games"] = out["player_id"].map(team_games)
    moved = last[~last["same"]]
    if moved.empty or w_old >= 1.0:
        return out
    out["old_team"] = out["player_id"].map(moved.groupby("player_id")["_team"].last())
    last = last[last["player_id"].isin(moved["player_id"].unique())]
    last["_exp"] = last["total_fantasy_points_exp"].fillna(last["fantasy_points_ppr"])

    def volume(w: float) -> pd.Series:
        return _window_volume(last, np.where(last["same"], 1.0, w), last["_exp"], conf, pos_mean)

    ratio = (volume(w_old) / volume(1.0)).replace([np.inf, -np.inf], np.nan)
    factor = out["player_id"].map(ratio).fillna(1.0).clip(0.0, 1.5)
    out["vol"] = out["vol"] * factor
    return out


#: The receiving positions that share one pool of targets (``teammate_back.cross``).
PASS_CATCHERS = ("WR", "TE")


def prior_absences(cfg: Config, season: int) -> set[tuple[int, str, str]]:
    """(week, team, nflverse id) for every player that team carried on injured
    reserve or as a game-day inactive in ``season`` (the weekly rosters): a
    documented absence while he was on the team -- never weeks before he
    joined or after he left."""
    from ..teams import normalize_team

    path = cfg.raw_dir / f"rosters_weekly_{season}.parquet"
    try:
        if path.exists():
            r = pd.read_parquet(path, columns=["week", "team", "gsis_id", "status"])
        else:
            from .ros_backtest import rosters

            r = rosters(cfg, season)
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("weekly rosters for %s unavailable: %s", season, exc)
        return set()
    r = r[r["status"].isin(["RES", "INA"]) & r["gsis_id"].notna()]
    return set(zip(r["week"].astype(int), r["team"].map(normalize_team), r["gsis_id"].astype(str)))


def _returning(prior: pd.DataFrame, target: pd.DataFrame, back: dict[str, tuple[float, float]],
               conf: dict, pos_mean: pd.Series, season: int,
               prior_out: set[tuple[int, str, str]] | None = None,
               season_out: set[tuple[int, str, str]] | None = None) -> pd.DataFrame:
    """A teammate back from an absence takes his work back.

    The games a player had this season while a regular at his position --
    one playing again now -- was out show more work than he will get with
    him back. Each is read less what he was expected to absorb then:
    ``bigger`` of the gap between them when the man coming back had the
    bigger role (the next man up handing the job back; the gap from the
    player's volume in the games they shared), ``smaller`` of the returning
    man's volume when he had the smaller one (``teammate_back`` in the
    config, per position). ``back`` -- nflverse id -> (chance he plays this
    week, share of the rest of the season he plays), from the injury tag --
    scales it: ``vol`` becomes this week's volume, ``vol_ros`` the rest of
    the season's. Measured on 2022-2025; see scripts/fit_teammate_back.py
    and DECISIONS.md, "A teammate back from an absence".

    ``prior_out`` (:func:`prior_absences` for last season), with
    ``teammate_back.prior_season`` set, extends it to last season's games:
    one counts only when it was his game for the team he plays for now and
    the teammate -- on that team now and playing for it this season -- was
    on that team's injured reserve or game-day inactive list that week.

    ``season_out`` (:func:`prior_absences` for this season, weeks before
    this one) lets a teammate who has not played this season count when that
    team carried him on a reserve list this season: back from a season-start
    IR (Zach Charbonnet, out weeks 1-6, back as Emanuel Wilson's 21 carries a
    game were priced as his to keep).

    Adds ``vol_ros``, ``vol_before_back``, ``back_week`` and ``back_from`` (the teammate
    whose return moves him most).
    """
    from ..teams import normalize_team

    out = target.copy()
    out["vol_before_back"] = out["vol"]
    out["vol_ros"] = out["vol"]
    out["back_from"] = None
    out["back_week"] = np.nan
    rule = conf.get("teammate_back") or {}
    bigger, smaller = rule.get("bigger") or {}, rule.get("smaller") or {}
    # ``cross``: a returning regular pass-catcher at the *other* receiving
    # position (a receiver back, for a tight end; a tight end, for a
    # receiver) takes back this share of his volume -- the targets are one pool.
    cross = {q: float(v) for q, v in (rule.get("cross") or {}).items() if v and q in PASS_CATCHERS}
    positions = [q for q in rule.get("positions", []) if bigger.get(q) or smaller.get(q)]
    positions += [q for q in PASS_CATCHERS if (cross.get(q) or any(cross.values())) and q not in positions]
    if not positions or not back or out.empty:
        return out
    regular = float(rule.get("regular", 5.0))
    pool = out[out["position"].isin(positions) & out["vol"].notna()]
    returning = pool[pool["player_id"].map(lambda q: max(back.get(q, (0.0, 0.0))) > 0)
                     & (pool["vol"] >= regular)]
    if returning.empty:
        return out
    cur = prior[prior["season"] == season]
    played = set(zip(cur["week"].astype(int), cur["team"].map(normalize_team), cur["player_id"]))
    this_season = set(zip(cur["team"].map(normalize_team), cur["player_id"]))
    reserved = {(t, g) for _w, t, g in (season_out or ())}
    reserve_pos = set(rule.get("reserve_return") or ())
    groups: dict[tuple[str, str], list] = {}
    for r in returning.itertuples():
        # Only a teammate who has played for this team this season: a player
        # carried on a roster without a snap (Salvon Ahmed, last seen in 2023,
        # listed by Miami without an injury tag) is not one coming back.
        if (r.team, r.player_id) in this_season or (
                r.position in reserve_pos and (r.team, str(r.player_id)) in reserved):
            groups.setdefault((r.team, r.position), []).append(r)
    if not groups:
        return out
    def sources(team: str, pos: str) -> list:
        """Returning teammates whose work this player had been absorbing."""
        same = groups.get((team, pos), []) if (bigger.get(pos) or smaller.get(pos)) else []
        if not cross.get(pos):
            return same
        return same + [r for q in PASS_CATCHERS if q != pos for r in groups.get((team, q), [])]

    ids = pool[[bool(sources(t, q)) for t, q in zip(pool["team"], pool["position"])]]["player_id"]
    n_long = int(conf.get("long_games", 17))
    last = prior[prior["player_id"].isin(ids)].sort_values(["season", "week"])
    last = last.groupby("player_id").tail(n_long).copy()
    if last.empty:
        return out
    last["_team"] = last["team"].map(normalize_team)
    last["age"] = last.groupby("player_id").cumcount(ascending=False)
    last["_exp"] = last["total_fantasy_points_exp"].fillna(last["fantasy_points_ppr"]).astype(float)
    team_now = out.set_index("player_id")["team"]
    w_old = float(conf.get("old_team_weight", 1.0))
    base = np.where(last["_team"].to_numpy() == last["player_id"].map(team_now).to_numpy(), 1.0, w_old)
    vol_now = out.set_index("player_id")["vol"]
    pid_arr, season_arr = last["player_id"].to_numpy(), last["season"].to_numpy()
    week_arr, team_arr = last["week"].to_numpy().astype(int), last["_team"].to_numpy()
    pos_arr = last["player_id"].map(out.set_index("player_id")["position"]).to_numpy()
    # Per game of each player's window: which returning teammates missed it.
    missing: list[list] = [[] for _ in range(len(last))]
    use_prior = bool(rule.get("prior_season")) and bool(prior_out)
    for x in range(len(last)):
        if team_arr[x] != team_now.get(pid_arr[x]):
            continue
        if season_arr[x] == season:
            for r in sources(team_arr[x], pos_arr[x]):
                if r.player_id != pid_arr[x] and (week_arr[x], team_arr[x], r.player_id) not in played:
                    missing[x].append(r)
        elif use_prior and season_arr[x] == season - 1:
            for r in sources(team_arr[x], pos_arr[x]):
                if r.player_id != pid_arr[x] and (week_arr[x], team_arr[x], str(r.player_id)) in prior_out:
                    missing[x].append(r)
    flagged = np.array([bool(m) for m in missing])
    if not flagged.any():
        return out
    sel = last["player_id"].isin(last["player_id"][flagged].unique()).to_numpy()
    sub, base_s, miss_s = last[sel], base[sel], [m for m, k in zip(missing, sel) if k]
    flag_s = flagged[sel]
    exp = sub["_exp"].to_numpy()
    full = _window_volume(sub, base_s, exp, conf, pos_mean)
    shared = _window_volume(sub, np.where(flag_s, 0.0, base_s), exp, conf, pos_mean)
    has_shared = pd.Series(~flag_s, index=sub.index).groupby(sub["player_id"]).any()
    # His volume in the games they shared: what the gap is measured from.
    with_them = (vol_now.reindex(full.index) * shared / full).where(has_shared.reindex(full.index), vol_now)
    cut_week, cut_ros = np.zeros(len(sub)), np.zeros(len(sub))
    lead: dict[str, tuple[float, str, float]] = {}
    pos_of = out.set_index("player_id")["position"]
    for x, (pid, ms) in enumerate(zip(sub["player_id"].to_numpy(), miss_s)):
        mine = float(with_them.get(pid, np.nan))
        for r in ms:
            vj = float(r.vol)
            if not np.isfinite(mine):
                continue
            if r.position != pos_of.get(pid):
                took = cross.get(pos_of.get(pid), 0.0) * vj
            else:
                took = (float(bigger.get(r.position, 0.0)) * (vj - mine) if vj > mine
                        else float(smaller.get(r.position, 0.0)) * vj)
            pw, pr = back.get(r.player_id, (0.0, 0.0))
            cut_week[x] += pw * took
            cut_ros[x] += pr * took
            if took * pr > lead.get(pid, (0.0, ""))[0]:
                lead[pid] = (took * pr, str(r.player_display_name), pw)
    f_week = (_window_volume(sub, base_s, np.maximum(exp - cut_week, 0.0), conf, pos_mean) / full)
    f_ros = (_window_volume(sub, base_s, np.maximum(exp - cut_ros, 0.0), conf, pos_mean) / full)
    f_week = f_week.replace([np.inf, -np.inf], np.nan).clip(0.0, 1.0)
    f_ros = f_ros.replace([np.inf, -np.inf], np.nan).clip(0.0, 1.0)
    out["vol"] = out["vol"] * out["player_id"].map(f_week).fillna(1.0)
    out["vol_ros"] = out["vol_before_back"] * out["player_id"].map(f_ros).fillna(1.0)
    out["back_from"] = out["player_id"].map({pid: name for pid, (_c, name, _w) in lead.items()})
    # His chance of playing this week: "back" is only true when it is high.
    out["back_week"] = out["player_id"].map({pid: w for pid, (_c, _n, w) in lead.items()})
    return out


def player_table(history: pd.DataFrame, season: int, week: int, cfg: Config,
                 teams: dict[str, str] | None = None,
                 back: dict[str, tuple[float, float]] | None = None) -> pd.DataFrame:
    """Per nflverse player: the projection as of (season, week), before any
    matchup scaling, with the volume and efficiency behind it. ``teams``
    (nflverse id -> current team) says who plays where now, when a platform
    knows it before the box scores do. ``back`` (nflverse id -> chance he
    plays this week, share of the rest of the season he plays) lets a
    teammate back from an absence take his work back (:func:`_returning`):
    ``vol`` is then this week's volume and ``vol_ros`` the season's."""
    conf = cfg.raw["roster"]
    n_games = int(conf["trailing_games"])
    long_games = int(conf.get("long_games", 17))
    halflife = float(conf.get("volume_halflife_games", 2.5))
    if history.empty:
        return pd.DataFrame(columns=TABLE_COLUMNS)

    prior = history[
        (history["season"] < season) | ((history["season"] == season) & (history["week"] < week))
    ]
    if prior.empty:
        return pd.DataFrame(columns=TABLE_COLUMNS)
    # Shrinkage targets from completed games only: the target week must not
    # inform its own projection.
    pos_mean_all, pos_eff_all = position_rates(prior)

    # Append one placeholder row per player for the target week so the trailing
    # window lands on exactly the games before it.
    last = prior.sort_values(["season", "week"]).groupby("player_id").tail(1)
    placeholder = last[["player_id", "player_display_name", "position", "team"]].copy()
    placeholder["season"], placeholder["week"] = season, week
    placeholder["fantasy_points_ppr"] = np.nan
    placeholder["total_fantasy_points_exp"] = np.nan
    stacked = pd.concat([prior, placeholder], ignore_index=True)
    stacked = stacked.sort_values(["player_id", "season", "week"]).reset_index(drop=True)
    feats = _trailing_features(stacked, n_games, long_games, halflife)
    target = feats[(feats["season"] == season) & (feats["week"] == week)].copy()
    pos_mean = target["position"].map(pos_mean_all)
    pos_eff = target["position"].map(pos_eff_all)
    target["vol"], target["eff"] = _volume_efficiency(target, pos_mean, pos_eff, conf)
    target["team_games"], target["old_team"], target["vol_all_teams"] = np.nan, None, target["vol"]
    target = _team_discount(prior, target, teams, conf, pos_mean_all)
    prior_out = (prior_absences(cfg, season - 1)
                 if back and (conf.get("teammate_back") or {}).get("prior_season") else None)
    season_out = ({x for x in prior_absences(cfg, season) if x[0] < week}
                  if back and (conf.get("teammate_back") or {}).get("reserve_return") else None)
    target = _returning(prior, target, back or {}, conf, pos_mean_all, season, prior_out, season_out)
    target["blend"] = target["vol"] * target["eff"]
    target = target[target["blend"].notna()]
    # Opportunity over the last two games against the games before them: the
    # "his role changed" signal shown next to a waiver pick.
    target["recent_exp"] = target["e_2"] / target["c_2"].where(target["c_2"] >= 2)
    before_n = (target["c_long"] - target["c_2"]).where(lambda x: x >= 3)
    target["prior_exp"] = (target["e_long"] - target["e_2"]) / before_n
    target = target.merge(
        last[["player_id", "season", "week"]].rename(columns={"season": "last_season", "week": "last_week"}),
        on="player_id", how="left",
    )
    first = prior.groupby("player_id")["season"].min().rename("first_season")
    target = target.merge(first, left_on="player_id", right_index=True, how="left")
    return target[TABLE_COLUMNS]


def style_features(prior: pd.DataFrame, vol_prior: float = 6.0) -> pd.DataFrame:
    """Per player, over his last 17 games in ``prior``: touchdown dependence
    (6 x expected TDs / expected points), targets / (targets + carries), and
    his own swing -- the sd of points less expected points, shrunk toward the
    position's with ``vol_prior`` games. What :func:`outcome.spread_factor`
    reads (DECISIONS.md, "Each player's own range")."""
    last = prior.sort_values(["season", "week"]).groupby("player_id").tail(17)
    if last.empty:
        return pd.DataFrame(columns=["td", "rec", "vol"])
    exp = last["total_fantasy_points_exp"].fillna(last["fantasy_points_ppr"])
    xtd = last["xtd"].fillna(0.0) if "xtd" in last.columns else pd.Series(0.0, index=last.index)
    last = last.assign(_exp=exp, _res=last["fantasy_points_ppr"] - exp, _xtd=xtd)
    g = last.groupby("player_id")
    tg = g["targets"].sum() if "targets" in last.columns else g.size() * 0.0
    ca = g["carries"].sum() if "carries" in last.columns else g.size() * 0.0
    out = pd.DataFrame({
        "td": 6.0 * g["_xtd"].sum() / g["_exp"].sum().clip(lower=1.0),
        "rec": tg / (tg + ca).clip(lower=1.0),
        "res_ss": g["_res"].apply(lambda r: float(((r - r.mean()) ** 2).sum())),
        "n": g.size(),
        "position": g["position"].last(),
    })
    by_pos = out.groupby("position").agg(ss=("res_ss", "sum"), n=("n", "sum"), k=("n", "size"))
    pos_var = by_pos["ss"] / (by_pos["n"] - by_pos["k"]).clip(lower=1.0)
    pv = out["position"].map(pos_var)
    out["vol"] = np.sqrt((out["res_ss"] + vol_prior * pv) / (out["n"] + vol_prior))
    return out[["td", "rec", "vol"]]


def recent_usage(history: pd.DataFrame, season: int, week: int, n: int = 3) -> pd.DataFrame:
    """Targets, carries and target share per game over each player's last
    ``n`` games before (season, week). Shown beside waiver and lottery picks
    as the evidence for their opportunity; the projection itself already
    prices it through expected points (raw counts, target share and catch
    rate over expected added nothing on top, walk-forward 2022-2025)."""
    cols = [c for c in ("targets", "carries", "target_share", "xtd") if c in history.columns]
    if not cols or history.empty:
        return pd.DataFrame(columns=cols)
    prior = history[(history["season"] < season) | ((history["season"] == season) & (history["week"] < week))]
    last = prior.sort_values(["season", "week"]).groupby("player_id").tail(n)
    out = last.groupby("player_id")[cols].mean()
    out["games"] = last.groupby("player_id").size()
    return out


def usage_line(row) -> str:
    """'7.3 targets (22% share), 1.0 carries a game over his last 3'."""
    bits = []
    tgt, car = float(row.get("targets", 0) or 0), float(row.get("carries", 0) or 0)
    share = row.get("target_share")
    if tgt >= 0.5:
        bits.append(f"{tgt:.1f} targets" + (f" ({float(share):.0%} share)" if share == share and share else ""))
    if car >= 0.5:
        bits.append(f"{car:.1f} carries")
    # Expected touchdowns are the red-zone role: sticky (split-half r ~0.7),
    # unlike converting above expectation (r ~0.05), which is not shown.
    xtd = row.get("xtd")
    if xtd == xtd and xtd is not None and float(xtd) >= 0.25:
        bits.append(f"{float(xtd):.2f} expected TDs")
    if not bits:
        return ""
    games = int(row.get("games", 0))
    if games <= 1:
        return f"{', '.join(bits)} in his only game so far"
    return f"{', '.join(bits)} a game over his last {games}"


def weeks_since(row, season: int, week: int, weeks_per_season: int = 18) -> int:
    """Calendar weeks between a player's last game and the target week."""
    try:
        ls, lw = int(row["last_season"]), int(row["last_week"])
    except (KeyError, TypeError, ValueError):
        return 0
    return (int(season) - ls) * weeks_per_season + (int(week) - lw)


def sd_table(history: pd.DataFrame, cfg: Config) -> dict[tuple[str, int], float]:
    """Residual sd of the projection by (position, projection bucket), from history."""
    conf = cfg.raw["roster"]
    if history.empty:
        return {}
    feats = _trailing_features(history, int(conf["trailing_games"]), int(conf.get("long_games", 17)),
                               float(conf.get("volume_halflife_games", 2.5)))
    pos_mean, pos_eff = position_rates(history)
    feats["blend"] = _blend(feats, feats["position"].map(pos_mean), feats["position"].map(pos_eff), conf)
    feats = feats[feats["blend"].notna()]
    feats["resid"] = feats["fantasy_points_ppr"] - feats["blend"]
    feats["bucket"] = np.digitize(feats["blend"], SD_BUCKETS[1:-1])
    table: dict[tuple[str, int], float] = {}
    for (pos, bucket), g in feats.groupby(["position", "bucket"]):
        if len(g) >= 30:
            table[(str(pos), int(bucket))] = float(g["resid"].std())
    # Fallback per position for sparse buckets.
    for pos, g in feats.groupby("position"):
        table[(str(pos), -1)] = float(g["resid"].std())
    return table


def lookup_sd(table: dict[tuple[str, int], float], position: str, mean: float) -> float:
    bucket = int(np.digitize([mean], SD_BUCKETS[1:-1])[0])
    return table.get((position, bucket), table.get((position, -1), 7.5))


# ---------------------------------------------------------------------------
# Attaching projections to a snapshot
# ---------------------------------------------------------------------------
#: This week's point spread by team (positive: favoured), set by :func:`_implied_scale`.
SPREADS: dict[str, float] = {}
#: This week's implied team total by team, set by :func:`_implied_scale`.
IMPLIED: dict[str, float] = {}


def game_context(snapshot: LeagueSnapshot, cfg: Config, history: pd.DataFrame,
                 opponents: dict[str, str]) -> dict[tuple[str, str], tuple[float, str]]:
    """(team, position) -> (factor on this week's projection, card note), from
    ``roster.game_context``: the opponent's points allowed to the position
    (shrunk, as the season simulator reads it) to the power ``allowed``, and
    ``exp(spread_coef x spread / 7)``. Held out on 2022-2025
    (``scripts/fit_game_context.py``): backs on the defence, receivers on the
    spread; the rest showed nothing. DECISIONS.md, "This week's defence and
    game script"."""
    from ..teams import normalize_team
    from .schedule import _allowed

    rule = (cfg.raw.get("roster") or {}).get("game_context") or {}
    out: dict[tuple[str, str], tuple[float, str]] = {}
    if not rule or history is None or history.empty:
        return out
    k = float((cfg.raw["roster"].get("schedule") or {}).get("allowed_k", 6.0))
    games = None
    for pos, w in rule.items():
        a, b = float((w or {}).get("allowed", 0.0)), float((w or {}).get("spread", 0.0))
        allowed = {}
        if a:
            if games is None:
                g = games_frame(cfg)
                games = g[g["game_type"] == "REG"].assign(team=lambda x: x["team"].map(normalize_team),
                                                          opponent=lambda x: x["opponent"].map(normalize_team))
            allowed = _allowed(history, games, int(snapshot.season), int(snapshot.week), pos, k, 0.5)
        for team, opp in opponents.items():
            t, o = normalize_team(team), normalize_team(opp)
            f, bits = 1.0, []
            if a and o in allowed:
                f_a = float(allowed[o]) ** a
                f *= f_a
                if abs(f_a - 1.0) >= 0.03:
                    bits.append(f"{opp} has given up {'more' if f_a > 1 else 'less'} than most to {pos}s "
                                f"({f_a - 1:+.0%})")
            if b and t in SPREADS:
                f_b = float(np.exp(b * SPREADS[t] / 7.0))
                f *= f_b
                if abs(f_b - 1.0) >= 0.02:
                    bits.append(f"{'underdog' if SPREADS[t] < 0 else 'favourite'} by {abs(SPREADS[t]):g}: "
                                f"{'trailing teams throw more' if SPREADS[t] < 0 else 'leading teams throw less'} "
                                f"({f_b - 1:+.0%})")
            if f != 1.0:
                out[(t, pos)] = (f, "; ".join(bits))
    return out


def _implied_scale(snapshot: LeagueSnapshot, cfg: Config, allow_network: bool) -> tuple[dict[str, float], str]:
    """Team -> (this week's implied total / trailing implied total)."""
    from ..teams import normalize_team

    SPREADS.clear()
    IMPLIED.clear()
    games = games_frame(cfg)
    hist = games[
        (games["season"] < snapshot.season)
        | ((games["season"] == snapshot.season) & (games["week"] < snapshot.week))
    ].dropna(subset=["team_implied_total"])
    trailing = (
        hist.sort_values(["season", "week"]).groupby("team")["team_implied_total"]
        .apply(lambda s: float(s.tail(6).mean()))
    )
    try:
        lines = get_lines(snapshot.season, snapshot.week, cfg, allow_network=allow_network)
        rows = lines_to_team_rows(lines)
        this_week = rows.set_index("team")["team_implied_total"].dropna()
        SPREADS.update({normalize_team(t): float(v)
                        for t, v in rows.set_index("team")["team_spread"].dropna().items()})
        IMPLIED.update({normalize_team(t): float(v) for t, v in this_week.items()})
        source = lines.describe()
    except Exception as exc:  # noqa: BLE001
        log.warning("no lines for implied-total scaling: %s", exc)
        return {}, f"unavailable ({exc})"
    scale = {}
    for team, implied in this_week.items():
        base = trailing.get(team)
        if base and base > 0:
            scale[team] = float(np.clip(implied / base, 0.7, 1.3))
    return scale, source


def fit_platform_weight(cfg: Config, history: pd.DataFrame) -> tuple[float, int]:
    """How far our model's number moves toward the platform's: least squares on
    this league's logged healthy players (both numbers are if-he-plays) against
    the points they scored, shrunk toward ``platform_projection_weight`` with
    ``platform_weight_prior_games`` of weight, and the prior alone below
    ``platform_weight_min_games``. Returns (weight, graded player-weeks)."""
    conf = cfg.raw["roster"]
    prior = float(conf.get("platform_projection_weight", 0.5))
    k = float(conf.get("platform_weight_prior_games", 300))
    need = int(conf.get("platform_weight_min_games", 150))
    path = cfg.results_dir / "skill_log.parquet"
    if not path.exists() or history is None or history.empty:
        return prior, 0
    from . import deadlines
    log_ = deadlines.read(path, cfg)
    if not {"model_projection", "platform_projection", "nfl_id"} <= set(log_.columns):
        return prior, 0
    log_ = log_[(log_["status"].fillna("") == "") & log_["platform_projection"].notna()
                & (log_["platform_projection"] > 0) & log_["model_projection"].notna() & log_["nfl_id"].notna()]
    actual = history[["player_id", "season", "week", "fantasy_points_ppr"]].rename(columns={"player_id": "nfl_id"})
    j = log_.merge(actual, on=["nfl_id", "season", "week"], how="inner")
    n = len(j)
    if n < need:
        return prior, n
    m, p, y = (j["model_projection"].to_numpy(float), j["platform_projection"].to_numpy(float),
               j["fantasy_points_ppr"].to_numpy(float))
    den = float(((p - m) ** 2).sum())
    if den <= 0:
        return prior, n
    fit = min(max(float(((y - m) * (p - m)).sum()) / den, 0.0), 1.0)
    return (n * fit + k * prior) / (n + k), n


def team_share(table: pd.DataFrame, history: pd.DataFrame, back: dict[str, tuple[float, float]],
               season: int, week: int, conf: dict) -> dict[str, float]:
    """This week's volume multiplier for each player in a position group
    (``team_share.positions``): the team's usual total for the group (its last
    ``games`` games) over what the players expected to play this week are
    projected for together, to the position's ``power``, capped at +-``cap``. When a
    receiver is out, the ones left take his targets in proportion to their own
    roles; when the group is projected for more than the team throws them,
    each is trimmed. Measured on 2022-2025 (DECISIONS.md, "A team's targets
    are shared")."""
    from ..teams import normalize_team

    rule = conf.get("team_share") or {}
    positions = rule.get("positions") or []
    if not positions or table.empty or history.empty:
        return {}
    # ``power`` is one number or a position -> power map (WR 0.3, RB 0.5).
    powers = rule.get("power", 0.5)
    cap, n_games = float(rule.get("cap", 0.3)), int(rule.get("games", 8))
    inactive = int(conf.get("inactive_weeks", 4))
    prior = history[((history["season"] < season) | ((history["season"] == season) & (history["week"] < week)))
                    & history["position"].isin(positions)]
    exp = prior["total_fantasy_points_exp"].fillna(prior["fantasy_points_ppr"])
    totals = (prior.assign(_exp=exp, _team=prior["team"].map(normalize_team))
              .groupby(["_team", "position", "season", "week"])["_exp"].sum().reset_index()
              .sort_values(["season", "week"]))
    usual = totals.groupby(["_team", "position"])["_exp"].apply(lambda s: s.tail(n_games).mean() if len(s) >= 4 else np.nan)
    out: dict[str, float] = {}
    t = table[table["position"].isin(positions) & table["vol"].notna()]
    t = t[[weeks_since(r, season, week) <= inactive for _i, r in t.iterrows()]]
    # Who plays now, as the measurement counted it (the receivers who took
    # the field): those in his team's last game, and teammates the league
    # lists who have played for the team this season (one back from a miss).
    cur = history[(history["season"] == season) & (history["week"] < week)]
    cur = cur.assign(_team=cur["team"].map(normalize_team))
    last_week = cur.groupby("_team")["week"].max()
    in_last = set(zip(cur["_team"], cur["week"], cur["player_id"]))
    this_season = set(zip(cur["_team"], cur["player_id"]))
    keep = [((r.team, last_week.get(r.team, -1), r.player_id) in in_last)
            or (r.player_id in back and (r.team, r.player_id) in this_season) for r in t.itertuples()]
    t = t[keep]
    for (team, pos), g in t.groupby(["team", "position"]):
        total = usual.get((team, pos), np.nan)
        present = np.array([back.get(pid, (1.0, 1.0))[0] for pid in g["player_id"]])
        projected = float((g["vol"].to_numpy() * present).sum())
        if not np.isfinite(total) or projected <= 0:
            continue
        power = float(powers.get(pos, 0.5)) if isinstance(powers, dict) else float(powers)
        factor = float(np.clip(total / projected, 1 - cap, 1 + cap) ** power)
        for pid in g["player_id"]:
            out[pid] = factor
    return out


def season_loss_counts(players: list[PlayerRow], history: pd.DataFrame, season: int,
                       week: int) -> dict[str, tuple[int, int, int | None]]:
    """Per skill player on a team (by league id, matched to nflverse via
    ``nfl_id``): the games he has played this season, his team's games, and
    his games last season (None: none) -- what
    :func:`futures.season_loss_inputs` reads."""
    from ..teams import normalize_team

    team_weeks, played_weeks = games_missed(history, season, week)
    prev = history[history["season"] == season - 1].groupby("player_id").size() \
        if not history.empty else pd.Series(dtype=int)
    out = {}
    for p in players:
        nid = getattr(p, "nfl_id", None)
        if p.position not in SKILL or not p.team or nid is None:
            continue
        tw = team_weeks.get(normalize_team(p.team))
        if tw:
            g = prev.get(str(nid))
            out[p.player_id] = (len(played_weeks.get(str(nid), set())), len(tw), int(g) if g is not None else None)
    return out


def practice_reports(season: int, week: int, cfg: Config, allow_network: bool) -> dict[str, str]:
    """nflverse id -> his last practice this week ("DNP", "Limited", "Full"),
    for players whose final report -- the one that carries a game status --
    is out. Practice alone before then is a partial week."""
    path = cfg.raw_dir / f"injuries_{int(season)}.parquet"
    if allow_network:
        from ..data.nflverse import load_injuries

        inj = load_injuries(season, cfg)
    elif path.exists():
        inj = pd.read_parquet(path)
    else:
        return {}
    if inj is None or inj.empty or "practice_status" not in inj.columns:
        return {}
    wk = inj[(inj["week"] == int(week)) & inj["report_status"].isin(["Questionable", "Doubtful", "Out"])]
    if "date_modified" in wk.columns:
        wk = wk.sort_values("date_modified")
    out = {}
    for gid, prac in zip(wk["gsis_id"], wk["practice_status"]):
        text = str(prac or "")
        tag = "DNP" if "Did Not" in text else "Limited" if "Limited" in text else "Full" if "Full" in text else ""
        if gid and tag:
            out[str(gid)] = tag
    return out


def _play_probability(player: PlayerRow, cfg: Config) -> float:
    """Chance the player suits up this week: from his injury tag and last
    practice, moved toward FantasyPros' chance as far as it has earned
    (:mod:`.play_odds`)."""
    from . import play_odds

    from . import prop_presence

    ours = tag_probability(player, cfg)
    if 0.0 < ours < 1.0 and player.fp_play is not None:
        ours = play_odds.blend(ours, player.fp_play)
    return prop_presence.adjust(ours, getattr(player, "prop_lines", None))


def tag_probability(player: PlayerRow, cfg: Config) -> float:
    """Chance the player suits up this week, from his injury tag."""
    conf = cfg.raw["roster"]
    if player.is_out:
        return 0.0
    if player.status in ("DOUBTFUL", "D"):
        return float(conf["doubtful_play_probability"])
    if player.is_questionable:
        by = (conf.get("questionable_by_practice") or {})
        row = by.get(player.position, by.get("default")) if player.practice else None
        if row and player.practice in row:
            return float(row[player.practice])
        q = conf["questionable_play_probability"]
        if isinstance(q, dict):
            return float(q.get(player.position, q.get("default", 0.72)))
        return float(q)
    return 1.0


def _status_adjust(mean: float, sd: float, player: PlayerRow, cfg: Config) -> tuple[float, float]:
    """Scale a projection by the chance the player actually plays."""
    p = _play_probability(player, cfg)
    if p <= 0.0:
        return 0.0, 0.0
    if p >= 1.0:
        return mean, sd
    # Mixture of "plays" (mean, sd) and "does not" (0, 0).
    mix_mean = p * mean
    mix_var = p * (sd ** 2 + mean ** 2) - mix_mean ** 2
    return mix_mean, float(np.sqrt(max(mix_var, 0.0)))


# ---------------------------------------------------------------------------
# The next man up
# ---------------------------------------------------------------------------
def _absence(player: PlayerRow, sits: bool, cfg: Config) -> tuple[float, float, str]:
    """(this week, rest of season) weight that the player is missing, and how
    to say it. A bye is not an absence: his role is waiting for him."""
    if player.on_bye:
        return 0.0, 0.0, ""
    status = player.status
    if status in LONG_TERM_OUT_STATUSES:
        if status.startswith("SUSP"):
            label = "is suspended"
        elif status.startswith("PUP"):
            label = "is on the PUP list"
        elif status == "NFI":
            label = "is on the NFI list"
        else:
            label = "is on IR"
        return 1.0, (1.0 if player.reported_share is None else 1.0 - float(player.reported_share)), label
    # A reported timeline ("out 6-10 weeks", season-ending) says how much of
    # the rest of the season he misses; without one, an out tag is read as
    # a short absence.
    missed = 1.0 - float(player.reported_share) if player.reported_share is not None else 0.3
    if status in OUT_STATUSES:
        return 1.0, missed, "is out"
    if sits:
        return 1.0, missed, "is not expected to play"
    p = _play_probability(player, cfg)
    if p < 1.0:
        label = "is doubtful" if status in ("DOUBTFUL", "D") else "is questionable"
        return 1.0 - p, 0.5 * (1.0 - p) * 0.3, label
    return 0.0, 0.0, ""


def next_man_up(
    players: list[PlayerRow],
    mapping: dict[str, str],
    table: pd.DataFrame,
    sits: set[str],
    season: int,
    week: int,
    cfg: Config,
    snaps: pd.DataFrame | None = None,
    rest: dict[str, float] | None = None,
) -> dict[str, tuple[float, float, str]]:
    """Opportunity inherited from absent teammates: platform id ->
    (extra volume this week, extra volume rest of season, reason).
    ``snaps`` (``depth.prepare``d snap counts) set each backup's share by how
    much of his position's other snaps he already had. ``rest``, if given,
    receives the further volume each would inherit if the questionable starter
    ahead of him (``PlayerRow.behind``) is ruled out.

    When a regular misses a game, the teammate at his position with the most
    opportunity takes over part of the gap between them. Measured on every
    first game of an absence 2021-2025: the next-man-up running back
    averaged 13.9 points against 10.7 for backs projected the same with no
    absence, and scored 20+ a quarter of the time. The share of the gap that
    predicts his first game best (squared error, each season held out in
    turn) is ~0.55 for RBs, ~0.6 for QBs, ~0.35 for TEs (``next_man_up`` in
    the config); receivers spread a missing WR's targets too thinly to help
    any one of them, so they get none.
    """
    conf = cfg.raw["roster"]
    takeover = {k: float(v) for k, v in (conf.get("next_man_up") or {}).items()}
    inactive_weeks = int(conf.get("inactive_weeks", 4))
    if table.empty or not takeover:
        return {}
    by_id = table.set_index("player_id")
    team_of: dict[str, str] = {}
    platform_of: dict[str, PlayerRow] = {}
    blocked: set[str] = set()      # cannot inherit: missing, or likely missing
    absent: dict[tuple[str, str], list[tuple[float, float, float, str, str, str]]] = {}
    for p in players:
        if p.position not in SKILL:
            continue
        nid = mapping.get(p.player_id)
        if nid is None:
            continue
        if p.team:
            team_of[nid] = p.team
        platform_of[nid] = p
        w_week, w_ros, label = _absence(p, p.player_id in sits, cfg)
        if w_week > 0 or w_ros > 0:
            blocked.add(nid)
        if (w_week <= 0 and w_ros <= 0) or not p.team or nid not in by_id.index:
            continue
        row = by_id.loc[nid]
        # Long gone: his work was redistributed weeks ago and is already in
        # everyone else's recent numbers.
        if weeks_since(row, season, week) > inactive_weeks:
            continue
        absent.setdefault((p.team, p.position), []).append(
            (w_week, w_ros, float(row["vol"]), p.name, label, p.player_id))

    out: dict[str, tuple[float, float, str]] = {}
    rest = {} if rest is None else rest
    fits = depth.load()
    for (team, pos), missing in absent.items():
        share = takeover.get(pos, 0.0)
        if share <= 0:
            continue
        pool = by_id[by_id["position"] == pos]
        best_nid, best_vol, best_key = None, -1.0, None
        for nid, row in pool.iterrows():
            if team_of.get(nid, row["team"]) != team or nid in blocked:
                continue
            if weeks_since(row, season, week) > inactive_weeks:
                continue
            # The teammate with the most work: the share he inherits was
            # measured on who actually took the snaps, and a depth chart can
            # lag them (Miami listed Jaylen Wright ahead of Ollie Gordon II
            # while Gordon had the backfield).
            if best_key is None or float(row["vol"]) > best_vol:
                best_nid, best_vol, best_key = nid, float(row["vol"]), True
        heir = platform_of.get(best_nid) if best_nid is not None else None
        if heir is None:
            continue
        gap_week = sum(w * max(0.0, v - best_vol) for w, _r, v, _n, _l, _i in missing)
        gap_ros = sum(r * max(0.0, v - best_vol) for _w, r, v, _n, _l, _i in missing)
        if gap_week <= 0 and gap_ros <= 0:
            continue
        lead = max(missing, key=lambda m: m[0] * m[2])
        # How much of the job he gets depends on who else is there: his share
        # of the position's other snaps (a lone backup takes most of it, one
        # of three takes little). See depth.py and next_man_up.json.
        why = f"next man up: {lead[3]} {lead[4]}"
        conc = None
        if snaps is not None and not snaps.empty and pos in fits:
            conc = depth.concentration(snaps, season, week, team, pos, str(by_id.loc[best_nid, "player_display_name"]),
                                       lead[3])
        if conc is not None:
            share = depth.share(pos, conc, share, fits)
            heir.backfield_share, heir.takeover_share = round(conc, 3), round(share, 3)
            why += f", and {conc:.0%} of his team's other {pos} snaps have been his"
        out[heir.player_id] = (share * gap_week, share * gap_ros, why)
        # The starter most in doubt: the rest of his work, if he is ruled out.
        doubt = max((m for m in missing if 0.0 < m[0] < 1.0), key=lambda m: m[0] * m[2], default=None)
        if doubt is not None and doubt[2] > best_vol:
            heir.behind = doubt[5]
            rest[heir.player_id] = share * (1.0 - doubt[0]) * (doubt[2] - best_vol)
    return out


def _season_snaps(season: int, cfg: Config, allow_network: bool) -> pd.DataFrame | None:
    """This season's snap counts, ready for :func:`depth.concentration`: from
    the cache when offline, else through the loader (re-pulled when stale)."""
    path = cfg.raw_dir / f"snap_counts_{season}.parquet"
    try:
        if allow_network:
            from ..data.nflverse import load_snap_counts

            frame = load_snap_counts([season], cfg)
        elif path.exists():
            frame = pd.read_parquet(path)
        else:
            return None
    except Exception as exc:  # noqa: BLE001 - snaps refine the next man up; never block a projection
        log.warning("snap counts unavailable: %s", exc)
        return None
    if frame is None or frame.empty:
        return None
    if "game_type" in frame.columns:
        frame = frame[frame["game_type"] == "REG"]
    from ..teams import normalize_team_series

    frame = frame.assign(team=normalize_team_series(frame["team"]))
    return depth.prepare(frame)


def _opponents(snapshot: LeagueSnapshot, cfg: Config) -> dict[str, str]:
    """NFL team -> this week's opponent."""
    try:
        games = games_frame(cfg)
    except Exception as exc:  # noqa: BLE001 - correlations degrade to none
        log.warning("no schedule for opponents: %s", exc)
        return {}
    wk = games[(games["season"] == snapshot.season) & (games["week"] == snapshot.week)]
    return dict(zip(wk["team"], wk["opponent"]))


def next_in_line(members: list[PlayerRow]) -> list[PlayerRow]:
    """A position group in order: the lead by season value; then a backup
    already standing in for an absent starter (chosen on the work he is
    getting); then the rest in depth-chart order where it is known (a No. 3
    is not the handcuff because he once had the job), else by value."""
    value = lambda q: float(q.ros_value if q.ros_value is not None else (q.projection or 0.0))  # noqa: E731
    ranked = sorted(members, key=lambda q: -value(q))
    if len(ranked) < 2:
        return ranked
    standing_in = lambda q: float(q.inherited_ros or 0.0) > 0 or q.takeover_share is not None  # noqa: E731
    rest = sorted(ranked[1:], key=lambda q: (not standing_in(q), q.depth_order is None, q.depth_order or 0,
                                              -value(q)))
    return [ranked[0], *rest]


def attach_depth(players: list[PlayerRow], orders: dict[tuple[str, str, str], int]) -> int:
    """Set each QB/RB/TE's depth-chart order where Sleeper has him on the same
    team at the same position. Returns how many were matched."""
    from ..teams import normalize_team
    from .players import normalize_name

    n = 0
    for p in players:
        p.depth_order = None
        if p.team and p.position in ("QB", "RB", "TE"):
            p.depth_order = orders.get((normalize_team(p.team), p.position, normalize_name(p.name)))
            n += p.depth_order is not None
    return n


def assign_roles(players: list[PlayerRow]) -> None:
    """Depth-chart role per player -- QB, RB1, RB2, WR1..., TE -- by healthy
    per-game projection among his NFL teammates in the player pool; behind the
    lead, QBs, RBs and TEs follow the real depth chart where it is known."""
    groups: dict[tuple[str, str], list[PlayerRow]] = {}
    for p in players:
        if p.position in ("DST", "K"):
            p.role = p.position
        elif p.position in SKILL and p.team:
            groups.setdefault((p.team, p.position), []).append(p)
    for (_team, pos), members in groups.items():
        if pos in ("QB", "RB", "TE"):
            members = next_in_line(members)
        else:
            members.sort(key=lambda q: -float(q.ros_value if q.ros_value is not None else (q.projection or 0.0)))
        for rank, p in enumerate(members, start=1):
            if pos in ("QB", "TE"):
                p.role = pos if rank == 1 else f"{pos}{rank}"
            else:
                p.role = f"{pos}{rank}"


def games_missed(history: pd.DataFrame, season: int, week: int) -> tuple[dict[str, list[int]], dict[str, set[int]]]:
    """This season before ``week``: the weeks each team played, and the
    weeks each player played -- enough to count how many of his team's
    games in a row a player has missed."""
    from ..teams import normalize_team

    cur = history[(history["season"] == season) & (history["week"] < week)]
    if cur.empty:
        return {}, {}
    team_weeks = {normalize_team(t): sorted(set(int(w) for w in g))
                  for t, g in cur.groupby("team")["week"]}
    played = {str(pid): set(int(w) for w in g) for pid, g in cur.groupby("player_id")["week"]}
    return team_weeks, played


def _missed_in_a_row(team_weeks: list[int], played: set[int]) -> int:
    n = 0
    for w in reversed(team_weeks):
        if w in played:
            break
        n += 1
    return n


def _return_note(p: PlayerRow, week: int) -> str:
    """What the return model reads for a player who is out, for his card:
    the injury, his last practice, the games missed, and the chance he plays
    each of his next games (byes after the next one are not counted here; the
    season simulation counts them)."""
    from . import return_model

    try:
        ahead = list(range(week + 1, 19)) if p.on_bye else list(range(week, 19))
        c, targets, _certain = return_model.checkpoint(p, week, ahead)
        if not targets:
            return ""
        by = return_model.back_by(c, targets[:4])
    except Exception:  # noqa: BLE001 - a note; the simulation draws it regardless
        return ""
    what = [c["injury"]] if c["injury"] not in ("unknown", "other") else []
    if c["practice"] != "none":
        what.append({"dnp": "did not practise", "limited": "limited in practice", "full": "practised in full"}[c["practice"]]
                    + (" last week" if c["stale"] else ""))
    if c["reserve"]:
        what.append("on a reserve list")
    if c["again"]:
        what.append("the same injury as earlier this season")
    missed = int(p.games_missed or 0)
    if missed:
        what.append(f"{missed} game{'s' if missed != 1 else ''} missed")
    later = f", {by[2]:.0%} by week {targets[2]}" if len(by) > 2 else ""
    return (f"injury report ({', '.join(what) or 'tagged out'}): {by[0]:.0%} to play in week {targets[0]}{later}, "
            "read off how players in his spot have returned since 2016")


def _back_signal(row, ros: float) -> str:
    """A teammate back from an absence: his season value with the games that
    teammate missed read down, against without."""
    who = row.get("back_from")
    if not isinstance(who, str) or not who:
        return ""
    try:
        cut = (float(row["vol_before_back"]) - float(row["vol_ros"])) * float(row["eff"])
    except (KeyError, TypeError, ValueError):
        return ""
    if not np.isfinite(cut) or cut < 0.3:
        return ""
    words = [w for w in who.split() if w.rstrip(".").upper() not in ("JR", "SR", "II", "III", "IV", "V")]
    last = (words or [who])[-1]
    week = row.get("back_week")
    if week is not None and np.isfinite(float(week)) and float(week) < 0.5:
        # Out (or likely out) this week: this week's projection keeps the
        # work he left; the season value expects him back for part of it.
        return (f"{who} is out this week but expected back later: for the rest of the season the games "
                f"{last} missed count for less ({ros + cut:.1f} -> {ros:.1f} a game; this week unchanged)")
    return (f"{who} is back: the games {last} missed count for less "
            f"({ros + cut:.1f} -> {ros:.1f} a game)")


def _moved_signal(row) -> str:
    """A new team: how far his old role was discounted."""
    old = row.get("old_team")
    if not isinstance(old, str) or not old:
        return ""
    try:
        now = float(row["vol_before_back"]) if pd.notna(row.get("vol_before_back")) else float(row["vol"])
        before, games = float(row["vol_all_teams"]), int(row["team_games"])
        eff = float(row["eff"])
    except (KeyError, TypeError, ValueError):
        return ""
    if not (np.isfinite(now) and np.isfinite(before)) or abs(before - now) * eff < 0.3:
        return ""
    return (f"new team: {games} game{'s' if games != 1 else ''} for {row['team']} so far, so his {old} "
            f"role counts for less ({before * eff:.1f} -> {now * eff:.1f} a game)")


def _trend_signal(row) -> str:
    """Opportunity over his last two games against the games before them."""
    try:
        recent, before = float(row["recent_exp"]), float(row["prior_exp"])
    except (KeyError, TypeError, ValueError):
        return ""
    if not (np.isfinite(recent) and np.isfinite(before)):
        return ""
    if recent >= 1.4 * before and recent - before >= 3.0:
        return f"opportunity up: {recent:.1f} expected pts/game over his last 2 vs {before:.1f} before"
    if recent <= 0.65 * before and before - recent >= 3.0:
        return f"opportunity down: {recent:.1f} expected pts/game over his last 2 vs {before:.1f} before"
    return ""


def _collapse_factor(row, p: PlayerRow, ros: float, conf: dict) -> float:
    """The share of his season value to keep when his opportunity has
    collapsed: last two games under ``below`` of the games before, by 3+
    expected points a game, at the configured positions and value."""
    rule = conf.get("usage_collapse") or {}
    if p.position not in rule.get("positions", []) or ros < float(rule.get("min_value", 0.0)):
        return 1.0
    if p.is_out or p.is_long_term_out:
        return 1.0                    # an injury, not a lost job: the absence is simulated
    try:
        recent, before = float(row["recent_exp"]), float(row["prior_exp"])
    except (KeyError, TypeError, ValueError):
        return 1.0
    if not (np.isfinite(recent) and np.isfinite(before)) or before - recent < 3.0:
        return 1.0
    return float(rule.get("factor", 1.0)) if recent < float(rule.get("below", 0.0)) * before else 1.0


#: A player back from a long absence keeps his history's level when the platform
#: projects him at least this share of it (a return from injury, not a lost job).
RETURN_SHARE = 0.6


def project_snapshot(
    snapshot: LeagueSnapshot,
    cfg: Config | None = None,
    rankings=None,
    allow_network: bool = True,
    history: pd.DataFrame | None = None,
    now=None,
) -> ProjectionReport:
    """Fill ``projection``/``projection_sd``/``ros_value`` on every player in
    place, and lock in the scores of games already played."""
    cfg = cfg or get_config()
    conf = cfg.raw["roster"]
    report = ProjectionReport()

    history = load_history(cfg) if history is None else history
    from . import idle

    history = idle.with_idle_games(history, cfg, int(snapshot.season), int(snapshot.week), allow_network)
    sds = sd_table(history, cfg)
    scale, report.line_source = _implied_scale(snapshot, cfg, allow_network)
    damping = float(conf["vegas_damping"])
    try:
        w_platform, report.platform_games = fit_platform_weight(cfg, history)
    except Exception as exc:  # noqa: BLE001 - fall back to the prior
        log.warning("platform weight fit failed: %s", exc)
        w_platform, report.platform_games = float(conf["platform_projection_weight"]), 0
    report.platform_weight = w_platform
    inactive_weeks = int(conf.get("inactive_weeks", 4))
    long_gone_weeks = int(conf.get("long_gone_weeks", 18))
    first_known = int(history["season"].min()) if not history.empty else snapshot.season

    # nflverse index for name matching: newest team per player.
    latest = history.sort_values(["season", "week"]).groupby("player_id").tail(1)
    from ..teams import normalize_team as _team

    last_team = {str(k): _team(str(v)) for k, v in zip(latest["player_id"], latest["team"]) if v} \
        if "team" in latest else {}
    index = build_index(latest[["player_id", "player_display_name", "position", "team"]])
    players = snapshot.all_players()
    from ..data import news

    for p in players:
        if p.signing_odds is not None and (not p.unsigned or
                (not p.on_bye and 0 < (p.platform_projection or 0) <= PLATFORM_MAX.get(p.position, 60))):
            news.clear_signing(p)
    matched = match_players([p for p in players if p.position in SKILL], index)
    report.unmatched = matched.unmatched
    # The platform knows who plays where before the box scores do.
    current_teams = {matched.mapping[p.player_id]: p.team for p in players
                     if p.team and p.player_id in matched.mapping}
    # A free agent the news has close to signing plays for his new team (or
    # one not yet named), not his old one (``data.news``).
    for p in players:
        if p.signing_odds is not None and p.player_id in matched.mapping:
            pid = matched.mapping[p.player_id]
            if news.has_debuted(p, snapshot, cfg, history[history.player_id == pid], now):
                news.clear_signing(p)
            else:
                current_teams[pid] = p.signing_team or FREE_AGENT
    pos_mean = history.groupby("position")["fantasy_points_ppr"].mean() if not history.empty else pd.Series(dtype=float)

    # D/ST and K from the streaming model.
    dst_rows: dict[str, pd.Series] = {}
    k_rows: dict[str, pd.Series] = {}
    if rankings is not None:
        if rankings.dst is not None and not rankings.dst.empty:
            dst_rows = {r.team: r for r in rankings.dst.itertuples()}
        if rankings.kicker is not None and not rankings.kicker.empty:
            k_rows = {r.team: r for r in rankings.kicker.itertuples()}
    # A team's kicking line belongs to the kicker who has been kicking for it.
    # The platform can list a second kicker on the team (ESPN listed Justin
    # Tucker on the Chiefs behind Harrison Butker), who would otherwise be
    # handed Butker's line. Only where the kicker kicking is himself listed on
    # that team and not out: a team that has replaced him (released, or hurt)
    # keeps the line for whoever it lists.
    k_backups = _backup_kickers(players, k_rows)
    # Units on bye this week are not in this week's rankings: their season
    # value comes from next week's (``rankings.*_next``).
    # A D/ST's or kicker's season level: this week's line blended with his
    # points so far (roster.unit_level), not this week's matchup alone.
    from . import unit_level

    unit_conf = unit_level.conf(cfg)
    try:
        unit_pts = unit_level.season_points(cfg, int(snapshot.season), int(snapshot.week))
    except Exception as exc:  # noqa: BLE001 - the line alone, as before
        log.warning("D/ST and K season levels from the line alone: %s", exc)
        unit_pts = {}
    next_rows: dict[tuple[str, str], pd.Series] = {}
    for pos, attr in (("DST", "dst_next"), ("K", "kicker_next")):
        frame = getattr(rankings, attr, None) if rankings is not None else None
        if frame is not None and not frame.empty:
            next_rows.update({(pos, r.team): r for r in frame.itertuples()})

    active = [p for t in snapshot.teams for p in t.roster
              if p.team and not p.on_bye and not p.in_ir_slot and p.position in SKILL]
    projected = [p for p in active if (p.platform_projection or 0) > 0]
    platform_covers = len(active) >= 20 and len(projected) / len(active) >= 0.8

    # A platform projection of exactly zero, for a player on an NFL team and
    # not on bye, is the platform saying he will not play THIS week --
    # suspended, on the commissioner's exempt list, a doubtful tag it has
    # already resolved. ESPN has no status for some of these (it listed Josh
    # Jacobs, exempt, as DAY_TO_DAY), so the zero is the signal. It is trusted
    # only when the platform projects nearly everyone, so an unpopulated feed
    # cannot bench a whole roster. It says nothing about the rest of the
    # season, so rest-of-season value is kept.
    # His last practice, once the final injury report is out: a questionable
    # player who practised fully plays far more often than one who did not.
    try:
        practiced = practice_reports(int(snapshot.season), int(snapshot.week), cfg, allow_network)
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("practice reports unavailable: %s", exc)
        practiced = {}
    for p in players:
        nid = matched.mapping.get(p.player_id)
        p.practice = practiced.get(str(nid), "") if nid is not None else ""
    sits = {
        p.player_id for p in players
        if p.platform_projection is not None and p.platform_projection <= 0 and platform_covers
        and bool(p.team) and not p.on_bye and not p.in_ir_slot
    }
    # Who is playing: a teammate back from an absence takes his work back
    # (``_returning``), at his chance of playing this week and his share of
    # the rest of the season -- the same reading of tags as the next man up.
    back: dict[str, tuple[float, float]] = {}
    for p in players:
        nid = matched.mapping.get(p.player_id)
        if nid is not None and p.position in SKILL:
            w_week, w_ros, _label = _absence(p, p.player_id in sits, cfg)
            back[nid] = (1.0 - w_week, 1.0 - w_ros)
    # The real depth chart decides who is next in line behind a lead (and,
    # with this week's news, who starts at quarterback, just below).
    from ..data import sleeper

    try:
        report.depth_matched = attach_depth(players, sleeper.depth_orders(cfg, allow_network))
    except Exception as exc:  # noqa: BLE001 - a bonus source; without it the order is by value
        log.warning("Sleeper depth charts unavailable: %s", exc)
    # This week's starting quarterbacks are judged on their starts: a cameo
    # (a kneel-down, mop-up, relief) read as a full game halved a new
    # starter's volume. Replayed 2022-2025 on starters with one in their
    # window: RMSE 7.67 -> 7.37, better in all four seasons (DECISIONS.md,
    # "Cameo games for a new starter").
    from . import qb_change

    cameos: dict[str, int] = {}
    table_history = history
    if (qb_change.conf(cfg) or {}).get("drop_cameos", True):
        try:
            starting = {nid for nid, _name in qb_change.this_weeks_starters(players, matched.mapping).values()}
            gone = qb_change.cameo_games(qb_change.passing(cfg, int(snapshot.season)), starting,
                                         int(snapshot.season), int(snapshot.week), int(conf.get("long_games", 17)))
            if not gone.empty:
                cameos = gone["player_id"].value_counts().to_dict()
                idx = pd.MultiIndex.from_frame(history[["player_id", "season", "week"]])
                table_history = history[~idx.isin(pd.MultiIndex.from_frame(gone[["player_id", "season", "week"]]))]
        except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
            log.warning("quarterback cameo games kept: %s", exc)
    table = player_table(table_history, snapshot.season, snapshot.week, cfg, teams=current_teams, back=back)
    by_id = table.set_index("player_id") if not table.empty else pd.DataFrame()
    for p in players:
        p.takeover_share = p.backfield_share = None
        p.behind = p.if_lead_out = p.if_lead_out_sd = None
    if_out: dict[str, float] = {}
    heirs = next_man_up(players, matched.mapping, table, sits, snapshot.season, snapshot.week, cfg,
                        snaps=_season_snaps(int(snapshot.season), cfg, allow_network), rest=if_out)
    try:
        shares = team_share(table, history, back, int(snapshot.season), int(snapshot.week), conf)
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("team share unavailable: %s", exc)
        shares = {}
    usage = recent_usage(history, snapshot.season, snapshot.week)
    # Each player's own range (outcome.spread_factor): his style over his
    # last 17 games, the last two seasons and this one.
    try:
        style = style_features(history[(history["season"] >= int(snapshot.season) - 2)
                                       & ((history["season"] < int(snapshot.season))
                                          | (history["week"] < int(snapshot.week)))])
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("player style unavailable: %s", exc)
        style = pd.DataFrame()
    # Snap share as an early sign of a role change (snaps.py).
    try:
        from . import snaps as snap_mod

        snap_sig = snap_mod.signals(snap_mod.join(history[history["season"] == int(snapshot.season)],
                                                  snap_mod.load(cfg, int(snapshot.season), allow_network)),
                                    int(snapshot.season), int(snapshot.week), current_teams)
        snap_f = snap_mod.factors(snap_sig, cfg)
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("snap-share signals unavailable: %s", exc)
        snap_f = {}
    # This week's opponent and game script (game_context).
    try:
        context = game_context(snapshot, cfg, history, _opponents(snapshot, cfg))
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("game context unavailable: %s", exc)
        context = {}
    # Rain and wind at kickoff (weather_skill), for games about to start.
    try:
        from . import weather_skill

        weather = weather_skill.factors(snapshot, cfg, allow_network, now=now)
        if weather:
            log.info("weather at kickoff: %s", "; ".join(f"{t} {f:+.0%}" for t, (f, _n) in
                                                          ((t, (v[0] - 1, v[1])) for t, v in sorted(weather.items()))))
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("weather at kickoff unavailable: %s", exc)
        weather = {}
    # A clearly worse quarterback this week, for his receivers (qb_change).
    from . import qb_change

    try:
        new_qb = qb_change.factors(players, matched.mapping, history, cfg, int(snapshot.season),
                                   int(snapshot.week))
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("quarterback change unavailable: %s", exc)
        new_qb = {}
    team_weeks, played_weeks = games_missed(history, int(snapshot.season), int(snapshot.week))
    # Where our season value has been measured to overreact, defer toward
    # the market (see market_calibration: two early-season cells).
    market_conf = market_calibration.load()
    market_lines = market_calibration.season_lines(history, int(snapshot.season), int(snapshot.week)) \
        if market_conf.get("cells") else {}

    fgb_conf = ((cfg.raw.get("roster") or {}).get("first_game_back")) or {}
    # The injury reports behind the return model: when a player who is out
    # plays again is read off his injury, practice and games missed
    # (roster/return_model.py), not the average absence.
    injury_ctxs: dict[str, dict] | None = None
    if (cfg.raw.get("roster") or {}).get("return_model", True):
        try:
            from . import return_model

            if return_model.load() is not None:
                season = int(snapshot.season)
                path = cfg.raw_dir / f"injuries_{season}.parquet"
                if allow_network:
                    from ..data.nflverse import load_injuries

                    inj = load_injuries(season, cfg)
                else:
                    inj = pd.read_parquet(path) if path.exists() else None
                from ..teams import normalize_team as _nt

                teams = {str(matched.mapping[p.player_id]): _nt(p.team) for p in snapshot.all_players()
                         if p.team and p.player_id in matched.mapping}
                injury_ctxs = return_model.contexts(inj, team_weeks, played_weeks, int(snapshot.week), teams)
        except Exception as exc:  # noqa: BLE001 - a refinement; absences are then drawn as before
            log.warning("injury reports for the return model skipped: %s", exc)
    # Returns already confirmed (a suspension or exempt-list stint ending):
    # name -> the week he is back. Only while that week is still to come.
    from .players import normalize_name as _norm_name

    returns = {_norm_name(k): int(v) for k, v in (conf.get("known_returns") or {}).items()}
    # Similar past player-weeks (comps.py): quarterbacks only, as measured.
    from ..teams import normalize_team as _norm_team
    from . import comps

    comp_conf = comps.settings(cfg)
    comp_ids = {}
    for q in players:
        nid = matched.mapping.get(q.player_id)
        if nid and q.position in comp_conf and q.team:
            comp_ids[str(nid)] = (_norm_team(q.team), q.position)
    # On the same games as the model: a starter's cameos left out (replayed
    # with the comparisons blended in: RMSE 7.40 -> 7.20, all four seasons).
    comp_mean = comps.for_week(cfg, table_history, comp_ids, int(snapshot.season), int(snapshot.week)) \
        if comp_ids else {}
    ros_conf = comps.ros_settings(cfg)
    ros_ids = {str(matched.mapping[q.player_id]) for q in players
               if q.position in SKILL and matched.mapping.get(q.player_id)}
    ros_comp = comps.ros_for_week(cfg, ros_ids, int(snapshot.season), int(snapshot.week)) \
        if ros_conf is not None else {}

    signed_at: dict | None = None
    for p in players:
        mean: float | None = None
        model_mean: float | None = None
        sd: float | None = None
        ros: float | None = None
        source = ""
        p.signals = []
        p.usage = ""
        p.inherited_ros = 0.0
        more = 1.0                            # his projection's multiple if the starter ahead of him is out
        p.games_missed = 0
        p.experience = None
        platform_says_sits = p.player_id in sits
        back = returns.get(_norm_name(p.name)) if p.position in SKILL else None
        p.return_week = back if back is not None and back > int(snapshot.week) else None
        if p.reported_note and p.return_week is None:
            p.signals.append(f"{p.reported_note}: the season simulation sits him until then, in place of "
                             "how long absences usually last")
        plat = p.platform_projection
        # A bye has no projection; a feed that shows one anyway has misread
        # its columns (Yahoo once gave % rostered: 95 for a defence on bye).
        if plat is not None and (plat <= 0 or p.on_bye or plat > PLATFORM_MAX.get(p.position, 60.0)):
            plat = None

        if p.position in SKILL:
            nfl_id = matched.mapping.get(p.player_id)
            # An absence in progress: how many of his team's games in a row
            # he has already missed (the simulation lets a long one run long).
            from ..teams import normalize_team

            tw = team_weeks.get(normalize_team(p.team)) if p.team else None
            p.injury_ctx = None if injury_ctxs is None else dict(injury_ctxs.get(str(nfl_id), {}))
            if tw and nfl_id is not None:
                p.games_missed = _missed_in_a_row(tw, played_weeks.get(str(nfl_id), set()))
                if p.return_week is not None:
                    p.signals.append(f"confirmed back in week {p.return_week} (after missing his team's last "
                                     f"{p.games_missed}): the simulation sits him until then, no longer")
                elif p.injury_ctx is not None and (p.status in OUT_STATUSES) and not p.reported_note:
                    note = _return_note(p, int(snapshot.week))
                    if note:
                        p.signals.append(note)
                elif p.games_missed >= 2 and (platform_says_sits or p.is_out or p.is_long_term_out) \
                        and not p.on_bye:
                    p.signals.append(f"has missed his team's last {p.games_missed} games: an absence that has "
                                     "run this long tends to run longer")
            row = by_id.loc[nfl_id] if (nfl_id is not None and not by_id.empty
                                        and nfl_id in by_id.index) else None
            stale = row is not None and weeks_since(row, snapshot.season, snapshot.week) > inactive_weeks
            # No NFL team means not on an NFL roster: an unsigned or retired
            # player cannot play, whatever injury tag he still carries. ESPN
            # lists 240-odd of them in a free-agent pool and projects one;
            # Yahoo tags them NA and keeps their old team.
            unsigned = p.unsigned
            # Gone for more than a season -- a holdout, the reserve/left-squad
            # list, a long suspension -- is not an injury that heals in a few
            # weeks, whatever tag he carries: his old games say nothing about
            # this season. Brandon Aiyuk (last game October 2024, listed OUT)
            # kept an 11.9-a-game value and was recommended as a pickup.
            gone = row is not None and weeks_since(row, snapshot.season, snapshot.week) > long_gone_weeks
            signing = p.signing_odds is not None and row is not None
            if (gone and not unsigned and not signing and p.team and nfl_id is not None and plat is None
                    and not p.status and last_team.get(str(nfl_id)) not in (None, "", _team(p.team))):
                # On a new team after more than a season without a game, seen signing by the news log,
                # and no game or platform projection for it yet: a veteran signed in season, priced as
                # one (``futures.after_signing``) until he plays. Without this, Joe Mixon (last game
                # 2024, signed by Seattle in December 2026) went from his chance of signing straight to
                # nothing or to every week, by how the platform listed him.
                from datetime import UTC, datetime

                clock = now or datetime.now(UTC)
                if signed_at is None:
                    signed_at = news.signed_dates(news.signing_log_path(cfg), clock)
                at = signed_at.get(news.signing_key(p.name, p.position, "signed", p.team, snapshot.season))
                if at is not None:
                    news.price_signing(p, snapshot, cfg, p.team, at, clock)
                    signing = True
            # Back from a long absence: out more than ``inactive_weeks`` with no tag left, and the
            # platform projecting him near his old level, is a return from injury -- his history
            # speaks for the season (Breece Hall, out weeks 4-8 with a quad, read ESPN's cautious
            # 10.9 for his first game back as his season level, against 12.9 from his games).
            # A projection far below his history (a benched starter now a backup) is not.
            hist = float(row["vol"]) * float(row["eff"]) if row is not None and pd.notna(row.get("vol")) \
                and pd.notna(row.get("eff")) else None
            returning = (stale and not gone and plat is not None and hist is not None and hist > 0
                         and float(plat) >= RETURN_SHARE * hist)
            if gone and plat is None and not signing:
                mean, ros, source = 0.0, 0.0, "inactive"
                p.signals.append(f"has not played since {int(row['last_season'])} week "
                                 f"{int(row['last_week'])}: no value until he is back on the field")
            # An injured player on a roster carries a status: he is real and
            # his history still speaks to rest-of-season value (this week is
            # zeroed by the status adjustment). A stale player with no status,
            # or any unsigned one, needs a platform projection to count.
            elif row is not None and (not unsigned or signing) and (not stale or p.status or signing or returning):
                vol, eff = float(row["vol"]), float(row["eff"])
                vol_ros = float(row.get("vol_ros", vol)) if pd.notna(row.get("vol_ros", vol)) else vol
                extra_week, extra_ros, why = heirs.get(p.player_id, (0.0, 0.0, ""))
                first = row.get("first_season")
                if first is not None and np.isfinite(first) and int(first) > first_known:
                    p.experience = int(snapshot.season) - int(first)
                ros = (vol_ros + extra_ros) * eff + outcome.youth_drift(p.experience)
                returned = _back_signal(row, ros)
                if returned:
                    p.signals.append(returned)
                p.inherited_ros = round(extra_ros * eff, 2)
                adj = market_calibration.calibrate(p.position, int(snapshot.week), ros, nfl_id,
                                                   int(snapshot.season), market_lines, market_conf) \
                    if market_lines else None
                if adj is not None:
                    if abs(adj.value - ros) >= 0.3:
                        p.signals.append(f"season value tempered from {ros:.1f} to {adj.value:.1f}: {adj.note}")
                    ros = adj.value
                s = scale.get(p.team, 1.0) if p.team else 1.0
                share = shares.get(nfl_id, 1.0)
                mean = (vol * share + extra_week) * eff * (s ** damping)
                if p.player_id in if_out and vol * share + extra_week > 0:
                    more = 1.0 + if_out[p.player_id] / (vol * share + extra_week)
                if p.player_id in new_qb:
                    mean *= new_qb[p.player_id][0]
                    p.signals.append(new_qb[p.player_id][1])
                if nfl_id is not None and cameos.get(str(nfl_id)):
                    k = cameos[str(nfl_id)]
                    p.signals.append(f"starting: judged on his starts, {k} relief or mop-up appearance"
                                     f"{'s' if k > 1 else ''} left out")
                if str(nfl_id) in snap_f:
                    mean *= snap_f[str(nfl_id)][0]
                    if snap_f[str(nfl_id)][1]:
                        p.signals.append(snap_f[str(nfl_id)][1])
                ctx = context.get((normalize_team(p.team), p.position)) if p.team else None
                if ctx is not None:
                    mean *= ctx[0]
                    if ctx[1]:
                        p.signals.append(ctx[1])
                wx = weather.get(normalize_team(p.team)) if p.team else None
                if wx is not None and p.position in weather_skill.SKILL:
                    mean *= wx[0]
                    if wx[1]:
                        p.signals.append(wx[1])
                if abs(share - 1.0) >= 0.08:
                    work, group = ("backfield work", "backs") if p.position == "RB" else ("targets", "receivers")
                    p.signals.append(f"{'more' if share > 1 else 'less'} of his team's {work} this week: "
                                     f"{'a teammate is out or questionable' if share > 1 else f'the {group} are projected for more than the team gives them'} "
                                     f"({share - 1:+.0%})")
                source = "model"
                # Only worth saying when it moves him: a questionable starter
                # barely shifts his backup, and "+0.0" is noise.
                if why and max(extra_week, extra_ros) * eff >= 0.3:
                    p.signals.append(f"{why} (+{extra_week * eff:.1f} projected)" if extra_week * eff >= 0.3
                                     else f"{why} (+{extra_ros * eff:.1f} a game rest of season)")
                moved = _moved_signal(row)
                if moved:
                    p.signals.append(moved)
                trend = _trend_signal(row)
                if trend:
                    p.signals.append(trend)
                cut = _collapse_factor(row, p, ros, conf)
                if cut < 1.0:
                    p.signals.append(f"season value lowered from {ros:.1f} to {ros * cut:.1f}: his work has "
                                     f"collapsed, and backs like this returned about {cut:.0%} of their value "
                                     "(2022-2025)")
                    ros *= cut
                if nfl_id in usage.index:
                    p.usage = usage_line(usage.loc[nfl_id])
            elif (stale or unsigned) and plat is None:
                # History windows count games played, not time elapsed, so a
                # player who has not taken a snap in two seasons would keep his
                # old average. With nothing current -- no recent game and no
                # platform projection -- he is not playing.
                mean, ros, source = 0.0, 0.0, "inactive"
                if unsigned:
                    p.signals = ["not on an NFL roster: no value until he signs with a team"]
            elif plat is not None:
                mean = float(plat)
                ros = mean
                source = "platform"
            else:
                # Unknown player: a heavily discounted position average.
                mean = 0.5 * float(pos_mean.get(p.position, 8.0)) if len(pos_mean) else 4.0
                ros = mean
                source = "prior"
            comp = comp_mean.get(str(nfl_id)) if source == "model" and nfl_id else None
            if comp is not None:
                w_comp = float(comp_conf[p.position]["weight"])
                p.signals.append(f"similar past {p.position} weeks averaged {comp:.1f} "
                                 f"(our model {mean:.1f}; {w_comp:.0%} toward them)")
                mean = (1 - w_comp) * mean + w_comp * comp
            # First game back: players coming off an absence play less than the
            # model's if-he-plays number (scripts/fit_first_game_back.py).
            if (source == "model" and fgb_conf and nfl_id is not None and p.games_missed >= 1
                    and played_weeks.get(str(nfl_id))):
                f = float(fgb_conf["2+"] if p.games_missed >= 2 else fgb_conf["1"])
                if mean * (1 - f) >= 0.5:
                    p.signals.append(f"first game back after missing his team's last {p.games_missed}: "
                                     f"players in his spot (2023-2025) scored about {f:.0%} of what the model "
                                     f"expects when they play ({mean:.1f} -> {mean * f:.1f})")
                mean *= f
            if source == "model":
                # The top of a back's or receiver's number has scored less than it reads, and the middle
                # a little more (level_calibration: 2022-2025, each season held out).
                level = level_calibration.apply(p.position, mean)
                if abs(level - mean) >= 1.0:
                    p.signals.append(f"numbers this high for a {p.position} have scored about {level:.1f} "
                                     f"(2022-2025), so {mean:.1f} is read as {level:.1f}")
                mean = level
            model_mean = mean
            if more > 1.0:
                p.if_lead_out = round(mean * more, 2)
                p.if_lead_out_sd = round(lookup_sd(sds, p.position, mean * more), 2)
            if plat is not None and source == "model" and w_platform > 0:
                mean = (1 - w_platform) * mean + w_platform * float(plat)
                source = "model+platform"
            sd = lookup_sd(sds, p.position, mean)
            nid_s = matched.mapping.get(p.player_id)
            if source.startswith("model") and nid_s is not None and nid_s in style.index:
                f = style.loc[nid_s]
                env = IMPLIED.get(normalize_team(p.team), 23.0) / 23.0 if p.team else 1.0
                sd *= outcome.spread_factor(p.position, float(f["td"]), float(f["rec"]), float(f["vol"]), env)
            p.ros_sd = round(outcome.drift_sd(p.position, ros or 0.0, p.experience), 2)

        elif p.position == "DST" and p.team in dst_rows:
            r = dst_rows[p.team]
            mean = float(r.expected_points)
            sd = max((float(r.ceiling) - float(r.floor)) / 2.07, 1.0)
            ros = unit_level.level("DST", p.team, float(getattr(r, "baseline_points", mean) or mean), unit_pts, unit_conf)
            source = "stream/hold" if bool(getattr(r, "two_week_hold", False)) else "stream"

        elif p.position == "K" and p.player_id in k_backups:
            mean, sd, ros, source = 0.0, 1.0, 0.0, "backup kicker"
            p.signals.append(f"not {p.team}'s kicker: {k_backups[p.player_id]} has been kicking for them")

        elif p.position == "K" and p.team in k_rows:
            r = k_rows[p.team]
            risk = getattr(r, "p_bust", None)
            if (pd.notna(risk) and not p.locked and not p.is_out and not p.on_bye
                    and not p.is_long_term_out):
                p.signals.append(f"{risk:.0%} chance {p.team} kickers score 5 points or fewer")
            mean = float(r.expected_points)
            sd = max((float(r.ceiling) - float(r.floor)) / 2.07, 1.0)
            ros = unit_level.level("K", p.team, float(getattr(r, "baseline_points", mean) or mean), unit_pts, unit_conf)
            source = "stream/hold" if bool(getattr(r, "two_week_hold", False)) else "stream"

        elif p.position in ("DST", "K"):
            nxt = next_rows.get((p.position, p.team)) if p.team else None
            if nxt is not None:
                # Off this week (a bye): nothing now, next week's level for the season.
                ros = unit_level.level(p.position, p.team, float(getattr(nxt, "baseline_points", nxt.expected_points)
                                                                 or nxt.expected_points), unit_pts, unit_conf)
                mean, sd, source = (0.0 if p.on_bye else ros), 4.5, "stream (next week)"
            elif plat is not None:
                mean, sd, ros, source = float(plat), 4.5, float(plat), "platform"
            else:
                mean, sd, ros, source = 6.0, 4.5, 6.0, "prior"

        if mean is None:
            continue
        p.outcome_sd = round(sd or 0.0, 2)
        p.play_probability = _play_probability(p, cfg)
        if p.is_questionable and p.practice and not p.is_out:
            words = {"DNP": "no practice", "Limited": "a limited practice", "Full": "a full practice"}
            from . import play_odds

            read = (" and FantasyPros' read of the news" if p.fp_play is not None and play_odds.WEIGHT > 0
                    else "")
            p.signals.append(f"questionable after {words[p.practice]}: {p.play_probability:.0%} to play "
                             f"(questionable players like him, 2022-2025{read})")
        own = model_mean if model_mean is not None else mean
        own, _own_sd = _status_adjust(own, sd or 0.0, p, cfg)
        mean, sd = _status_adjust(mean, sd or 0.0, p, cfg)
        if p.signing_odds is not None and p.position in SKILL:
            # Not on a roster yet: nothing this week; his season is his value
            # when he plays, at the chance and timing the simulation draws.
            own = mean = sd = 0.0
            p.play_probability = 0.0
        if platform_says_sits and p.position not in ("DST", "K"):
            own = mean = sd = 0.0
            p.play_probability = 0.0
            source = f"{source}/sits"
            report.sitting.append(p.name)
        p.model_projection = round(own, 2)
        p.projection = round(mean, 2)
        p.projection_sd = round(sd, 2)
        rc = ros_comp.get(str(matched.mapping.get(p.player_id))) if ros is not None else None
        if (rc is not None and source.startswith("model")
                and p.status not in OUT_STATUSES and p.status not in LONG_TERM_OUT_STATUSES):
            w_rc = float(ros_conf["weight"])
            if abs(rc - ros) >= 1.0:
                p.signals.append(f"players most like him at this point of past seasons finished at {rc:.1f} a game "
                                 f"(season value {ros:.1f}, {w_rc:.0%} toward them)")
            ros = (1 - w_rc) * ros + w_rc * rc
        p.ros_value = round(ros, 2) if ros is not None else None
        p.projection_source = source
        report.projected += 1

    for p in players:
        p.nfl_id = matched.mapping.get(p.player_id)
    assign_roles(players)
    # Who is about to lose his season (a job, a roster spot, a long injury):
    # read from his season so far, priced by the season simulator.
    from .futures import hazard_mult, season_loss

    fut_conf = outcome.load().get("futures", {})
    counts = season_loss_counts(players, history, int(snapshot.season), int(snapshot.week))
    for p in players:
        # A confirmed return is not an injury or a lost job: the base share.
        p.season_loss = season_loss(p, *counts[p.player_id], fut_conf) \
            if p.player_id in counts and p.return_week is None else None
        p.hazard_mult = hazard_mult(p, *counts[p.player_id], fut_conf) if p.player_id in counts else None
        if p.hazard_mult is not None and p.hazard_mult >= 1.5 and p.status not in LONG_TERM_OUT_STATUSES:
            played, team_games, prev = counts[p.player_id]
            last = f", {prev} of 17 last season" if prev is not None and prev < 14 else ""
            p.signals.append(f"has played {played} of his team's {team_games} games{last}: the season simulator "
                             f"gives him {p.hazard_mult:.1f}x the usual odds of a new absence")
    # Who he faces in the weeks to come (quarterbacks, backs, defences and
    # kickers, as measured):
    # a factor per future week the season simulator plays.
    from ..teams import normalize_team as _norm
    from . import schedule as sched_mod

    ctx = getattr(rankings, "context", None) if rankings is not None else None
    units = sched_mod.unit_history(getattr(ctx, "dst_train", None), getattr(ctx, "kicker_train", None))
    try:
        by_team = sched_mod.factors(cfg, int(snapshot.season), int(snapshot.week), history, units=units)
    except Exception as exc:  # noqa: BLE001 - a refinement; never block a projection
        log.warning("schedule factors unavailable: %s", exc)
        by_team = {}
    for p in players:
        p.schedule = dict(by_team.get((_norm(p.team), p.position), {})) if p.team else {}
        note = sched_mod.describe(p.schedule)
        if note:
            p.signals.append(note)
    from .locked import lock_played

    report.lock_notes = lock_played(snapshot, cfg, history, now=now)
    opponents = _opponents(snapshot, cfg)
    for p in players:
        p.nfl_opponent = opponents.get(p.team) if p.team else None

    from . import signing_cards

    signing_cards.annotate(snapshot, cfg, history, now)
    if report.unmatched:
        report.notes.append(f"{len(report.unmatched)} player(s) could not be matched to nflverse history")
    mine = {p.name for p in snapshot.my_team.roster}
    sitting = [n for n in report.sitting if n in mine]
    if sitting:
        report.notes.append(
            f"{snapshot.platform.upper()} projects {', '.join(sitting)} for 0 this week, "
            "so they are treated as not playing")
    return report
