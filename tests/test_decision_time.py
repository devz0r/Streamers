"""Offline checks for reconstructing and grading pregame projections."""

import numpy as np
import pandas as pd
import pytest

from scripts import grade_decision_time as timing


def at(day, time):
    return pd.Timestamp(f"2026-11-{day} {time}", tz=timing.ET)


def test_schedule_uses_local_wall_clock_across_dst_and_short_weeks():
    dates = pd.date_range("2026-09-27", periods=12, freq="7D")
    schedules = pd.DataFrame(dict(season=2026, game_type="REG", week=range(3, 15), result=0,
                                  gameday=dates.strftime("%Y-%m-%d"), gametime="13:00",
                                  home_team="LAR", away_team="SEA"))
    schedules.loc[schedules.week.eq(12), "gameday"] = "2026-11-25"
    games = timing.schedule(schedules)
    assert games.waiver.dt.strftime("%a %H:%M").unique().tolist() == ["Wed 03:30"]
    assert games.midweek.dt.strftime("%a %H:%M").unique().tolist() == ["Thu 12:00"]
    assert games.loc[games.week.eq(12), "kickoff"].lt(at(26, "12:00")).all()
    assert set(games.team) == {"LA", "SEA"}


def test_pregame_requires_publication_and_fresh_batch_without_duplicates():
    games = pd.DataFrame([dict(team="LA", week=10, waiver=at(11, "03:30"), midweek=at(12, "12:00"),
                               kickoff=at(15, "13:00"))])
    changes = [("before", at(11, "03:24")), ("late", at(11, "03:30")),
               ("latest", at(15, "12:58")), ("locked", at(15, "13:00"))]

    def batch(sha):
        assert sha != "locked"
        logged = at(15, "12:51") if sha == "latest" else at(11, "03:20")
        return pd.DataFrame([dict(week=10, season=2026, nfl_id=p, team="LAR", blended_projection=7.,
                                  logged_at=logged if p != "old" else logged - pd.Timedelta(minutes=10))
                             for p in ("old", "duplicate", "duplicate", "player")])

    result = timing.reconstruct(games, changes, batch)
    assert result.nfl_id.tolist() == ["player", "player"]
    assert dict(zip(result.checkpoint, result.sha)) == {"waiver": "before", "kickoff": "latest"}


def test_outcome_requires_coverage_and_same_team():
    stats = pd.DataFrame([dict(week=10, team="LA", player_id="a", season_type="REG",
                               fantasy_points_ppr=12.)])
    roster = pd.DataFrame([dict(week=10, team="LAR", gsis_id=p, pfr_id=p, game_type="REG")
                           for p in ("a", "b", "c")])
    snaps = pd.DataFrame([dict(week=10, team="LAR", pfr_player_id="b", game_type="REG", offense_snaps=2)])
    games = pd.DataFrame([dict(week=10, team="LA")])
    result = timing.outcomes(stats, roster, snaps, games, None).set_index("nfl_id")
    assert result.actual.to_dict() == {"a": 12., "b": 0., "c": 0.}
    assert result.label.to_dict() == {"a": "stat", "b": "snap", "c": "roster"}
    with pytest.raises(ValueError, match="Incomplete"):
        timing.outcomes(stats, roster, snaps.iloc[:0], games, None)


def observations():
    return pd.DataFrame([dict(week=w, checkpoint=c, nfl_id=str(i), status="", position="WR", label="stat",
                              actual=15., blended_projection=10., pre_platform_projection=np.nan,
                              platform_projection=15., model_projection=10., vegas_points=25.,
                              vegas_version=1, sleeper_projection=np.nan)
                         for w in (3, 6, 7) for c in timing.TIMES for i in range(150)])


def test_every_player_week_has_equal_weight_and_missing_sources_fall_back():
    rows = observations().iloc[[0, 1, 150]].assign(base=10.)
    assert timing.mass(rows).tolist() == [.5, 1., .5]
    # Market version 1 and missing Sleeper should have no effect.
    assert timing.blend(rows, np.array([.1, .2, .2, 0])).tolist() == [10.5] * 3
    rows.loc[0, "platform_projection"] = 95.
    assert timing.blend(rows, np.array([.1, .2, .2, 0])).iloc[0] == 10.


def test_yahoo_control_uses_only_earlier_kickoffs_and_never_reapplies():
    rows = observations()
    rows.loc[rows.checkpoint.ne("kickoff"), "actual"] = 0.
    rows.loc[rows.week.eq(7), "pre_platform_projection"] = 8.
    base = timing.incumbent(rows, "yahoo")
    assert base[rows.week.eq(3)].eq(10).all()
    np.testing.assert_allclose(base[rows.week.eq(6)], 10 + 5 / 3)
    assert base[rows.week.eq(7)].eq(10).all()
    assert timing.incumbent(rows, "espn").eq(10).all()
    qb = rows.assign(position="QB")
    assert timing.eligible(qb, "yahoo").empty


def test_no_test_week_labels_in_earlier_or_same_week_weights():
    rows = observations()
    before, weights = timing.walk(rows, "yahoo")
    rows.loc[rows.week.ge(6), "actual"] = -100.
    after, altered = timing.walk(rows, "yahoo")
    cols = ["base", "pooled", "timed"]
    pd.testing.assert_frame_equal(before.loc[before.week.eq(6), cols], after.loc[after.week.eq(6), cols])
    pd.testing.assert_frame_equal(weights[weights.week.eq(6)], altered[altered.week.eq(6)])
    assert (weights[list(timing.SOURCES)].sum(axis=1) <= .5000001).all()
    assert not weights.equals(altered)
    with pytest.raises(ValueError, match="Duplicate"):
        timing.walk(pd.concat([rows, rows]), "espn")


def test_close_choices_ignore_other_locks_and_do_not_count_ties_as_flips():
    pairs = pd.DataFrame([dict(week=10, kickoff=at(15, lock), nfl_id=pid, checkpoint=c,
                               position="WR", base=p, actual=actual)
                          for pid, lock, numbers, actual in [("a", "13:00", [10, 10, 9], 11),
                                                            ("b", "13:00", [9, 10, 11], 15),
                                                            ("c", "16:00", [9, 15, 16], 4)]
                          for c, p in zip(timing.TIMES, numbers)])
    result = timing.close_pairs(pairs).groupby("checkpoint").sum()
    assert result.loc["kickoff", "pairs"] == 1
    assert result.loc["kickoff", "gain"] == 4
    assert result.loc["midweek", "flips"] == 0
