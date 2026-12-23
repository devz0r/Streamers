"""Kickers outdoors in the cold."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest

from streamer import kicker_cold as kc

NOW = datetime(2026, 12, 24, 12, tzinfo=UTC)
CONF = {"enabled": True, "below": 50, "per_10": 0.4, "most": 0.8, "max_days": 7}


def _games():
    return pd.DataFrame([
        dict(game_id="cold", home_team="CHI", team="CHI", gameday="2026-12-25", gametime="13:00", roof="outdoors"),
        dict(game_id="cold", home_team="CHI", team="GB", gameday="2026-12-25", gametime="13:00", roof="outdoors"),
        dict(game_id="movable", home_team="IND", team="IND", gameday="2026-12-26", gametime="16:30", roof=None),
        dict(game_id="dome", home_team="MIN", team="MIN", gameday="2026-12-26", gametime="20:00", roof="dome"),
        dict(game_id="far", home_team="NYJ", team="MIN", gameday="2027-01-03", gametime="13:00", roof="outdoors")])


def _payload(temp):
    def fetch(_lat, _lon, day, _end):
        hours = [f"{day}T{h:02d}:00" for h in range(24)]
        return {"hourly": {"time": hours, "precipitation": [0.0] * 24, "wind_speed_10m": [8.0] * 24,
                           "temperature_2m": [temp] * 24}}
    return fetch


def test_points_come_off_by_the_degree_under_fifty_and_stop_at_the_most():
    got = kc.points([72, 50, 40, 30, 5, np.nan], CONF)
    assert got == pytest.approx([0, 0, 0.4, 0.8, 0.8, 0])


def test_only_open_air_games_with_a_near_forecast_are_read():
    assert kc.temperatures(_games(), CONF, NOW, _payload(28.0)) == {"cold": 28.0}
    assert kc.temperatures(_games(), CONF, NOW, _payload(None)) == {}           # no temperature is not a mild one

    def down(*_a):
        raise OSError

    assert kc.temperatures(_games(), CONF, NOW, down) == {}


def test_the_slate_carries_the_points_off_and_nothing_offline(tmp_cfg):
    slate = pd.DataFrame({"game_id": ["cold", "movable"], "team": ["GB", "IND"]})
    tmp_cfg.raw["weather"]["kicker_cold"] = CONF
    out = kc.attach(slate, _games(), tmp_cfg, now=NOW, fetch=_payload(40.0)).set_index("team")
    assert out.loc["GB", "cold_points"] == pytest.approx(0.4) and out.loc["IND", "cold_points"] == 0
    assert "cold_points" not in kc.attach(slate, _games(), tmp_cfg, allow_network=False)


def test_the_kicker_model_takes_the_points_off_its_number_and_range(cfg):
    from streamer.models.positions import KickerModel

    class Bands:
        def quantile(self, preds, q):
            return np.asarray(preds) + (q - 0.5) * 10

        def sample(self, preds, draws, rng):
            return np.tile(np.asarray(preds), (draws, 1))

    class Core:
        bands, weights, kind = Bands(), {}, "ridge"

        def predict(self, slate):
            return np.array([9.0, 9.0])

    slate = pd.DataFrame({"week": [16, 16], "team": ["GB", "NO"]})
    model = KickerModel(core=Core(), cfg=cfg)
    plain = model.predict(slate).frame
    cold = model.predict(slate.assign(cold_points=[0.8, 0.0])).frame
    assert list(cold.expected_points) == pytest.approx([8.2, 9.0])
    assert list(plain.ceiling - cold.ceiling) == pytest.approx([0.8, 0.0])
