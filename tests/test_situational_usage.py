"""Offline fixtures for weekly opportunity splits, labels and fold isolation."""

from collections import Counter

import numpy as np
import pandas as pd
import pytest

from scripts.grade_usage import forecasts, labels, schedule
from streamer.roster import situational_usage as su


def game(a, b, lead=True):
    work = Counter({("carry", "A"): a, ("carry", "B"): b, ("target", "B"): 2, ("target", "C"): 4})
    return su.Game(work, Counter({("carry", "A"): a}) if lead else Counter(),
                   Counter({("target", "C"): 4}))


def examples():
    return {("LA", w): game(4, 8) if w <= 2 else game(8, 4) for w in (1, 2, 4, 5)}


def compute(past, spread=7., absent=None):
    return su.features(past, "LAR", 6, [1, 2, 4, 5, 6, 7],
                       {"A", "B", "C"}, {"B"} if absent is None else absent, spread)


def test_partial_vacancy_by_channel_and_team_game_windows():
    past = examples()
    rows = compute(past)
    assert set(rows) == {"A", "C"}
    assert rows["A"]["vacancy_carry"] == 6
    assert rows["C"]["vacancy_target"] == 2
    assert rows["A"]["depth_carry"] == 8
    assert rows["C"]["depth_target"] == 0
    assert rows["C"]["script_target"] < 0 < rows["A"]["script_carry"]
    assert compute(past, -7.)["A"]["script_carry"] == -rows["A"]["script_carry"]
    assert compute(past, absent=set())["A"]["vacancy_carry"] == 0
    past["LA", 6] = past["LA", 7] = past["SEA", 2] = game(100, 500)
    assert compute(past) == rows
    del past["LA", 4]
    assert not any(compute(past)["A"].values())


def test_missing_script_and_no_qualifying_contributors():
    past = examples()
    assert compute(past, np.nan)["C"]["script_target"] == 0
    assert compute(past, absent={"A", "B"})["C"]["vacancy_carry"] == 0
    for g in past.values():
        g.ahead.clear()
    assert compute(past)["C"]["script_target"] == 0


def test_prior_play_state_and_disallowed_plays():
    row = dict(season_type="REG", week=1, posteam="LAR", qtr=3, score_differential=7,
               play_type="run", play_deleted=0, two_point_attempt=0, qb_kneel=0,
               rusher_player_id="A", receiver_player_id=None)
    variants = [{}, dict(score_differential=-7, play_type="pass", receiver_player_id="B"),
                dict(qtr=2), dict(play_deleted=1), dict(qb_kneel=1), dict(two_point_attempt=1),
                dict(play_type="no_play"), dict(season_type="POST")]
    g = su.games(pd.DataFrame([row | changes for changes in variants]))["LA", 1]
    assert g.plays == Counter({("carry", "A"): 2, ("target", "B"): 1})
    assert g.ahead == Counter({("carry", "A"): 1})
    assert g.behind == Counter({("target", "B"): 1})


def test_pregame_cutoff_and_franchise_aliases():
    lines, _ = schedule(pd.DataFrame([dict(season=2024, week=6, game_type="REG",
                                           gameday="2024-10-13", gametime="13:00",
                                           away_team="LAR", home_team="WSH", spread_line=3.)]), 2024)
    kickoff, spread = lines["LA", 6]
    assert spread == -3 and lines["WAS", 6][1] == 3
    reports = pd.DataFrame(dict(gsis_id=["A", "B", "C", "C", "D"], report_status=["Out"]*3 + ["Questionable", "Out"],
                                date_modified=pd.to_datetime(["2024-10-13 " + t for t in
                                                              ("16:59", "17:00", "12:00", "13:00", "17:01")], utc=True)))
    assert su.outs(reports, kickoff) == {"A"}
    assert su.outs(reports.drop(columns="date_modified"), kickoff) == {"A", "B", "D"}


def test_verified_snap_only_zeros_and_name_collisions():
    stats = pd.DataFrame([dict(season_type="REG", week=1, team="LA", player_id="A",
                               player_display_name="Player A", fantasy_points_ppr=5.)])
    snaps = pd.DataFrame([dict(game_type="REG", week=1, team="LAR", player="Player " + k, offense_snaps=n)
                          for k, n in [("A", 1), ("B", 2), ("C", 0), ("D", 1), ("D Jr.", 3)]])
    scores, seen, snaps, _ = labels(stats, snaps, None)
    assert scores["LA", 1, "A"] == 5 and (1, "A") in seen
    assert {k for k, count in snaps.items() if count == 1} == {("LA", 1, "player b")}


def test_fold_predictions_ignore_held_out_labels_and_zero_inputs():
    rows = [dict(season=y, week=6, player=str(i), position="RB", actual=i * 5., base=4. + i,
                 **{k: i for k in su.FEATURES["joint"]}) for y in (2023, 2024, 2025) for i in range(4)]
    df = pd.DataFrame(rows)
    first = forecasts(df)
    assert first.loc[0, "joint"] == first.loc[0, "base"]
    assert first.loc[3, "joint"] == pytest.approx(first.loc[3, "base"] + 2)
    held = df.season.eq(2023)
    df.loc[held, "actual"] = np.nan
    second = forecasts(df)
    pd.testing.assert_frame_equal(first.loc[held].drop(columns="actual"), second.loc[held].drop(columns="actual"))
    with pytest.raises(ValueError, match="Duplicate"):
        forecasts(pd.concat([df, df]))


def test_week_blocks_and_metric_disagreement():
    from scripts.score_usage import compare, interval

    # Lower squared error from helping one big miss but more absolute error.
    frame = pd.DataFrame([dict(season=year, week=week, actual=10., base=10. + a, vacancy=10. + b)
                          for year in range(2022, 2026) for week in (5, 6)
                          for a, b in [(6., 4.), (0., 2.), (0., 1.)]])
    delta, absolute, years, result = compare(frame, "base", "vacancy")
    assert float(delta) < 0 < float(absolute)
    assert years == 4 and result == "defer"
    # Identical weeks leave no resampling variation.
    assert interval(frame, "vacancy") == pytest.approx([float(delta)] * 2, abs=1e-5)


def test_unseen_channel_does_not_borrow_from_the_test_season():
    df = pd.DataFrame([dict(base=i, actual=i + 1, **dict.fromkeys(su.FEATURES["joint"], 0.))
                       for i in (4., 5., 10.)])
    test = df.drop(columns="actual").assign(vacancy_carry=15.)
    got = su.predict(df, test)
    np.testing.assert_allclose(got.vacancy, got.base)
    np.testing.assert_allclose(got.adjusted_vacancy, got.control)
