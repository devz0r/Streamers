"""The daily copy of draft rankings: when it runs, what it keeps, how it fails."""

from __future__ import annotations

import gzip
import json
from datetime import date, datetime

import pandas as pd
import pytest

from streamer.data import draft_prices as dp
from streamer.data import fantasypros as fp


@pytest.fixture
def feed(cfg, monkeypatch, tmp_path):
    """A stand-in for the API. `calls` lists the requests; `down` names types that fail."""
    state = dict(calls=[], down=set(), all_positions=True)

    def get(path, params, cfg, **_):
        state["calls"].append((path, params["type"], params["position"]))
        if params["type"] in state["down"] or (params["position"] == "ALL" and not state["all_positions"]):
            return None
        return {"players": [{"player_name": f"P{i}", "rank_ecr": i, "player_image_url": "x", "stats": {}}
                            for i in range(300)]}

    monkeypatch.setattr(fp, "_get", get)
    monkeypatch.setattr(fp, "api_key", lambda: "k")
    monkeypatch.setattr(fp, "cache_dir", lambda c: tmp_path)
    monkeypatch.setattr(dp, "first_kickoff", lambda c, y: date(y, 9, 9))
    monkeypatch.setattr(dp, "PAUSE", 0)
    return state


def at(month, day, hour=12):
    return datetime(2027, month, day, hour, tzinfo=dp.EASTERN)


def test_saves_once_a_day_and_drops_what_the_licence_leaves_out(cfg, feed):
    code, line = dp.save(cfg, at(7, 1))
    assert code == 0 and "P1" not in line
    held = json.loads(gzip.decompress(dp.path_for(cfg, date(2027, 7, 1)).read_bytes()))
    assert set(held["lists"]) == {"DRAFT", "ADP"}
    assert set(held["lists"]["ADP"]["players"][0]) == {"player_name", "rank_ecr"}
    calls = len(feed["calls"])
    assert dp.save(cfg, at(7, 1, 15))[0] == 0 and len(feed["calls"]) == calls
    assert feed["calls"][0][0] == "/2027/consensus-rankings"


@pytest.mark.parametrize("month,day,due", [(6, 30, False), (7, 1, True), (9, 8, True), (9, 9, False), (12, 1, False)])
def test_runs_from_july_until_the_first_kickoff(cfg, feed, month, day, due):
    assert dp.save(cfg, at(month, day))[0] == 0
    assert bool(feed["calls"]) is due


def test_a_failed_list_is_reported_then_filled_in_without_losing_the_other(cfg, feed):
    feed["down"] = {"ADP"}
    code, line = dp.save(cfg, at(8, 1, 1))
    assert code == 1 and "MISSING ADP" in line
    feed["down"] = set()
    feed["calls"].clear()
    assert dp.save(cfg, at(8, 1, 9))[0] == 0
    assert {c[1] for c in feed["calls"]} == {"ADP"}


def test_repeated_failures_stop_calling(cfg, feed):
    feed["down"] = {"ADP", "DRAFT"}
    for hour in range(8):
        assert dp.save(cfg, at(8, 1, hour))[0] == 1
    assert len(feed["calls"]) == dp.TRIES_A_DAY * 2 * (1 + len(fp.POSITIONS))


def test_asks_by_position_when_all_positions_is_refused(cfg, feed):
    feed["all_positions"] = False
    assert dp.save(cfg, at(8, 1))[0] == 0
    held = json.loads(gzip.decompress(dp.path_for(cfg, date(2027, 8, 1)).read_bytes()))
    assert {r["asked_position"] for r in held["lists"]["DRAFT"]["players"]} == set(fp.POSITIONS)


def test_first_kickoff_comes_from_the_schedule(cfg, monkeypatch):
    from streamer.data import nflverse

    games = pd.DataFrame(dict(season=[2027, 2027, 2026], week=1, gameday=["2027-09-12", "2027-09-08", "2026-09-09"]))
    monkeypatch.setattr(nflverse, "load_schedules", lambda c: games)
    assert dp.first_kickoff(cfg, 2027) == date(2027, 9, 8)
    assert dp.first_kickoff(cfg, 2028) == date(2028, 9, 10)
