"""Use a fixed Eastern Sunday and a second game to isolate weekly cutoffs."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from streamer.roster import deadlines, odds_log, unit_props, vegas
from test_unit_props import _snap, _rankings


EARLY = pd.Timestamp("2026-10-18T15:00Z")
KICK = pd.Timestamp("2026-10-18T17:00Z")


def schedule(cfg, clock="13:00", **kw):
    game = dict(season=2026, week=7, game_id="a", game_type="REG", home_team="DEN",
                away_team="KC", gameday="2026-10-18", gametime=clock)
    pd.DataFrame([{**game, **kw}, dict(game, week=8, game_id="b", gameday="2026-10-25",
                                       gametime="13:00")]).to_parquet(cfg.raw_dir / "schedules.parquet")


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_missing_started_and_revised(tmp_cfg, profile):
    cfg = tmp_cfg.for_profile(profile)
    snap = _snap()
    player = snap.teams[0].roster[1]
    player.ros_value = 12.
    def write(t):
        return unit_props.log_week(snap, cfg, _rankings(), t), vegas.log_projections(snap, cfg, t)

    assert write(EARLY) == (0, 0)
    schedule(cfg, None)
    assert write(EARLY) == (0, 0)
    schedule(cfg, home_score=0)
    assert write(EARLY) == (0, 0)
    schedule(cfg)
    assert write(KICK) == (0, 0)
    assert write(EARLY) == (2, 2)
    assert vegas.log_season_values(snap, cfg, EARLY) == 1
    player.ros_value = 99.
    assert vegas.log_season_values(snap, cfg, KICK) == 0
    path = cfg.results_dir / "skill_log.parquet"
    assert pd.read_parquet(path).ros_value.dropna().tolist() == [12.]
    player.projection = 777.
    assert write(KICK - pd.Timedelta(minutes=10)) == (2, 2)
    assert write(KICK) == (0, 0)
    schedule(cfg, "12:30")
    for f, key in [(path, deadlines.SKILL), (cfg.results_dir / "unit_log.parquet", deadlines.UNIT)]:
        got = deadlines.read(f, cfg, key)
        assert len(got) == 2 and set(got.logged_at) == {EARLY.isoformat()}
    schedule(cfg, "16:00")
    player.kickoff = KICK.isoformat()
    assert write(KICK) == (0, 1)
    player.kickoff = None
    player.actual_points = 0.
    assert write(KICK) == (0, 0)  # duplicate timestamp cannot add another forecast
    assert write(KICK + pd.Timedelta(minutes=1)) == (0, 1)


def test_odds_use_first_game_of_target_week_and_skip_unknown(tmp_cfg):
    snap = _snap()
    model = SimpleNamespace(teams=snap.teams, weeks=[7, 8], schedule=[], team_index={},
                            _scores=lambda _: np.zeros((1, 4, 2)))
    assert odds_log.record_weeks(tmp_cfg, snap, model, EARLY) == (0, 0)
    schedule(tmp_cfg)
    assert odds_log.record_weeks(tmp_cfg, snap, model, KICK) == (1, 0)
    path = tmp_cfg.raw_dir / "schedules.parquet"
    s = pd.read_parquet(path)
    pd.concat([s, s.iloc[:1].assign(game_id="x", gametime=None)]).to_parquet(path)
    assert set(odds_log.first_kickoffs(tmp_cfg, 2026)) == {8}
    assert odds_log.record_weeks(tmp_cfg, snap, model, EARLY) == (1, 0)
    assert not (tmp_cfg.results_dir / odds_log.GAMES_LOG).exists()


def test_original_and_current_deadlines_and_invalid_timestamps():
    log = pd.DataFrame(dict(for_week=[7]*5, team_id="a",
                            logged_at=[EARLY.isoformat(), KICK.isoformat(), "bad",
                                       "2026-10-18T16:59", "2026-10-18T12:30:00-04:00"],
                            deadline=[None, KICK.isoformat(), None, None, "bad"]))
    for clock in [KICK, KICK + pd.Timedelta(hours=1)]:
        got = odds_log.before_kickoff(log, {7: clock}, ["for_week", "team_id"])
        assert got.index.tolist() == [0]
    assert odds_log.before_kickoff(log, {}, ["team_id"]).empty
