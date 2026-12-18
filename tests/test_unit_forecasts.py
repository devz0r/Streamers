"""No network, clock or private league data in these forecast cutoffs."""
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from streamer import calibrate, unit_forecasts as uf

THURSDAY = datetime(2026, 12, 18, 1, 15, tzinfo=UTC)
EARLY = THURSDAY - timedelta(days=1)
SUNDAY = datetime(2026, 12, 20, 18, tzinfo=UTC)


def fixtures():
    games = pd.DataFrame({
        "season": 2026, "week": 15, "team": ["SF", "LAC", "LA", "SEA"],
        "opponent": ["LAC", "SF", "SEA", "LA"], "game_id": ["a", "a", "b", "b"],
        "gameday": ["2026-12-17"]*2 + ["2026-12-20"]*2,
        "gametime": ["20:15"]*2 + ["13:00"]*2, "game_type": "REG", "team_score": np.nan,
    })
    frame = games[uf.GAME].assign(expected_points=[4., 3., 2., 1.], rank=[1, 2, 3, 4],
                                  baseline_points=[1., 2., 3., 4.], position="DST")
    return pd.concat([frame, frame.assign(position="K", player_id="starter")], ignore_index=True), games


def test_repeat_ranks_preserve_started_games_and_one_weekly_slate(tmp_cfg):
    frame, games = fixtures()
    save = calibrate.store_predictions
    save(frame, tmp_cfg, games=games, now=EARLY)
    save(frame, tmp_cfg, games=games, now=EARLY)
    later = frame.assign(expected_points=12., player_id="replacement")
    save(later, tmp_cfg, games=games, now=THURSDAY)
    save(later.assign(expected_points=90.), tmp_cfg, games=games, now=SUNDAY)
    log = pd.read_parquet(uf.forecast_path(tmp_cfg))
    assert len(log) == 12 and (log.recorded < log.kickoff).all()
    current = calibrate.load_stored_predictions(tmp_cfg)
    assert len(current) == 8 and current.source.eq("live").all()
    assert current[current.team == "SF"].expected_points.eq(4).all()
    assert current[current.team == "SEA"].expected_points.eq(12).all()
    assert current.slate_recorded.eq(EARLY).all()
    assert uf.ranking_view(current).query("team=='SEA'").expected_points.eq(1).all()
    # The current schedule moves a game earlier, nullifying the later forecast.
    moved = games.copy()
    moved.loc[2:, ["gameday", "gametime"]] = ["2026-12-17", "19:00"]
    selected = uf.for_week(tmp_cfg, moved, 2026, 15, SUNDAY)
    assert selected.recorded.eq(EARLY).all()
    # Delaying kickoff does not make a late write eligible under its original deadline.
    late = log.iloc[:1].assign(recorded=THURSDAY)
    assert uf.select(late, uf.schedule(games.assign(gameday="2026-12-21")), SUNDAY).empty


def test_unknown_deadlines_duplicates_and_finished_games_fail_closed(tmp_cfg):
    frame, games = fixtures()
    games.loc[0, "gametime"] = None
    games.loc[1, "team_score"] = 0
    frame = pd.concat([frame, frame[frame.team.eq("LA")]], ignore_index=True)
    got = uf.record(frame, games, tmp_cfg, EARLY)
    assert set(got.team) == {"SEA"} and got.slate_rank.isna().all()
    assert uf.for_week(tmp_cfg, games, 2026, 15, EARLY - timedelta(hours=1)).empty
    assert uf.for_week(tmp_cfg, games, 2027, 15, SUNDAY).empty
    assert uf.for_week(tmp_cfg, games.assign(game_id="other"), 2026, 15, SUNDAY).empty


def test_archive_recovery_is_explicit_and_locked(tmp_cfg):
    frame, games = fixtures()
    calendar = uf.schedule(games.assign(team_score=7))
    assert uf.snapshot(frame, calendar, EARLY).empty
    recovered = uf.snapshot(frame.drop(columns="game_id"), calendar, EARLY, revision="abc")
    assert len(recovered) == 8 and recovered.source.eq("git").all()
    late = uf.snapshot(frame, calendar, THURSDAY, revision="def")
    assert set(late.game_id) == {"b"}
    got = uf.select(pd.concat([recovered, late]), calendar, SUNDAY)
    assert got.slate_revision.eq("abc").all()
    assert set(got.revision) == {"abc", "def"}


def test_point_errors_use_last_pregame_but_ranks_use_complete_week(tmp_cfg):
    frame, games = fixtures()
    uf.record(frame, games, tmp_cfg, EARLY)
    later = frame.assign(expected_points=[1., 2., 9., 8.]*2)
    picks = uf.record(later, games, tmp_cfg, THURSDAY)
    actuals = games.assign(fantasy_points=[4., 3., 2., 1.])
    score, h = calibrate.score_week(picks.query("position == 'DST'"), actuals, "DST", tmp_cfg)
    assert score.mae == 3.5
    assert score.rank_corr == pytest.approx(1.)
    assert score.baseline_rank_corr == pytest.approx(-1.)
    assert h.loc[h.team.eq("SEA"), "model_rank"].item() == 4
    kickers = actuals.assign(kickers=[1, 2, 1, 0], actual_kicker=["starter", None, "other", None],
                             fantasy_points=[4., 3., 2., 0.])
    score, h = calibrate.score_week(picks.query("position == 'K'"), kickers, "K", tmp_cfg)
    assert score.n == 4 and h.actual_points.sum() == 9
    assert set(h.starter_status) == {"matched", "changed", "split", "no attempts"}


def test_only_late_refresh_does_not_invent_a_slate(tmp_cfg):
    frame, games = fixtures()
    picks = uf.record(frame, games, tmp_cfg, THURSDAY)
    assert uf.ranking_view(picks).empty
    score, h = calibrate.score_week(picks.query("position == 'DST'"),
                                    games.assign(fantasy_points=0.), "DST", tmp_cfg)
    assert score.n == 2 and score.mae == 1.5
    assert np.isnan(score.rank_corr) and np.isnan(score.top5_hit_rate)
    assert h.model_rank.isna().all()


def test_update_never_scores_the_mutable_or_legacy_file(tmp_cfg, monkeypatch):
    frame, games = fixtures()
    frame.to_parquet(calibrate.predictions_path(tmp_cfg), index=False)
    context = SimpleNamespace(games=games, dst_train=games, kicker_train=games)
    monkeypatch.setattr(calibrate, "build_slate", lambda *a, **kw: context)
    monkeypatch.setattr(uf, "public_plays", lambda *a: pd.DataFrame())
    monkeypatch.setattr(uf, "outcomes", lambda *a: {})
    monkeypatch.setattr(calibrate, "update_team_adjustments", lambda *a: pd.DataFrame())
    result = calibrate.run_update(15, 2026, tmp_cfg, allow_network=False)
    assert result.history.empty and not result.scores
    assert not calibrate.history_path(tmp_cfg).exists()


def test_full_week_evidence_before_treating_missing_kicks_as_zero(tmp_cfg, monkeypatch):
    from streamer import actuals

    _, games = fixtures()
    games = games.iloc[:2].assign(home_team="SF", away_team="LAC", team_score=[6, 0],
                                  opp_score=[0, 6], home_score=6, away_score=0)
    row = dict(season=2026, week=15, game_id="a", posteam="SF", home_team="SF", away_team="LAC",
               total_home_score=0, total_away_score=0, field_goal_attempt=0, extra_point_attempt=0,
               field_goal_result=None, extra_point_result=None, aborted_play=0, kick_distance=35,
               kicker_player_id=None, kicker_player_name=None, play_type="run", desc="play")
    fg = dict(row, field_goal_attempt=1, field_goal_result="made", kicker_player_id="a",
              kicker_player_name="Kicker", total_home_score=3)
    plays = pd.DataFrame([row, fg, dict(row, posteam="LAC", total_home_score=3),
                          dict(fg, kicker_player_id="b", total_home_score=6),
                          dict(row, total_home_score=6, desc="END GAME")])
    plays["qtr"] = [1, 2, 3, 4, 4]
    plays["play_id"] = range(len(plays))
    monkeypatch.setattr(actuals, "dst_game_lines", lambda *a: pd.DataFrame())
    k = uf.outcomes(games, plays, tmp_cfg)["K"]
    assert k.fantasy_points.tolist() == [6., 0.]
    assert k.kickers.tolist() == [2, 0]
    for bad in (plays.iloc[:-1], plays.drop(index=3), plays.assign(kicker_player_id=None),
                pd.concat([plays, plays.iloc[-1:]])):
        with pytest.raises(ValueError):
            uf.outcomes(games, bad, tmp_cfg)
    with pytest.raises(ValueError):
        uf.outcomes(games.assign(team_score=np.nan), plays, tmp_cfg)


def test_page_uses_complete_ranking_and_marks_git_recovery(tmp_cfg, monkeypatch):
    from streamer import dstk_consensus, publish

    frame, games = fixtures()
    calendar = uf.schedule(games)
    old = uf.snapshot(frame, calendar, EARLY, revision="abc")
    late = uf.snapshot(frame.assign(expected_points=9.), calendar, THURSDAY)
    picks = uf.select(pd.concat([old, late]), calendar, SUNDAY)
    _, rows = calibrate.score_week(picks[picks.position == "DST"],
                                   games.assign(fantasy_points=[4., 3., 2., 1.]), "DST", tmp_cfg)
    calibrate.append_history(rows, tmp_cfg)
    monkeypatch.setattr(dstk_consensus, "load", lambda cfg: pd.DataFrame())
    html = publish._calibration_section(tmp_cfg, SimpleNamespace(season=2026))
    assert "4 of 4" in html and "recovered from Git" in html
    assert "<td>3.75</td><td>1.000</td>" in html


def test_invalid_ranks_cannot_displace_an_earlier_complete_run(tmp_cfg):
    frame, games = fixtures()
    uf.record(frame, games, tmp_cfg, EARLY)
    got = uf.record(frame.assign(rank=1, expected_points=10.), games, tmp_cfg,
                    EARLY + timedelta(minutes=1))
    assert got.expected_points.eq(10.).all() and got.slate_recorded.eq(EARLY).all()
