"""Public, synthetic team-games only. No cache, network or current clock."""

import numpy as np
import pandas as pd
import pytest

from scripts import grade_kicker_zero as grade


def kick(week, player="old", **changes):
    row = dict(season=2015, week=week, game_id=f"game{week}", posteam="SEA", play_id=week,
               kicker_player_id=player, kicker_player_name=player, field_goal_attempt=1,
               extra_point_attempt=0, kick_distance=44, field_goal_result="made",
               extra_point_result=None, aborted_play=0, desc="kick",
               total_home_score=3, total_away_score=0)
    return dict(row, **changes)


def test_missing_evidence_is_not_no_attempt():
    games = pd.DataFrame([dict(game_id="game1", home_team="SEA", away_team="LA",
                               home_score=3, away_score=0)])
    end = kick(1, field_goal_attempt=0, field_goal_result=None, desc="END GAME")
    with pytest.raises(ValueError, match="terminal"):
        grade.validated_kicks(pd.DataFrame([kick(1)]), games)
    with pytest.raises(ValueError, match="disagree"):
        grade.validated_kicks(pd.DataFrame([end]), games.assign(home_score=0))
    with pytest.raises(ValueError, match="Unattributed"):
        grade.validated_kicks(pd.DataFrame([kick(1, None), end]), games)
    frame = pd.DataFrame([kick(1), kick(1, aborted_play=1), end])
    assert len(grade.validated_kicks(frame, games)) == 1


def test_zero_slot_and_split_kicks_do_not_reveal_starter(tmp_cfg, monkeypatch):
    kicks = pd.DataFrame([kick(1), kick(3, "new"), kick(3, "reserve"),
                          kick(4, "new", field_goal_result="missed")])
    tw = pd.DataFrame([dict(season=2015, week=i, game_id=f"game{i}", team="SEA")
                       for i in range(1, 5)])
    proxy = grade.starters(tw, kicks)
    assert proxy.player_id.tolist()[:3] == [None, "old", "old"]

    def team_features(tw, cfg):
        return tw.assign(**{c: 0. for c in grade.KickerModel.FEATURES if not c.startswith("k_")})

    monkeypatch.setattr(grade, "team_features", team_features)
    pool, slate = grade.examples(tw, kicks, proxy, tmp_cfg)
    assert slate.zero.tolist() == [False, True, False, False]
    assert slate.fantasy_points.tolist()[:3] == [4., 0., 8.]
    assert slate.match.tolist()[1:3] == [True, False]
    assert len(pool) == 5 and pool.zero.sum() == 1
    assert slate.k_acc_40_49.tolist()[1:3] == [1., 1.]


def test_league_shrinkage_frozen_before_first_game_in_week():
    data = pd.DataFrame(dict(season=[2021]*4, week=[1, 1, 2, 2], team=["A","B"]*2,
                             made=[1, 0, 0, 0], attempts=[1, 1, 1, 1]))
    changed = data.copy()
    changed.loc[2, ["made", "attempts"]] = [10, 10]
    for per_game in (True, False):
        def rates(rows):
            return grade.rate(rows, "team", "made", "attempts", 3, per_game=per_game)
        np.testing.assert_allclose(rates(data), rates(changed))
        assert rates(data)[2] > rates(data)[3]


def test_mixture_and_probability_scoring():
    mean, bust = grade.mixture(8., .25, .1)
    assert mean == pytest.approx(7.2)
    assert bust == pytest.approx(.325)
    d = pd.DataFrame(dict(bands=[0., 1.], bust=[True, False]))
    brier, loss, _, _ = grade.metrics(d, "bands")
    assert brier == 1 and loss == pytest.approx(-np.log(1e-6))


def test_replay_never_trains_on_current_week(monkeypatch, tmp_cfg):
    data = pd.DataFrame([dict(season=season, week=week, team="SEA", game_id=f"{season}_{week}",
                              fantasy_points=y, zero=y == 0, match=True,
                              **{c: 0. for c in grade.KickerModel.FEATURES})
                         for season, week, y in [(2018, 17, 2), (2019, 1, 6), (2020, 1, 0),
                                                 (2021, 1, 5), (2021, 2, 9)]])
    calls = []

    def forecast(past, features, cfg):
        assert grade.week_start(past).max() < grade.week_start(features).min()
        assert "fantasy_points" not in features and "zero" not in features
        calls.append(len(past))
        return 7., .3

    monkeypatch.setattr(grade, "forecast", forecast)
    result = grade.replay(data, data, tmp_cfg)
    assert result.bust.tolist() == [True, False]
    assert result.rate.tolist() == pytest.approx([.5, 2/3])
    assert calls == [1, 2, 2, 3, 3, 4]
    changed = data.copy()
    changed.loc[changed.season == 2021, "fantasy_points"] = 1.
    again = grade.replay(changed, changed, tmp_cfg)
    pd.testing.assert_series_equal(result[grade.ODDS].iloc[0], again[grade.ODDS].iloc[0])


def test_ranking_scores_are_weekly_and_equal_weighted():
    # Two games perfectly ordered, three reversed. The average rank
    # correlation is zero even though pooling all five would be positive.
    rows = pd.DataFrame(dict(season=[2021]*5, week=[1, 1, 2, 2, 2],
                             base=[1., 2., 7., 8., 9.],
                             fantasy_points=[1., 2., 9., 8., 7.]))
    mae, rank, _, bias, _ = grade.metrics(rows, "base")
    assert rank == pytest.approx(0.)
    assert mae == pytest.approx(.8)
    assert bias == pytest.approx(0.)


def test_sparse_logistic_history_uses_smoothed_constant():
    history = pd.DataFrame({"zero": [False, False]})
    pred = grade.logistic(history, history, [], "zero")
    np.testing.assert_allclose(pred, [1/6, 1/6])
