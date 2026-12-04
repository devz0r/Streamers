"""Every recommendation logged, and graded on what happened."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from streamer.league.model import PlayerRow
from streamer.roster import rec_log
from streamer.roster.title_moves import TitleMove


def _p(pid, pos="RB", team="KC", nfl=None, kickoff=None):
    return PlayerRow(player_id=pid, name=f"P{pid}", position=pos, team=team, nfl_id=nfl, kickoff=kickoff)


def _snap(week=5, team_id="0"):
    team = SimpleNamespace(team_id=team_id, name=f"Team {team_id}")
    return SimpleNamespace(season=2026, week=week, my_team=team)


def _report(moves=(), pickups=(), streams=None, opt=None):
    return SimpleNamespace(title_moves=list(moves), pickups=list(pickups), streams=streams or {},
                           optimisation=opt, objective="title")


def _move(add, drop, gain=0.02, verdict="claim"):
    return TitleMove(add=add, drop=drop, p_now=0.10 + gain, p_wait=0.10, p_base=0.10, priority_cost=0.0,
                     verdict=verdict, noise=0.003)


def _model(scores_by_id: dict[str, list[float]], weeks: list[int]):
    ids = list(scores_by_id)
    sc = np.array([scores_by_id[i] for i in ids], dtype=float)            # players x (sims*weeks) flattened below
    sc = sc.reshape(len(ids), -1, len(weeks)).transpose(1, 0, 2)          # sims x players x weeks
    return SimpleNamespace(pid={i: k for k, i in enumerate(ids)}, weeks=weeks, futures=SimpleNamespace(scores=sc))


def test_rows_cover_moves_pickups_streams_and_lineup_changes():
    a, d = _p("1", nfl="00-1"), _p("2", nfl="00-2")
    s_new, s_cur = _p("10", "DST", "BUF"), _p("11", "DST", "NYJ")
    pick = SimpleNamespace(player=_p("3"), drop=_p("4"), win_probability=0.55, base=0.50, noise=0.01, cover=None)
    streams = {"DST": [SimpleNamespace(player=s_new, win_probability=0.52, current=False, noise=0.004),
                       SimpleNamespace(player=s_cur, win_probability=0.50, current=True, noise=0.0)]}
    lr = lambda w: SimpleNamespace(win_probability=w)                     # noqa: E731
    opt = SimpleNamespace(current=lr(0.48), best_win=lr(0.50), changes=[("FLEX", _p("5"), _p("6"))])
    rows = rec_log.rows(_snap(), _report([_move(a, d)], [pick], streams, opt))
    kinds = [r["kind"] for r in rows]
    assert kinds == ["move", "pickup", "stream", "lineup"]
    move = rows[0]
    assert move["add_nfl"] == "00-1" and move["drop_id"] == "2" and move["gain"] == pytest.approx(0.02)
    assert rows[2]["gain"] == pytest.approx(0.02) and rows[2]["add_team"] == "BUF"
    assert rows[3]["add_id"] == "6" and rows[3]["drop_id"] == "5"


def test_the_stated_chance_reads_the_simulated_weeks_ahead():
    # Two sims, weeks 5-7: the add outscores the drop over three weeks in one of them.
    m = _model({"1": [10, 10, 10, 0, 0, 0], "2": [5, 5, 5, 5, 5, 5]}, [5, 6, 7])
    p, n = rec_log.p_hit(m, _p("1"), _p("2"), 5)
    assert n == 3 and p == pytest.approx(0.5)
    assert rec_log.p_hit(m, _p("1"), _p("9"), 5) == (None, 0)            # a player the simulation lacks


def test_a_team_rerun_the_same_day_replaces_its_rows(tmp_cfg):
    snap, rep = _snap(), _report([_move(_p("1"), _p("2"))])
    t1 = datetime(2026, 10, 6, 15, tzinfo=UTC)
    rec_log.record(tmp_cfg, snap, rep, now=t1)
    rec_log.record(tmp_cfg, snap, rep, now=t1.replace(hour=20))
    rec_log.record(tmp_cfg, _snap(team_id="1"), rep, now=t1, mine=False)
    rec_log.record(tmp_cfg, snap, rep, now=t1.replace(day=7))
    df = pd.read_parquet(rec_log.path(tmp_cfg))
    assert len(df) == 3 and sorted(df["logged_at"].str[:13]) == ["2026-10-06T15", "2026-10-06T20", "2026-10-07T15"]


def test_grading_reads_the_last_run_before_kickoff():
    kick = datetime(2026, 10, 9, 0, 20, tzinfo=UTC)                     # Thursday night
    base = {"season": 2026, "week": 5, "team_id": "0", "kind": "move", "kickoff": None}
    df = pd.DataFrame([
        {**base, "add_id": "1", "logged_at": "2026-10-07T10:00:00+00:00"},
        {**base, "add_id": "2", "logged_at": "2026-10-08T10:00:00+00:00"},   # the last run before kickoff
        {**base, "add_id": "3", "logged_at": "2026-10-09T10:00:00+00:00"},   # after it
    ])
    out = rec_log.final_rows(df, {5: kick})
    assert list(out["add_id"]) == ["2"]


def test_edges_score_missed_games_as_zero_and_wait_for_the_horizon():
    hist = pd.DataFrame({"player_id": ["00-1", "00-1", "00-2", "00-2", "00-2"], "season": 2026,
                         "week": [5, 7, 5, 6, 7], "fantasy_points_ppr": [20.0, 10.0, 8.0, 8.0, 8.0]})
    df = pd.DataFrame([{"season": 2026, "week": 5, "kind": "move", "add_id": "1", "add_nfl": "00-1",
                        "add_pos": "RB", "add_team": "KC", "drop_id": "2", "drop_nfl": None, "drop_pos": "RB",
                        "drop_team": "KC", "p_hit": 0.7, "p_weeks": 3}])
    out = rec_log.outcomes(df, hist, None, {"2": "00-2"}, last_week=7)
    assert out["edge_1 week"].iloc[0] == pytest.approx(12.0)
    assert out["edge_3 weeks"].iloc[0] == pytest.approx(30.0 - 24.0)     # week 6 missed: 0
    early = rec_log.outcomes(df, hist, None, {"2": "00-2"}, last_week=6)
    assert np.isnan(early["edge_3 weeks"].iloc[0]) and early["edge_rest"].iloc[0] == pytest.approx(20.0 - 16.0)


def test_units_are_graded_on_their_own_results():
    units = pd.DataFrame({"season": 2026, "week": 5, "position": ["DST", "DST"], "team": ["BUF", "NYJ"],
                          "actual_points": [12.0, 3.0]})
    df = pd.DataFrame([{"season": 2026, "week": 5, "kind": "stream", "add_id": "10", "add_nfl": None,
                        "add_pos": "DST", "add_team": "BUF", "drop_id": "11", "drop_nfl": None,
                        "drop_pos": "DST", "drop_team": "NYJ", "p_hit": 0.6, "p_weeks": 1}])
    hist = pd.DataFrame(columns=["player_id", "season", "week", "fantasy_points_ppr"])
    out = rec_log.outcomes(df, hist, units, {}, last_week=5)
    assert out["edge_1 week"].iloc[0] == pytest.approx(9.0)
    cal = rec_log.calibration(out)
    assert cal == [{"band": "60%-70%", "n": 1, "said": 0.6, "happened": 1.0}]
