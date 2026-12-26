"""nflverse data access.

``nfl_data_py`` has not shipped a release since September 2024; the nflverse
maintainers now publish ``nflreadpy`` (Python 3.10+, polars-backed), which is
what this project uses. See DECISIONS.md.

Everything here returns pandas frames with normalised team abbreviations, and
everything is cached to ``data/raw/``.
"""

from __future__ import annotations

import functools
import logging
import os

import numpy as np
import pandas as pd

from ..config import Config, get_config
from ..teams import normalize_team_series
from .cache import cached_frame, is_stale, refresh_requested

log = logging.getLogger(__name__)

#: How long a live feed may sit in the cache before it is re-pulled. The
#: schedule carries final scores and closing lines, and the current season's
#: play-by-play and rosters grow every week, so a cache that never expires
#: would pin the whole pipeline to whatever the first run of the season saw.
#: Completed seasons are immutable and keep their cache indefinitely.
LIVE_MAX_AGE_HOURS: float = 6.0


def live_max_age(season: int, cfg: Config) -> float | None:
    """TTL for ``season``'s cache: finite while it is being played, else None."""
    return LIVE_MAX_AGE_HOURS if int(season) >= int(cfg.current_season) else None

#: pbp columns the feature builders actually need. Loading a subset keeps the
#: 50k-row-per-season frames manageable.
PBP_COLUMNS: tuple[str, ...] = (
    "game_id", "season", "season_type", "week", "home_team", "away_team",
    "posteam", "defteam", "play_type", "play_id", "drive", "fixed_drive",
    "fixed_drive_result", "yardline_100", "down", "ydstogo", "qtr",
    "field_goal_attempt", "field_goal_result", "kick_distance",
    "extra_point_attempt", "extra_point_result",
    "kicker_player_id", "kicker_player_name",
    "sack", "qb_hit", "interception", "complete_pass", "incomplete_pass",
    "fourth_down_converted", "fourth_down_failed", "yards_gained",
    "pass_attempt", "rush_attempt", "qb_dropback", "qb_scramble",
    "fumble", "fumble_lost", "fumble_forced",
    "fumble_recovery_1_team", "fumble_recovery_2_team",
    "fumbled_1_team", "fumbled_2_team",
    "safety", "touchdown", "td_team", "return_touchdown",
    "punt_blocked", "punt_attempt", "kickoff_attempt",
    "defensive_extra_point_conv",
    "epa", "wp", "score_differential", "half_seconds_remaining",
    "game_seconds_remaining", "penalty", "aborted_play",
)


def _nflreadpy():
    import nflreadpy  # imported lazily so tests can run without a network stack

    return nflreadpy


def _to_pandas(frame) -> pd.DataFrame:
    """Accept a polars or pandas frame and return pandas."""
    if hasattr(frame, "to_pandas"):
        return frame.to_pandas()
    return frame


def latest_available_season(cfg: Config | None = None) -> int:
    """Newest season for which nflverse publishes play-by-play.

    ``nflreadpy`` rejects seasons past the current data season, so callers that
    want "everything up to now" must clamp against this.
    """
    try:
        return int(_nflreadpy().get_current_season())
    except Exception:  # noqa: BLE001 - fall back to the schedule feed
        try:
            sched = load_schedules(cfg)
            played = sched.loc[sched["home_score"].notna(), "season"]
            if len(played):
                return int(played.max())
        except Exception:  # noqa: BLE001
            pass
        from datetime import date

        today = date.today()
        return today.year if today.month >= 9 else today.year - 1


def load_schedules(cfg: Config | None = None, refresh: bool = False) -> pd.DataFrame:
    """Game schedule with closing spread/total, roof, and final scores."""
    cfg = cfg or get_config()
    path = cfg.raw_dir / "schedules.parquet"

    def build() -> pd.DataFrame:
        df = _to_pandas(_nflreadpy().load_schedules())
        for col in ("home_team", "away_team"):
            df[col] = normalize_team_series(df[col])
        return df

    # Schedules carry live results -- final scores and closing lines -- so the
    # cache is time-boxed; it exists so backtests do not re-download per run.
    df = cached_frame(path, build, refresh=refresh, max_age_hours=LIVE_MAX_AGE_HOURS)
    df["season"] = df["season"].astype(int)
    df["week"] = df["week"].astype(int)
    return df


def load_pbp(seasons: list[int], cfg: Config | None = None, refresh: bool = False) -> pd.DataFrame:
    """Play-by-play for ``seasons``, one cached parquet per season.

    Seasons with no published data yet (e.g. the upcoming season before Week 1)
    are skipped with a warning rather than raising. Both leagues' rankings and
    pages want the same seasons, so the last few reads are kept while their
    files stand (each caller gets its own copy).
    """
    cfg = cfg or get_config()
    wanted = sorted(set(int(s) for s in seasons))
    held = None if refresh or refresh_requested() else _on_disk(wanted, cfg)
    if held is not None and held in _PBP:
        return _PBP[held].copy()
    out = _read_pbp(wanted, cfg, refresh)
    held = _on_disk(wanted, cfg)             # after the read: it may have fetched a newer file
    if held is not None:
        while len(_PBP) >= PBP_KEPT:
            _PBP.pop(next(iter(_PBP)))
        _PBP[held] = out.copy()
    return out


#: Reads of :func:`load_pbp` kept in memory (all seasons are about 300 MB).
PBP_KEPT = 3
_PBP: dict[tuple, pd.DataFrame] = {}


def _on_disk(seasons: list[int], cfg: Config) -> tuple | None:
    """Which files a read of ``seasons`` would use, as a key; None when one
    is missing or due to be fetched again."""
    key = []
    for season in seasons:
        path = cfg.raw_dir / f"pbp_{season}.parquet"
        if not path.exists() or is_stale(path, live_max_age(season, cfg)):
            return None
        stat = path.stat()
        key.append((str(path), stat.st_mtime_ns, stat.st_size))
    return tuple(key)


def _read_pbp(seasons: list[int], cfg: Config, refresh: bool) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    newest = latest_available_season(cfg)
    for season in seasons:
        path = cfg.raw_dir / f"pbp_{season}.parquet"
        if season > newest and not path.exists():
            log.info("season %s has no published play-by-play yet; skipping", season)
            continue

        def build(season: int = season) -> pd.DataFrame:
            return _to_pandas(_nflreadpy().load_pbp(seasons=[season]))

        try:
            df = cached_frame(path, build, refresh=refresh,
                              max_age_hours=live_max_age(season, cfg))
        except Exception as exc:  # noqa: BLE001
            log.warning("could not load play-by-play for %s: %s", season, exc)
            continue
        keep = [c for c in PBP_COLUMNS if c in df.columns]
        df = df[keep].copy()
        df["season"] = season
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=list(PBP_COLUMNS))
    return normalize_pbp(pd.concat(frames, ignore_index=True))


def normalize_pbp(out: pd.DataFrame) -> pd.DataFrame:
    """Normalize public play-by-play for live builds and offline grading."""
    for col in ("posteam", "defteam", "home_team", "away_team", "td_team",
                "fumble_recovery_1_team", "fumble_recovery_2_team",
                "fumbled_1_team", "fumbled_2_team"):
        if col in out.columns:
            out[col] = normalize_team_series(out[col])
    out["week"] = out["week"].astype(int)
    return out


def load_rosters(seasons: list[int], cfg: Config | None = None, refresh: bool = False) -> pd.DataFrame:
    """Weekly rosters, used to resolve each team's current kicker."""
    cfg = cfg or get_config()
    frames = []
    newest = latest_available_season(cfg)
    for season in sorted(set(int(s) for s in seasons)):
        path = cfg.raw_dir / f"rosters_{season}.parquet"
        if season > newest and not path.exists():
            continue

        def build(season: int = season) -> pd.DataFrame:
            return _to_pandas(_nflreadpy().load_rosters(seasons=[season]))

        try:
            df = cached_frame(path, build, refresh=refresh,
                              max_age_hours=live_max_age(season, cfg))
        except Exception as exc:  # noqa: BLE001
            log.warning("could not load rosters for %s: %s", season, exc)
            continue
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    if "team" in out.columns:
        out["team"] = normalize_team_series(out["team"])
    return out


def load_snap_counts(seasons: list[int], cfg: Config | None = None, refresh: bool = False) -> pd.DataFrame:
    """Offensive snaps per player-game (Pro Football Reference, via nflverse):
    who is on the field, including the backups who never touch the ball --
    which box scores cannot show. One cached parquet per season."""
    cfg = cfg or get_config()
    frames = []
    newest = latest_available_season(cfg)
    for season in sorted(set(int(s) for s in seasons)):
        path = cfg.raw_dir / f"snap_counts_{season}.parquet"
        if season > newest and not path.exists():
            continue

        def build(season: int = season) -> pd.DataFrame:
            return _to_pandas(_nflreadpy().load_snap_counts(seasons=[season]))

        try:
            df = cached_frame(path, build, refresh=refresh, max_age_hours=live_max_age(season, cfg))
        except Exception as exc:  # noqa: BLE001 - snaps refine a projection; never block one
            log.warning("could not load snap counts for %s: %s", season, exc)
            continue
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["season", "week", "player", "position", "team", "offense_snaps"])
    out = pd.concat(frames, ignore_index=True)
    out["team"] = normalize_team_series(out["team"])
    if "game_type" in out.columns:
        out = out[out["game_type"] == "REG"]
    return out


#: Hours this season's injury reports are reused: they change every practice day.
INJURY_MAX_AGE_HOURS = 3.0


def load_injuries(season: int, cfg: Config | None = None, refresh: bool = False) -> pd.DataFrame:
    """The official injury reports for ``season`` (nflverse): each player's
    game status and his last practice, week by week. Refreshed every few
    hours while the season is played. Empty when unavailable."""
    cfg = cfg or get_config()
    path = cfg.raw_dir / f"injuries_{int(season)}.parquet"
    live = int(season) >= int(cfg.current_season)

    def build() -> pd.DataFrame:
        return _to_pandas(_nflreadpy().load_injuries(seasons=[int(season)]))

    try:
        return cached_frame(path, build, refresh=refresh, max_age_hours=INJURY_MAX_AGE_HOURS if live else None)
    except Exception as exc:  # noqa: BLE001 - practice reports refine a tag; never block a projection
        log.warning("could not load injury reports for %s: %s", season, exc)
        return pd.DataFrame()


def expire_lagging_stats(season: int, week: int, cfg: Config | None = None) -> list[str]:
    """Mark this season's cached stats as due when they miss a finished game.

    nflverse posts a final score hours before that game's play-by-play and
    player stats, so a run in between caches files without them, and team
    advice stays paused until they are read. Waiting out the usual cache age
    would prolong that after the stats are published. Only the files' age
    changes: if the next fetch fails, the cached copy is still used. Never
    raises. Returns the files marked.
    """
    cfg = cfg or get_config()
    marked: list[str] = []
    try:
        games = games_frame(cfg)
        slate = games[(games["season"] == season) & (games["week"] == week)]
        final = set(slate.loc[slate["team_score"].notna(), "team"])
        if not final:
            return marked
        for name, column, group in (("pbp", "home_team", ("pbp",)),
                                    ("player_stats", "team", ("player_stats", "ff_opportunity"))):
            path = cfg.raw_dir / f"{name}_{season}.parquet"
            if not path.exists():
                continue
            held = pd.read_parquet(path, columns=["week", column])
            have = set(normalize_team_series(held.loc[held["week"] == week, column]))
            # Play-by-play names both teams on every row, so its home teams suffice.
            want = final & set(slate.loc[slate["is_home"] == 1, "team"]) if name == "pbp" else final
            if want <= have:
                continue
            for each in group:
                stale = cfg.raw_dir / f"{each}_{season}.parquet"
                if stale.exists():
                    os.utime(stale, (0, 0))
                    marked.append(stale.name)
            log.info("%s lacks finished games of %s; fetching it again", path.name, ", ".join(sorted(want - have)))
    except Exception as exc:  # noqa: BLE001 - the ordinary cache age still applies
        log.warning("could not check the cached stats for finished games: %s", exc)
    return marked


def games_frame(cfg: Config | None = None, refresh: bool = False) -> pd.DataFrame:
    """One row per team-game: team, opponent, home flag, venue, result.

    This is the spine every feature table joins onto.
    """
    return team_games(load_schedules(cfg, refresh=refresh))


def team_games(sched: pd.DataFrame) -> pd.DataFrame:
    """Expand a schedule into the two team rows for each game."""
    cols = [
        "game_id", "season", "week", "game_type", "gameday", "gametime",
        "home_team", "away_team", "home_score", "away_score",
        "spread_line", "total_line", "roof", "surface", "temp", "wind",
        "stadium", "div_game", "home_rest", "away_rest",
    ]
    cols = [c for c in cols if c in sched.columns]
    sched = sched[cols].copy()

    home = sched.copy()
    home["team"] = home["home_team"]
    home["opponent"] = home["away_team"]
    home["is_home"] = 1
    home["team_score"] = home["home_score"]
    home["opp_score"] = home["away_score"]
    # nflverse spread_line is the HOME team's line: positive = home favoured.
    home["team_spread"] = home["spread_line"]
    home["rest"] = home.get("home_rest", np.nan)

    away = sched.copy()
    away["team"] = away["away_team"]
    away["opponent"] = away["home_team"]
    away["is_home"] = 0
    away["team_score"] = away["away_score"]
    away["opp_score"] = away["home_score"]
    away["team_spread"] = -away["spread_line"]
    away["rest"] = away.get("away_rest", np.nan)

    out = pd.concat([home, away], ignore_index=True)
    out["total_line"] = pd.to_numeric(out["total_line"], errors="coerce")
    out["team_spread"] = pd.to_numeric(out["team_spread"], errors="coerce")
    # Implied totals: half the game total, adjusted half the spread.
    out["team_implied_total"] = out["total_line"] / 2.0 + out["team_spread"] / 2.0
    out["opp_implied_total"] = out["total_line"] / 2.0 - out["team_spread"] / 2.0
    out["is_dome"] = out["roof"].isin(["dome", "closed"]).astype(int)
    out = out.sort_values(["season", "week", "game_id", "team"]).reset_index(drop=True)
    return out


@functools.lru_cache(maxsize=4)
def cached_games_frame() -> pd.DataFrame:
    return games_frame()
