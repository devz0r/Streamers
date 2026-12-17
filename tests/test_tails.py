"""Checks for honest season folds and bounded score distributions."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from scripts import grade_tails as replay
from scripts.score_tails import compare
from streamer.config import get_config
from streamer.roster import disagreement as spread, tails


def test_adjust_keeps_mean_order_and_zero_floor_even_when_lower_scores_bind():
    q = np.array([[0., 0., 1., 17.], [0., 0., 0., 0.], [3., 5., 7., 9.]])
    for lo, hi in tails.GRID:
        scores = tails.adjust(q, lo, hi)
        assert scores.min() >= 0
        assert np.all(np.diff(scores, axis=1) >= 0)
        np.testing.assert_allclose(scores.mean(axis=1), q.mean(axis=1), atol=1e-12)
    np.testing.assert_array_equal(tails.adjust(q, 1, 1), q)
    with pytest.raises(ValueError):
        tails.adjust(q, -1, 1)


def test_split_changes_downside_separately_from_upside():
    q = np.array([[4., 6., 10., 12.]])
    lo, hi = .8, 1.2
    scores = tails.adjust(q, lo, hi)
    np.testing.assert_allclose(np.diff(scores)[0, [0, 2]], [2 * lo, 2 * hi])
    assert scores.mean() == pytest.approx(q.mean())


def test_calibration_cost_is_paired_crps_and_shared_restricts_grid():
    q = np.tile(20 * spread.PROBS, (5, 1))
    y = np.array([0., 2., 4., 6., 35.])
    fit = tails.Calibration()
    fit.update("WR", q, y)
    expected = [spread.metrics(tails.adjust(q, lo, hi), y)["crps"].sum() for lo, hi in tails.GRID]
    np.testing.assert_allclose(fit.cost["WR"], expected)
    assert fit.pair("WR", True)[0] == fit.pair("WR", True)[1]
    assert np.allclose(fit.pair("WR", False), 1 + (tails.GRID[np.argmin(expected)] - 1) * 5 / 305)
    assert fit.pair("TE", False) == (1., 1.)
    with pytest.raises(ValueError):
        fit.update("QB", q, np.full(5, np.nan))


def test_previous_forecasts_unchanged_after_scoring_next_year():
    fit = tails.Calibration()
    grid = np.tile(20 * spread.PROBS, (10, 1))
    fit.update("RB", grid, np.full(len(grid), 10.))
    pos = np.array(["RB"] * len(grid))
    past = fit.forecast(pos, grid)
    snapshot = past["candidate"].copy()
    fit.update("RB", grid, np.full(len(grid), 40.))
    np.testing.assert_array_equal(past["candidate"], snapshot)
    assert not np.allclose(snapshot, fit.forecast(pos, grid)["candidate"])


def test_shape_estimates_ignore_future_stat_rows():
    rng = np.random.default_rng(71)
    data = pd.DataFrame([dict(player_id=i, season=year, week=w, position="RB",
                              fantasy_points_ppr=rng.uniform(2, 18), total_fantasy_points_exp=rng.uniform(4, 16))
                         for year in [2020, 2021, 2022] for w in range(1, 18) for i in range(8)])
    first = replay.fit_shapes(data, 2021, get_config("espn"))
    data.loc[data.season.ge(2021), "fantasy_points_ppr"] = 1000.
    second = replay.fit_shapes(data, 2021, get_config("espn"))
    assert set(first) == {("RB", None)}
    np.testing.assert_array_equal(first["RB", None], second["RB", None])


def test_rostered_zero_bye_unfinished_and_missing_feed(monkeypatch):
    monkeypatch.setattr(replay, "WEEKS", [5])
    schedule = pd.DataFrame([dict(season=2023, week=5, game_type="REG", result=1, home_team="LAR", away_team="SEA")])
    stats = pd.DataFrame([dict(season=2023, week=5, player_id=t, team=t, fantasy_points_ppr=4.) for t in ("LA", "SEA")])
    pool = {(2023, 5): [SimpleNamespace(player_id=t, team=t, position="RB", status="", projection=7.,
                                        projection_sd=5.) for t in ("LAR", "BUF", "SEA")]}
    d = replay.historical_frame(pool, schedule, stats, 2023)
    assert d.actual.tolist() == [0., 4.] and d.no_stat.tolist() == [True, False]
    with pytest.raises(ValueError, match="Missing team"):
        replay.historical_frame(pool, schedule, stats.iloc[:1], 2023)
    with pytest.raises(ValueError, match="Unfinished"):
        replay.historical_frame(pool, schedule.assign(result=np.nan), stats, 2023)


def test_brier_and_pinball_boundaries():
    q = np.array([[5.] * 8, [20.] * 8])
    y = np.array([5., 20.])
    for score in ("low", "high", "brier", "bust", "interval", "crps"):
        assert not tails.losses(q, y)[score].any()


def test_separate_effect_must_beat_shared_width_and_matchup_gate():
    p = pd.DataFrame(dict(season=[2022, 2023, 2024, 2025], base_crps=5., control_crps=4.,
                          candidate_crps=4.5, base_interval=4., control_interval=3., candidate_interval=3.))
    m = pd.DataFrame([dict(base_brier=.21, control_brier=.22, candidate_brier=.20)])
    assert [r[-1] for r in compare(p, m)] == ["defer", "pass", "defer"]
