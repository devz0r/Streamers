"""One request a place, kept, and the last good forecast when the service hangs."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from streamer.data import open_meteo as om

NOW = datetime(2026, 12, 24, 12, tzinfo=UTC)
PLACE = (41.8, -87.6, "2026-12-25", "2026-12-25")


@pytest.fixture
def service(tmp_path, monkeypatch):
    state = {"calls": 0, "up": True}

    def request(*_a):
        state["calls"] += 1
        if not state["up"]:
            raise TimeoutError
        return {"hourly": {"time": [state["calls"]]}, "other": "dropped"}

    monkeypatch.setattr(om, "_path", lambda: tmp_path / "raw" / "open_meteo.json")
    monkeypatch.setattr(om, "_request", request)
    monkeypatch.setattr(om, "_SILENT", set())
    return state


def test_a_fresh_forecast_is_not_asked_for_again(service):
    first = om.hourly(*PLACE, now=NOW)
    assert om.hourly(*PLACE, now=NOW + timedelta(hours=2)) == first and service["calls"] == 1
    assert om.hourly(*PLACE, now=NOW + timedelta(hours=4)) != first and service["calls"] == 2


def test_the_last_good_forecast_stands_when_the_service_hangs(service):
    first = om.hourly(*PLACE, now=NOW)
    service["up"] = False
    assert om.hourly(*PLACE, now=NOW + timedelta(hours=5)) == first and service["calls"] == 1 + om.TRIES
    assert om.hourly(*PLACE, now=NOW + timedelta(hours=5)) == first and service["calls"] == 1 + om.TRIES   # once a run
    with pytest.raises(TimeoutError):
        om.hourly(*PLACE, now=NOW + timedelta(hours=40))


def test_nothing_kept_and_no_answer_raises_and_is_not_retried(service):
    service["up"] = False
    for _ in range(2):
        with pytest.raises(TimeoutError):
            om.hourly(*PLACE, now=NOW)
    assert service["calls"] == om.TRIES
