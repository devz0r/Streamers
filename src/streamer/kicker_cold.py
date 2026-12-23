"""Fewer points for a kicker outdoors in the cold.

The kicker model reads wind but not temperature. Its outdoor misses since 2022,
and kicking points against the betting line in 2015-2021, fall short as it gets
colder: about 0.4 points for each 10 degrees under 50. Fitted on earlier
seasons only, the correction lowered the error in every season 2022-2026 in
both leagues. ``weather.kicker_cold`` in config.yaml; scripts/fit_kicker_cold.py;
DECISIONS.md, "Kickers in the cold".

Only a stadium recorded as outdoors counts. One with a movable roof is listed
with no roof until the game is played, and closes it in the cold.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd

from .config import Config

log = logging.getLogger(__name__)


def settings(cfg: Config) -> dict:
    return cfg.weather.get("kicker_cold") or {}


def points(temp, conf: dict):
    """Points off for a game at ``temp`` (F); 0 at ``below`` and warmer."""
    under = np.clip(float(conf["below"]) - np.asarray(temp, dtype=float), 0.0, None)
    return np.nan_to_num(np.minimum(under / 10.0 * float(conf["per_10"]), float(conf["most"])))


def temperatures(games: pd.DataFrame, conf: dict, now: datetime | None = None, fetch=None) -> dict[str, float]:
    """Game id -> forecast temperature (F) over the game's hours, for each
    outdoor game that kicks off within ``max_days``."""
    from .data.forecast_wind import kickoff_utc, venue
    from .roster.weather_skill import _fetch, kickoff_weather

    now = now or datetime.now(UTC)
    if games is None or games.empty or not {"game_id", "home_team", "gameday", "roof"} <= set(games):
        return {}
    asks = []
    for g in games[games["roof"].eq("outdoors")].drop_duplicates("game_id").itertuples():
        kick = kickoff_utc(str(g.gameday)[:10], getattr(g, "gametime", None))
        days = (kick - now).total_seconds() / 86400.0
        where = venue(g.home_team, getattr(g, "stadium", None))
        if where is None or not -0.2 < days <= float(conf["max_days"]):
            continue
        asks.append((g.game_id, g.home_team, kick, (*where, kick.strftime("%Y-%m-%d"),
                                                    (kick + timedelta(hours=5)).strftime("%Y-%m-%d"))))

    def read(ask) -> tuple[str, float | None]:
        game_id, home, kick, place = ask
        try:
            payload = (fetch or _fetch)(*place)
            if not any(t is not None for t in (payload.get("hourly") or {}).get("temperature_2m") or []):
                return game_id, None
            got = kickoff_weather(payload, kick)
        except Exception as exc:  # noqa: BLE001 - a refinement; the number stands without it
            log.warning("temperature forecast for %s unavailable: %s", home, type(exc).__name__)
            return game_id, None
        return game_id, got[2] if got else None

    with ThreadPoolExecutor(max_workers=4) as pool:
        return {game_id: temp for game_id, temp in pool.map(read, asks) if temp is not None}


def attach(slate: pd.DataFrame, games: pd.DataFrame, cfg: Config, allow_network: bool = True,
           now: datetime | None = None, fetch=None) -> pd.DataFrame:
    """``slate`` with ``kick_temp`` (F, where a forecast says) and
    ``cold_points``, which the kicker model takes off its number."""
    conf = settings(cfg)
    if slate.empty or "game_id" not in slate or not conf.get("enabled") or not allow_network:
        return slate
    out = slate.copy()
    out["kick_temp"] = out["game_id"].map(temperatures(games, conf, now, fetch)).astype(float)
    out["cold_points"] = points(out["kick_temp"], conf)
    cold = out[out["cold_points"] > 0]
    log.info("kickers in the cold: %d of %d with a forecast (%s)", len(cold), int(out["kick_temp"].notna().sum()),
             ", ".join(f"{r.team} {r.kick_temp:.0f}F -{r.cold_points:.1f}" for r in cold.itertuples()) or "none")
    return out
