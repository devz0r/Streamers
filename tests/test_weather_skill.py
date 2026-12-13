"""Rain and wind at kickoff on this week's number."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pandas as pd
import pytest

from streamer.roster import weather_skill as ws

CONF = {"enabled": True, "rain": 0.9, "wind": 0.95, "rain_mm": 1.0, "wind_mph": 15, "max_days": 2}


def test_rain_and_wind_each_take_their_share_and_snow_or_calm_do_not():
    assert ws.factor(2.0, 8.0, 50.0, CONF)[0] == pytest.approx(0.9)
    assert ws.factor(0.0, 18.0, 50.0, CONF)[0] == pytest.approx(0.95)
    assert ws.factor(2.0, 20.0, 50.0, CONF)[0] == pytest.approx(0.855)
    assert ws.factor(2.0, 5.0, 30.0, CONF) == (1.0, "")                 # snow: no measured effect
    f, note = ws.factor(0.5, 5.0, 60.0, CONF)
    assert f == 1.0 and note == ""


def test_kickoff_hours_are_read_from_the_hourly_forecast():
    ko = datetime(2026, 12, 6, 18, tzinfo=UTC)
    times = [f"2026-12-06T{h:02d}:00" for h in range(24)]
    payload = {"hourly": {"time": times, "precipitation": [0.0] * 18 + [0.5, 1.0, 0.5, 0.0] + [9.0, 9.0],
                          "wind_speed_10m": [10.0] * 24, "temperature_2m": [45.0] * 24}}
    assert ws.kickoff_weather(payload, ko) == (2.0, 10.0, 45.0)


def test_only_outdoor_games_about_to_start_and_both_teams_get_it(cfg, monkeypatch):
    from streamer.data import nflverse

    games = pd.DataFrame([
        {"game_id": "a", "season": 2026, "week": 14, "game_type": "REG", "gameday": "2026-12-06", "gametime": "13:00",
         "home_team": "PIT", "away_team": "HOU", "is_dome": 0, "stadium": "Acrisure Stadium"},
        {"game_id": "b", "season": 2026, "week": 14, "game_type": "REG", "gameday": "2026-12-06", "gametime": "13:00",
         "home_team": "DET", "away_team": "GB", "is_dome": 1, "stadium": "Ford Field"},
        {"game_id": "c", "season": 2026, "week": 14, "game_type": "REG", "gameday": "2026-12-14", "gametime": "20:15",
         "home_team": "TEN", "away_team": "WAS", "is_dome": 0, "stadium": "Nissan Stadium"},
    ])
    monkeypatch.setattr(nflverse, "games_frame", lambda *a, **k: games)
    cfg.raw.setdefault("roster", {})["weather_skill"] = CONF
    called = []

    def fake(lat, lon, day, end):
        called.append(day)
        times = [f"2026-12-06T{h:02d}:00" for h in range(24)]
        return {"hourly": {"time": times, "precipitation": [1.0] * 24, "wind_speed_10m": [5.0] * 24,
                           "temperature_2m": [50.0] * 24}}

    snap = SimpleNamespace(season=2026, week=14)
    out = ws.factors(snap, cfg, now=datetime(2026, 12, 5, 12, tzinfo=UTC), fetch=fake)
    assert set(out) == {"PIT", "HOU"} and out["PIT"][0] == pytest.approx(0.9)    # dome and next week's game left out
    assert "rain forecast at kickoff" in out["HOU"][1] and len(called) == 1
    cfg.raw["roster"]["weather_skill"] = {**CONF, "enabled": False}
    assert ws.factors(snap, cfg, now=datetime(2026, 12, 5, 12, tzinfo=UTC), fetch=fake) == {}


def test_game_winds_reads_each_outdoor_games_forecast(monkeypatch):
    from datetime import UTC, datetime

    import pandas as pd

    from streamer.config import get_config
    from streamer.roster import weather_skill as W

    cfg = get_config()
    games = pd.DataFrame([
        {"game_id": "a", "season": cfg.current_season, "week": 15, "game_type": "REG", "gameday": "2026-12-20",
         "gametime": "13:00", "home_team": "BUF", "away_team": "MIA", "is_dome": 0, "stadium": None},
        {"game_id": "b", "season": cfg.current_season, "week": 15, "game_type": "REG", "gameday": "2026-12-20",
         "gametime": "13:00", "home_team": "DET", "away_team": "GB", "is_dome": 1, "stadium": None},
        {"game_id": "c", "season": cfg.current_season, "week": 16, "game_type": "REG", "gameday": "2026-12-27",
         "gametime": "13:00", "home_team": "CHI", "away_team": "MIN", "is_dome": 0, "stadium": None}])
    monkeypatch.setattr("streamer.data.nflverse.games_frame", lambda c: games)
    hours = [f"2026-12-20T{h:02d}:00" for h in range(24)]
    payload = {"hourly": {"time": hours, "wind_speed_10m": [13.0] * 24, "precipitation": [0.0] * 24,
                          "temperature_2m": [30.0] * 24}}
    got = W.game_winds(cfg, now=datetime(2026, 12, 19, 12, tzinfo=UTC), fetch=lambda *a: payload, days=2.0)
    assert got == {("BUF", "MIA"): 13.0}                       # the dome and next week's game are left out
