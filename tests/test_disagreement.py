"""Checks for player-distribution scoring and paired pregame matchups."""

import numpy as np
import pandas as pd
import pytest

from scripts import grade_disagreement as replay
from scripts.score_disagreement import decisions
from streamer.roster import disagreement as spread, league_replay as lr


def test_crps_matches_pairwise_definition_and_interval_penalty():
    q = np.array([[0., 2., 4., 6.], [20.] * 4])
    y = np.array([7., 20.])
    measured = spread.metrics(q, y)
    for i, draws in enumerate(q):
        truth = np.abs(draws - y[i]).mean() - .5 * np.abs(draws[:, None] - draws).mean()
        assert measured["crps"][i] == pytest.approx(truth)
    assert measured["interval"][0] == pytest.approx(4.2 + 1.9 / .15)
    assert measured["coverage"].tolist() == [False, True]
    assert measured["brier"].tolist() == [0., 0.]


def test_nonnegative_ordered_draws_with_unchanged_expected_points():
    base = np.array([[0., 0., 4., 25.], [0., 0., 4., 25.], [0.] * 4, [0., 0., 4., 25.]])
    new = spread.widen(base, np.array([.75, 1.25, 1.25, 1.]))
    assert new.min() == 0 and (np.diff(new, axis=1) >= 0).all()
    assert new[0].std() < new[1].std()
    np.testing.assert_array_equal(new[-1], base[-1])
    np.testing.assert_allclose(new.mean(axis=1), base.mean(axis=1))


def test_gap_and_no_signal_fallback():
    frame = pd.DataFrame(dict(position="RB", mean_points=10., sd=5., i=range(4)))
    src = pd.DataFrame({"a": [10., 20., 3., 5.], "b": [15., 10., np.nan, 5.]})
    x = spread.design(frame, src)
    assert x.gap.iloc[0] == .5 and x.gap.iloc[1] == 1. and np.isnan(x.gap.iloc[2])
    mult, beta = spread.fit(x, np.array([0., 1., 1., -1.]), x)
    assert beta > 0
    assert all(m[2] == 1. for m in mult.values())
    empty, _ = spread.fit(x.iloc[[2]], np.array([0.]), x)
    assert all((m == 1.).all() for m in empty.values())


def test_training_scales_ignore_test_peers_and_cap_large_adjustments():
    x = pd.DataFrame(dict(z=np.tile([-1., 1.], 200), gap=np.tile([.25, .75], 200)))
    y = x.z.to_numpy() * 2
    test = x.iloc[:2].copy()
    before, slope = spread.fit(x, y, test)
    assert slope > 0
    np.testing.assert_allclose(before["candidate"], [.75, 1.25])
    test.loc[1] = [5000., 5000.]
    after, new_slope = spread.fit(x, y, test)
    assert new_slope == slope
    assert before["candidate"][0] == after["candidate"][0]


def test_same_week_outcomes_and_future_weeks_cannot_change_width():
    records = [dict(position="WR", mean_points=10., sd=6., actual=5., checkpoint="kickoff", week=w,
                    platform_projection=9., sleeper_projection=i, model_projection=8.,
                    vegas_version=2, vegas_points=10.) for w in range(3, 15) for i in [9., 12.]]
    frame = pd.DataFrame(records)
    first, widths = next(replay.walk(frame))
    frame.loc[frame.week.ge(6), "actual"] = 500.
    second, altered = next(replay.walk(frame))
    assert first.beta.equals(second.beta)
    for arm in spread.ARMS:
        np.testing.assert_array_equal(widths[arm], altered[arm])


def test_prior_style_cuts_at_forecast_week(monkeypatch):
    h = pd.DataFrame({"season": [2023, 2024, 2025, 2026, 2026, 2026], "week": [5, 6, 7, 5, 6, 7]})
    monkeypatch.setattr(replay.projections, "style_features", lambda frame: frame.index.tolist())
    assert replay.prior_style(h, 6) == [1, 2, 3]


@pytest.mark.parametrize("fmt", [lr.ESPN, lr.YAHOO])
def test_lineups_are_disjoint_and_draws_paired(fmt):
    pool = pd.DataFrame([dict(position=pos, mean_points=16. - i * .1, sd=6., team=f"T{i % 32}",
                              nfl_id=f"{pos}{i}", opponent=None, actual=i % 18, week=10, checkpoint="sunday")
                         for pos, count in [("QB", 18), ("RB", 45), ("WR", 60), ("TE", 25)]
                         for i in range(count)])
    for a, b, alt in replay.contests(pool.drop(columns="actual"), fmt, np.random.default_rng(42), n=5):
        assert len(a) == len(b) == sum(fmt.slot_counts.values())
        assert len(set(a + b + [alt])) == len(a) + len(b) + 1
        assert pool.position[a[-1]] == pool.position[alt]
        assert 0 <= pool.mean_points[a[-1]] - pool.mean_points[alt] <= 2
    q = spread.reference(pool)
    shared = dict.fromkeys(spread.ARMS, q)
    result = replay.matchup_results(pool, shared, fmt, sims=64)
    assert (result.base_p == result.candidate_p).all()
    assert (result.control_wins == result.candidate_wins).all()


def test_better_than_base_alone_does_not_pass():
    players = pd.DataFrame(dict(week=[6, 7, 8], base_crps=2., control_crps=1., candidate_crps=1.1,
                                base_interval=5., control_interval=4., candidate_interval=4.))
    matches = pd.DataFrame(dict(week=[9, 10], base_brier=.25, control_brier=.24, candidate_brier=.24))
    assert [row[-1] for row in decisions(players, matches)] == ["pass", "pass", "defer"]
