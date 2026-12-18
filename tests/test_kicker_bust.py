from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from streamer import kicker_bust as kb
from streamer.publish import _json_rows, _ranking_section

START = datetime(2026, 12, 20, 18, tzinfo=UTC)
EARLY = START - timedelta(hours=1)


def slate():
    frame = pd.DataFrame([dict(
        game_id="game", season=2026, week=15, team="SEA", opponent="LA",
        player_id="a", player_name="A.Kicker", display_name="A.Kicker",
        team_implied_total=23., team_spread=2., total_line=44., is_dome=0,
        roof="outdoors", expected_points=8., floor=2., ceiling=14., rank=1,
        p_top12=.4, p_bust_bands=.3, two_week_hold=False,
    )])
    games = frame[["team", "game_id"]].assign(
        gametime="13:00", gameday="2026-12-20", team_score=np.nan)
    return frame, games


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_display_only_and_fallback(profile, tmp_cfg):
    cfg = tmp_cfg.for_profile(profile)
    frame, games = slate()
    got = kb.attach(frame, games, profile, EARLY)
    pd.testing.assert_frame_equal(got[frame.columns], frame)
    assert got.bust_kickoff.iat[0] == START
    prob = got.p_bust.iat[0]
    alt = kb.attach(frame.assign(team_spread=-6.), games, profile, EARLY)
    if profile == "espn":
        assert prob == pytest.approx(1 / (1 + np.exp(-(.793948644 - .122014029*8
                                                       - .022653303*23 - .043448959*2))))
        assert prob < alt.p_bust.iat[0]
    else:
        assert prob == pytest.approx(1 / (1 + np.exp(-(3.88093304 - .579005196*8))))
        assert prob == alt.p_bust.iat[0]
    for missing in ("team_implied_total", "roof", "is_dome"):
        fallback = kb.attach(frame.drop(columns=missing), games, profile, EARLY)
        assert fallback.p_bust.iat[0] == got.p_bust_mean.iat[0]
    html = _ranking_section("Kickers", got, "K", 1, cfg)
    assert f"Bust (≤5) {prob:.0%}" in html and "combined" in html
    assert "Bust" not in _ranking_section("Defense", got, "DST", 1, cfg)
    assert _json_rows(got)[0]["p_bust"] == pytest.approx(prob)


def test_no_backfill_or_post_kickoff_odds(tmp_cfg):
    frame, games = slate()
    for slate_frame, schedule, now in [
        (frame, games, START), (frame, games.assign(gametime=None), EARLY),
        (frame, games.assign(team_score=0), EARLY), (frame.assign(season=2025), games, EARLY),
        (frame.assign(fantasy_points=0.), games, EARLY),
    ]:
        got = kb.attach(slate_frame, schedule, "espn", now)
        assert got.p_bust.isna().all()
        assert "Bust" not in _ranking_section("Kickers", got, "K", 1, tmp_cfg)
        assert kb.record(got, tmp_cfg, now) == 0
    assert kb.record(kb.attach(frame, games, "espn", EARLY), tmp_cfg, START) == 0


def final():
    schedule = pd.DataFrame([dict(
        season=2026, week=15, game_id="game", home_team="SEA", away_team="LA", game_type="REG",
        gameday="2026-12-20", gametime="13:00", home_score=0, away_score=6)])
    row = dict(home_team="SEA", away_team="LA", play_type="run", season=2026, week=15, game_id="game", posteam="SEA", field_goal_attempt=0,
               extra_point_attempt=0, field_goal_result=None, extra_point_result=None,
               kicker_player_id=None, kicker_player_name=None, kick_distance=36,
               aborted_play=0, desc="play", total_home_score=0, total_away_score=0)
    fg = dict(row, posteam="LA", field_goal_attempt=1, field_goal_result="made",
              kicker_player_id="b", kicker_player_name="B.Kicker")
    plays = pd.DataFrame([row, fg, dict(fg, kicker_player_id="c"), dict(row, desc="END GAME")])
    return schedule, plays.assign(qtr=[1, 2, 3, 4], play_id=range(4), total_away_score=[0, 3, 6, 6])


def test_last_valid_forecast_no_attempt_and_split(tmp_cfg):
    frame, games = slate()
    away = frame.assign(team="LA", opponent="SEA", player_id="b")
    frame = pd.concat([frame, away], ignore_index=True)
    games = pd.concat([games, games.assign(team="LA")], ignore_index=True)
    stamped = kb.attach(frame, games, "espn", EARLY)
    kb.record(stamped, tmp_cfg, EARLY)
    kb.record(stamped, tmp_cfg, EARLY)
    kb.record(stamped.assign(p_bust=.22), tmp_cfg, EARLY + timedelta(minutes=5))
    kb.record(stamped.assign(p_bust=.9), tmp_cfg, START + timedelta(minutes=1))
    rows = pd.read_parquet(tmp_cfg.results_dir / "kicker_bust.parquet")
    assert len(rows) == 4
    schedule, plays = final()
    later = START + timedelta(hours=4)
    graded = kb.grade(rows, schedule, plays, tmp_cfg, later).set_index("team")
    assert len(graded) == 2 and graded.p_bust.eq(.22).all()
    assert graded.loc["SEA", "starter"] == "no attempts" and graded.loc["SEA", "bust"] == 1
    assert graded.loc["LA", "starter"] == "split" and graded.loc["LA", "points"] == 6
    assert graded.loc["LA", "bust"] == 0
    moved = kb.grade(rows, schedule.assign(gametime="12:03"), plays, tmp_cfg, later)
    assert moved.recorded.eq(EARLY).all()
    for invalid in (plays.iloc[:-1], plays.assign(total_home_score=2),
                    plays.assign(kicker_player_id=None), plays.iloc[:0]):
        assert kb.grade(rows, schedule, invalid, tmp_cfg, later).empty
    assert kb.grade(rows, schedule.assign(home_score=np.nan), plays, tmp_cfg, later).empty
    schedule.to_parquet(tmp_cfg.raw_dir / "schedules.parquet")
    plays.to_parquet(tmp_cfg.raw_dir / "pbp_2026.parquet")
    kb.review(tmp_cfg, EARLY)
    path = tmp_cfg.results_dir / "kicker_bust.md"
    assert "0 verified" in path.read_text()
    kb.review(tmp_cfg, later)
    assert "Overall | Card | 2 | 1 | 22.00% | 50.00% | 0.328400" in path.read_text()
    saved = pd.read_parquet(path.with_name("kicker_bust_scored.parquet"))
    assert len(saved) == 2 and saved.p_bust.eq(.22).all()


def test_coverage_identity_changes_and_retracted_feed(tmp_cfg):
    frame, games = slate()
    frame = frame.assign(team="LA", opponent="SEA", player_id="prior")
    games = games.assign(team="LA")
    stamped = kb.attach(frame, games, "espn", EARLY)
    kb.record(stamped, tmp_cfg, EARLY)
    kb.record(stamped.assign(player_id="replacement"), tmp_cfg, EARLY + timedelta(minutes=5))
    schedule, plays = final()
    plays.loc[2, "kicker_player_id"] = "b"  # same ID under different name
    plays.loc[2, "kicker_player_name"] = "alternate"
    sched = tmp_cfg.raw_dir / "schedules.parquet"
    feed = tmp_cfg.raw_dir / "pbp_2026.parquet"
    output = tmp_cfg.results_dir / "kicker_bust_scored.parquet"
    report = tmp_cfg.results_dir / "kicker_bust.md"
    schedule.to_parquet(sched)
    plays.to_parquet(feed)
    later = START + timedelta(hours=4)
    kb.review(tmp_cfg, later)
    assert "| 2026 W15 | 2 | 1 | 1 | 0 | 0 | 1 |" in report.read_text()
    saved = pd.read_parquet(output)
    assert len(saved) == 1
    assert saved.loc[0, ["player_id", "actual_kickers", "starter", "points"]].tolist() == [
        "replacement", "b", "changed", 6]
    assert "Starter changed | Card | 1" in report.read_text()
    for bad in (plays.assign(qtr=[1, 2, 3, 5]), plays.assign(play_id=1),
                plays.assign(total_away_score=[0, 0, 6, 6]), plays.assign(field_goal_attempt=0),
                plays.assign(kick_distance=np.nan), plays.assign(week=16),
                plays.drop(columns="qtr"), plays.assign(total_away_score=[0, 3, 6, np.nan])):
        bad.to_parquet(feed)
        kb.review(tmp_cfg, later)
        assert not output.exists()
        assert "| 2026 W15 | 2 | 1 | 1 | 0 | 1 | 0 |" in report.read_text()
    plays.to_parquet(feed)
    kb.review(tmp_cfg, later)
    assert output.exists()
    sched.unlink()
    kb.review(tmp_cfg, later)
    assert not output.exists()
    assert "1 tracked team-games lack" in report.read_text()


def test_last_real_kick_and_transfer():
    from streamer.pipeline import resolve_starting_kickers

    _, plays = final()
    kicks = plays.iloc[1:3].assign(play_id=[12, 14])
    older = kicks.iloc[[0]].assign(week=14)
    aborted = older.assign(week=15, play_id=15, aborted_play=1)
    data = pd.concat([kicks, older, aborted], ignore_index=True)
    assert resolve_starting_kickers(data, ["LA"]).player_id.tolist() == ["c"]
    moved = kicks.iloc[[1]].assign(week=16, posteam="SEA")
    result = resolve_starting_kickers(pd.concat([data, moved]), ["LA", "SEA"])
    assert result.team.tolist() == ["SEA"]
