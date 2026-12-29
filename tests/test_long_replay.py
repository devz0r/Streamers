"""Longer season replay: price boards, dated reserve lists and injury features."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import early_seasons as es
import injury_forecast as inj
import long_replay as lr

from streamer.league.model import PlayerRow


def board(n=200):
    return pd.DataFrame(dict(adp=np.arange(1.0, n + 1), stdev=np.linspace(1, 15, n)))


def test_sampled_rooms_keep_the_average_order_and_cap_undrafted_names():
    rooms = lr.sample_rooms(board(), 2014)
    assert rooms.shape == (200, lr.ROOMS)
    assert rooms.max() == 181 and rooms.min() == 1
    for room in rooms.T:
        drafted = np.sort(room[room < 181])
        assert (drafted == np.arange(1, 181)).all()
    assert abs(rooms[9].mean() - 10) < 1
    assert (rooms == lr.sample_rooms(board(), 2014)).all()


def test_names_match_suffixes_nicknames_and_split_namesakes_by_team():
    rosters = pd.DataFrame(
        [
            ("a", "Odell Beckham Jr.", "WR", "NYG"),
            ("b", "Marquise Brown", "WR", "BAL"),
            ("c", "Adrian Peterson", "RB", "MIN"),
            ("d", "Adrian Peterson", "RB", "CHI"),
        ],
        columns=["gsis_id", "full_name", "position", "team"],
    )
    listed = pd.DataFrame(
        [
            ("Odell Beckham", "WR", "NYG"),
            ("Hollywood Brown", "WR", "BAL"),
            ("Adrian Peterson", "RB", "MIN"),
            ("Odell Beckham", "TE", "NYG"),
        ],
        columns=["name", "position", "team"],
    )
    assert lr.identify(listed, rosters) == ["a", "b", "c", None]


def test_players_keep_their_drafted_position():
    row = PlayerRow("x", "x", "TE")
    other = PlayerRow("y", "y", "TE")
    original = lambda *a: SimpleNamespace(rows={1: [row, other]})  # noqa: E731
    data = lr.inputs(original, {"x": "WR"})("folder", "espn", 2015)
    assert [p.position for p in data.rows[1]] == ["WR", "TE"]


def test_early_reserve_status_starts_after_the_last_game(tmp_path):
    weeks = [1, 2, 3, 4]
    roster = pd.DataFrame(dict(gsis_id="x", pfr_id="X", week=weeks, status="RES", season=2014))
    pd.DataFrame(dict(player_id=["x"], week=[1], season_type="REG")).to_parquet(
        tmp_path / "player_stats_2014.parquet"
    )
    pd.DataFrame(dict(pfr_player_id=["X"], week=[2], game_type="REG")).to_parquet(
        tmp_path / "snap_counts_2014.parquet"
    )
    assert es.dated(roster, tmp_path, 2014).status.tolist() == ["ACT", "ACT", "RES", "RES"]
    assert es.dated(roster, tmp_path, 2016).status.tolist() == ["RES"] * 4


def test_explained_share_is_one_for_perfect_and_zero_for_the_base():
    rng = np.random.default_rng(0)
    rows = []
    for year in (2018, 2019, 2020):
        ppg, weeks = rng.uniform(5, 20, 50), rng.integers(1, 18, 50)
        truth = dict(year=year, profile="espn", price=10, ppg=ppg, weeks=weeks, points=ppg * weeks)
        rows.append(pd.DataFrame({**truth, "model": "base", "mean": 10.0, "prob": 0.5}))
        rows.append(pd.DataFrame({**truth, "model": "same", "mean": 10.0, "prob": 0.5}))
        rows.append(pd.DataFrame({**truth, "model": "perfect", "mean": ppg, "prob": weeks / 17}))
    out = inj.explained(pd.concat(rows)).set_index(["target", "model"]).explained
    assert out["points", "perfect"] == pytest.approx(1)
    assert out["points", "same"] == pytest.approx(0)


def test_oracles_reveal_only_one_thing():
    frame = pd.DataFrame(dict(pid=["a"], ppg=[20.0], player_ppg=[10.0], weeks=[17], prob=[0.5]))
    assert inj.oracle(frame, "weeks") == {"a": (10.0, 1.0)}
    assert inj.oracle(frame, "rate") == {"a": (20.0, 0.5)}


def test_replay_refuses_seasons_without_enough_history(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "a", "b", "c", "d", "--years", "2012"])
    with pytest.raises(SystemExit):
        lr.main()


def test_pool_adds_units_and_ranks_the_unlisted_by_last_season(tmp_path):
    ffc, root = tmp_path / "ffc", tmp_path
    ffc.mkdir()
    players = [
        dict(name=f"Listed {c}", position="RB", team="KC", adp=i + 1.0, stdev=1.0)
        for i, c in enumerate("abc")
    ] + [dict(name="KC Defense", position="DEF", team="KC", adp=9.0, stdev=1.0)]
    (ffc / "2014.json").write_text(json.dumps(dict(players=players)))
    names = [f"Listed {c}" for c in "abc"] + ["Bench One", "Bench Two"]
    roster = pd.DataFrame(
        dict(gsis_id=[f"p{i}" for i in range(5)], full_name=names, position="RB", team="KC", week=1)
    )
    # The third listed player was cut and appears only on the previous year's roster.
    roster.drop(index=2).to_parquet(root / "rosters_weekly_2014.parquet")
    roster.to_parquet(root / "rosters_weekly_2013.parquet")
    pd.DataFrame(
        dict(
            player_id=["p3", "p4"],
            season=2013,
            season_type="REG",
            week=1,
            fantasy_points_ppr=[1.0, 9.0],
            passing_tds=0,
            carries=1,
            targets=0,
        )
    ).to_parquet(root / "player_stats_2013.parquet")
    pool, missed = lr.pool_for(ffc, root, 2014)
    assert missed.empty
    assert pool["p0"][1].mean() < pool["p2"][1].mean() < 181
    assert 181 <= pool["p4"][1].mean() < pool["p3"][1].mean()
    assert sum(k.startswith("DST:") for k in pool) == sum(k.startswith("K:") for k in pool) == 32
