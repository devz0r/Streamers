"""Rain and wind at kickoff, on this week's number for QB/RB/WR/TE.

Our model's weekly number scales by the betting line, which already prices
some of the weather; what is left, measured on the 2022-2025 walk-forward
replay (``scripts/fit_weather_factors.py --pooled``), is one multiplier per
kind of weather, the same at every position: rain at kickoff about 0.90, wind
of 15 mph or more about 0.95; snow and cold came out at 1. Read from Open-
Meteo's forecast for the game's hours, only for games starting within
``max_days`` (the archive it was tested on holds near-kickoff forecasts), and
only for outdoor or open-roof stadiums. It moves our model's number; the
market's, the experts' and Sleeper's numbers already know the forecast and
are blended in after at their fitted weights. ``roster.weather_skill`` in
config.yaml; DECISIONS.md, "Weather in the weekly projection".
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

import numpy as np

from ..config import Config

log = logging.getLogger(__name__)

SKILL = ("QB", "RB", "WR", "TE")


def settings(cfg: Config) -> dict:
    return (cfg.raw.get("roster") or {}).get("weather_skill") or {}


def _fetch(lat: float, lon: float, day: str, end: str) -> dict:
    import requests

    from ..data.forecast_wind import FORECAST_URL

    r = requests.get(FORECAST_URL, timeout=30, params={
        "latitude": lat, "longitude": lon, "hourly": "precipitation,wind_speed_10m,temperature_2m",
        "wind_speed_unit": "mph", "temperature_unit": "fahrenheit", "timezone": "UTC",
        "start_date": day, "end_date": end})
    r.raise_for_status()
    return r.json()


def kickoff_weather(payload: dict, kickoff: datetime, hours: int = 4) -> tuple[float, float, float] | None:
    """(precipitation mm summed, mean wind mph, mean temperature F) over the
    game's hours, from an Open-Meteo hourly payload (UTC)."""
    hourly = (payload or {}).get("hourly") or {}
    times = hourly.get("time") or []
    want = {(kickoff + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(hours)}
    idx = [i for i, t in enumerate(times) if t in want]
    if not idx:
        return None

    def col(name):
        v = [hourly.get(name, [None] * len(times))[i] for i in idx]
        return [x for x in v if x is not None]

    pr, wi, te = col("precipitation"), col("wind_speed_10m"), col("temperature_2m")
    if not wi:
        return None
    return float(np.sum(pr)) if pr else 0.0, float(np.mean(wi)), float(np.mean(te)) if te else 60.0


def factor(precip: float, wind: float, temp: float, conf: dict) -> tuple[float, str]:
    """The multiplier and what it is for."""
    f, bits = 1.0, []
    if precip >= float(conf.get("rain_mm", 1.0)) and temp >= 34.0:
        m = float(conf.get("rain", 1.0))
        f *= m
        bits.append(f"rain forecast at kickoff ({precip:.1f} mm)")
    if wind >= float(conf.get("wind_mph", 15.0)):
        m = float(conf.get("wind", 1.0))
        f *= m
        bits.append(f"wind forecast at kickoff ({wind:.0f} mph)")
    note = "; ".join(bits) + f" ({f - 1:+.0%}, as games like it went 2022-2025)" if bits and f != 1.0 else ""
    return f, note


def factors(snapshot, cfg: Config, allow_network: bool = True, now: datetime | None = None,
            fetch=None) -> dict[str, tuple[float, str]]:
    """NFL team -> (multiplier on this week's number, note) for each team in an
    outdoor game within ``max_days`` whose forecast is rain or wind."""
    conf = settings(cfg)
    if not conf.get("enabled") or not allow_network:
        return {}
    from ..data.forecast_wind import kickoff_utc, venue
    from ..data.nflverse import games_frame
    from ..teams import normalize_team

    now = now or datetime.now(UTC)
    g = games_frame(cfg)
    g = g[(g["season"] == int(snapshot.season)) & (g["week"] == int(snapshot.week)) & (g["game_type"] == "REG")]
    g = g.drop_duplicates("game_id")
    out: dict[str, tuple[float, str]] = {}
    for r in g.itertuples():
        if int(getattr(r, "is_dome", 0) or 0):
            continue
        ko = kickoff_utc(str(r.gameday), getattr(r, "gametime", None))
        days = (ko - now).total_seconds() / 86400.0
        if days < -0.2 or days > float(conf.get("max_days", 2.0)):
            continue
        where = venue(r.home_team, getattr(r, "stadium", None))
        if where is None:
            continue
        try:
            payload = (fetch or _fetch)(where[0], where[1], ko.strftime("%Y-%m-%d"),
                                        (ko + timedelta(hours=5)).strftime("%Y-%m-%d"))
            got = kickoff_weather(payload, ko)
        except Exception as exc:  # noqa: BLE001 - a refinement; the number stands without it
            log.warning("weather forecast for %s unavailable: %s", r.home_team, type(exc).__name__)
            continue
        if got is None:
            continue
        f, note = factor(*got, conf)
        if f != 1.0:
            for team in {normalize_team(r.home_team), normalize_team(r.away_team)}:
                out[team] = (f, note)
    return out


def game_winds(cfg: Config, now: datetime | None = None, fetch=None, days: float | None = None) -> dict[tuple[str, str], float]:
    """(home, away) -> mean wind (mph) forecast over the game's hours, for every
    outdoor game kicking off within ``days`` (default the weather setting's
    ``max_days``). For the wind-unders trial on game totals
    (:func:`streamer.data.game_lines.flag_wind`)."""
    from ..data.forecast_wind import kickoff_utc, venue
    from ..data.nflverse import games_frame
    from ..teams import normalize_team

    now = now or datetime.now(UTC)
    horizon = float(days if days is not None else settings(cfg).get("max_days", 2.0))
    g = games_frame(cfg)
    g = g[(g["season"] == int(cfg.current_season)) & (g["game_type"] == "REG")].drop_duplicates("game_id")
    out: dict[tuple[str, str], float] = {}
    for r in g.itertuples():
        if int(getattr(r, "is_dome", 0) or 0):
            continue
        ko = kickoff_utc(str(r.gameday), getattr(r, "gametime", None))
        ahead = (ko - now).total_seconds() / 86400.0
        if ahead < 0 or ahead > horizon:
            continue
        where = venue(r.home_team, getattr(r, "stadium", None))
        if where is None:
            continue
        try:
            payload = (fetch or _fetch)(where[0], where[1], ko.strftime("%Y-%m-%d"),
                                        (ko + timedelta(hours=5)).strftime("%Y-%m-%d"))
            got = kickoff_weather(payload, ko)
        except Exception as exc:  # noqa: BLE001 - a trial input; nothing is logged without it
            log.warning("wind forecast for %s unavailable: %s", r.home_team, type(exc).__name__)
            continue
        if got is not None:
            out[(normalize_team(r.home_team), normalize_team(r.away_team))] = round(got[1], 1)
    return out
