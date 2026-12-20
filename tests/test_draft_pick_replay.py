"""Offline synthetic decision and grading checks."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def sim(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import draft_pick_replay

    return draft_pick_replay


def options():
    return {p: [(str(i), str(i), 100 - i) for i in range(4 * p, 4 * p + 4)] for p in (1, 2)}


def test_snake_and_prefix(sim):
    picks = np.repeat([1, 2, 2], 12)
    assert list(sim.turns(picks)) == [(36 + j, 59 - j) for j in range(12)]
    picks[23] = 1
    assert (47, 48) not in sim.turns(picks)
    assert sim.candidates(options(), ["4", "11"])[1][0][0] == "5"


def test_rank_depletion(sim):
    table = sim.fallback([1, 0, 0])
    np.testing.assert_array_equal(table[:4], np.eye(4))
    np.testing.assert_array_equal(table[-1], [0, 0, 0, 1])
    table = sim.fallback([0.3, 0.2, 0.1])
    np.testing.assert_allclose(table.sum(axis=1), 1)
    np.testing.assert_allclose(table[:, 0], 0.7 ** np.arange(23))
    assert table[2, 2] == pytest.approx(0.3 * 0.3 + 0.2 * 0.3)


def test_policy_and_realized_pair(sim, monkeypatch):
    draws = np.zeros((256, 6), int)
    draws[:, 2] = 1
    monkeypatch.setattr(sim.op, "next_turn", lambda *a, **k: draws)
    w, c, g = sim.decide(None, [sim.fallback([1, 0, 0])] * 2, np.ones(36, int), 12, options(), 1)
    assert (c, g) == (1, 0)
    actual = {str(i): i for i in range(4, 12)}
    r = SimpleNamespace(ids=["x", "8", "4"])
    got = sim.grade(r, 0, 2, options(), w, c, g, [1, 0], actual)
    assert got["back_observed"] == 1 and got["wide_observed"] == 0
    assert got["log_policy"] == got["policy"] == 12
    assert got["log_greedy"] == got["greedy"] == 13
    r.ids[0] = "4"
    other = sim.grade(r, 0, 2, options(), w, c, g, [1, 0], actual)
    assert "back_observed" not in other and "log_policy" not in other
    assert other["policy"] == got["policy"]


def test_no_holdout_training(sim, monkeypatch):
    monkeypatch.setattr(sim.op, "fit_rooms", lambda rooms, stage: len(rooms))
    rooms = [SimpleNamespace(year=2020, picks=[], rounds=12), SimpleNamespace(year=2022)]
    assert sim.train(rooms, {}, 2022)[0] == 1


def test_prior_scoring(sim):
    totals = pd.DataFrame(dict(fantasy_points=[30, 20], receptions=[1, 20]), index=["a", "b"])
    ids = pd.DataFrame([("a", "4", "RB"), ("b", "5", "RB")])
    assert sim.board((totals, ids), 1)[1][0][0] == "5"
    assert sim.board((totals, ids), 0)[1][0][0] == "4"


def test_missing_outcome_needs_reserve_and_snaps(sim, tmp_path):
    roster = pd.DataFrame(
        dict(gsis_id="a", week=range(1, 17), status="RES", game_type="REG", pfr_id="p")
    )
    roster.to_parquet(tmp_path / "rosters_weekly_2025.parquet")
    snaps = pd.DataFrame(
        dict(
            season=2025,
            game_type="REG",
            week=np.arange(32) % 17 + 1,
            team=np.arange(32),
            pfr_player_id="p",
            offense_snaps=0,
        )
    )
    path = tmp_path / "snap_counts_2025.parquet"
    snaps.to_parquet(path)
    sim.verify_zeroes(tmp_path, 2025, {"a"})
    snaps.loc[0, "offense_snaps"] = 1
    snaps.to_parquet(path)
    with pytest.raises(ValueError, match="Unresolved"):
        sim.verify_zeroes(tmp_path, 2025, {"a"})
