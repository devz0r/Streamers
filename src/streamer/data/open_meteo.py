"""Hourly forecasts from Open-Meteo, asked for once and kept.

The free service often leaves a request hanging: most refreshes on December 23
lost one game's weather to a 30-second timeout, twice over. A forecast is now
kept for ``FRESH_HOURS`` (``data/raw/open_meteo.json``, carried between runs),
a slow request is given up quickly and tried once more, and where it fails the
last good forecast stands for up to ``STALE_HOURS``.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

from ..config import get_config

log = logging.getLogger(__name__)

URL = "https://api.open-meteo.com/v1/forecast"
FRESH_HOURS = 3.0
STALE_HOURS = 36.0
TIMEOUT = 8
TRIES = 2
_LOCK = threading.Lock()
#: Places that did not answer in this run: not asked again for the other league.
_SILENT: set[str] = set()


def _path() -> Path:
    return get_config().raw_dir / "open_meteo.json"


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _request(lat: float, lon: float, day: str, end: str) -> dict:
    import requests

    r = requests.get(URL, timeout=TIMEOUT, params={
        "latitude": lat, "longitude": lon, "hourly": "precipitation,wind_speed_10m,temperature_2m",
        "wind_speed_unit": "mph", "temperature_unit": "fahrenheit", "timezone": "UTC",
        "start_date": day, "end_date": end})
    r.raise_for_status()
    return r.json()


def hourly(lat: float, lon: float, day: str, end: str, now: datetime | None = None) -> dict:
    """The payload for a place between two dates (UTC): rain in mm, wind in
    mph, temperature in F. Raises when it cannot be had and none is kept."""
    now = now or datetime.now(UTC)
    path, key = _path(), f"{lat},{lon},{day},{end}"
    with _LOCK:
        kept = _read(path).get(key)
    age = (now - datetime.fromisoformat(kept["at"])).total_seconds() / 3600.0 if kept else None
    if kept and age < FRESH_HOURS:
        return kept["payload"]
    error: Exception = TimeoutError("did not answer earlier in this run")
    for _ in range(0 if key in _SILENT else TRIES):
        try:
            got = _request(lat, lon, day, end)
        except Exception as exc:  # noqa: BLE001 - tried again, then the kept one
            error = exc
            continue
        with _LOCK:
            old = (now - timedelta(days=3)).strftime("%Y-%m-%d")
            data = {k: v for k, v in _read(path).items() if k.split(",")[3] >= old}
            data[key] = {"at": now.isoformat(), "payload": {"hourly": got.get("hourly") or {}}}
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data), encoding="utf-8")
        return data[key]["payload"]
    _SILENT.add(key)
    if kept and age < STALE_HOURS:
        log.info("forecast service did not answer; using the forecast from %.0f hours ago", age)
        return kept["payload"]
    raise error
