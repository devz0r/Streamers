"""Role redistribution, pregame isolation and prospective shadow grading."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from streamer.roster import injury_roles as roles

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def example():
    games = pd.DataFrame(dict(team="KC", game=range(1, 6), week=[11, 12, 13, 15, 16],
                              game_id=list("abcde")))
    stats, forecasts = [], []
    for g in games.itertuples():
        for pid, c, t in [("a", 12, 4), ("b", 4, 2), ("c", 2, 1)]:
            row = dict(team=g.team, game=g.game, week=g.week, player=pid, position="RB")
            stats.append(dict(**row, carries=c, targets=t, goal=1, passing=1, points=14))
            del row["game"]
            forecasts.append(dict(**row, forecast=10 if pid == "b" else 6, status="OUT" if pid == "a" else ""))
    return pd.DataFrame(forecasts), pd.DataFrame(stats), games


def test_split_work_and_previously_observed_performance():
    f, s, games = example()
    d = roles.cases(f, s, games)
    assert d.week.tolist() == [15, 16] and d.player.eq("b").all()
    assert d.previous.tolist() == [0, 1]
    assert d.iloc[0].carries == pytest.approx(12*13/20)
    assert d.iloc[0].targets == pytest.approx(4*7/11)
    assert d.iloc[0].competition == 3
    assert d.iloc[0].goal == d.iloc[0].passing == .5
    s.loc[s.week == 16, ["points", "goal", "passing", "targets", "carries"]] = 999
    pd.testing.assert_frame_equal(d, roles.cases(f, s, games))
    assert roles.cases(f.assign(status="Q"), s, games).empty


def test_missing_play_detail_is_neutral_and_adjustment_bounded():
    model = dict(intercept=1., features={"goal": [2., 1., 10.]})
    d = pd.DataFrame(dict(forecast=[10, 10, 1], goal=[np.nan, 4, 1]))
    assert roles.predict(d, model).tolist() == [11., 13., 0.]


def test_shadow_record_preserves_baseline_and_deadlines(tmp_cfg, monkeypatch):
    from grade_role_shadow import timely
    f, stats, games = example()
    monkeypatch.setattr(roles, "schedule", lambda *args: games)
    monkeypatch.setattr(roles, "history", lambda *args: stats[stats.week < 16])
    monkeypatch.setattr(roles.deadlines, "read", lambda *args: pd.DataFrame())
    stamp = pd.Timestamp("2026-12-27T18:00:00Z")
    rows = [dict(season=2026, week=16, team="KC", nfl_id=p.player, status=p.status, position="RB",
                 blended_projection=p.forecast, game_id="e", deadline=stamp.isoformat())
            for p in f[f.week == 16].itertuples()]
    monkeypatch.setattr(pd.Timestamp, "now", lambda tz: stamp - pd.Timedelta(minutes=1))
    roles.attach(rows, tmp_cfg, 2026, 15)
    assert all(roles.VERSION not in r for r in rows)
    roles.attach(rows, tmp_cfg, 2026, 16)
    assert [r["blended_projection"] for r in rows] == [6, 10, 6]
    assert [roles.VERSION in r for r in rows] == [False, True, False]
    pd.DataFrame([dict(season=2026, week=16, game_id="e", home_team="KC", away_team="DEN",
                       game_type="REG", gameday="2026-12-27", gametime="13:00")]).to_parquet(
                           tmp_cfg.raw_dir / "schedules.parquet")
    assert len(timely(pd.DataFrame(rows), tmp_cfg)) == 1
    rows[1][roles.VERSION + "_at"] = stamp.isoformat()
    assert timely(pd.DataFrame(rows), tmp_cfg).empty


def test_offline_frozen_models_and_live_isolation():
    from grade_injury_roles import evaluate
    d = pd.read_csv(ROOT / "reports/injury_cases.csv")
    models, scores = evaluate(d)
    assert models == json.loads(roles.MODEL.read_text())
    scores.year = scores.year.astype(str)
    expected = pd.read_csv(ROOT / "reports/injury_scores.csv")
    pd.testing.assert_frame_equal(scores, expected, atol=1e-6)
    d.loc[d.year == 2026, "score"] = 500
    assert evaluate(d)[0] == models
