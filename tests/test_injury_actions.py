"""Game-day watch, lock and execution evidence."""
from types import SimpleNamespace
from pathlib import Path
import json

import pandas as pd
import pytest

from streamer.league.model import PlayerRow
from streamer.roster import injury_actions as actions, lineup, deadlines
from test_forecast_deadlines import schedule, EARLY, KICK


def fixture():
    def player(i, slot, t, pts):
        return PlayerRow(player_id=i, nfl_id=i, name="<"+i+">", position="WR", team="KC",
                         kickoff=t.isoformat(), slot=slot, projection=pts, projection_sd=4., outcome_sd=4.)
    q = player("starter", "WR", KICK, 16.)
    q.play_probability = .7
    q.status = "Q"
    b = player("reserve", "BE", KICK, 9.)
    e = player("early", "BE", KICK-pd.Timedelta(minutes=90), 10.)
    snap = SimpleNamespace(my_team=SimpleNamespace(roster=[q, b, e]), week=7, season=2026,
                           synced_at=EARLY.isoformat())
    return snap, q, b, e


def optimize(snap):
    return lineup.optimise(snap.my_team.roster, {"WR": 1}, None, n_sims=500)


def test_warning_and_recalculation():
    snap, q, b, e = fixture()
    opt = optimize(snap)
    assert opt.fallbacks[0].priced == b
    html = actions.card(snap, opt)
    assert "11:30 AM ET" in html and "1:00 PM ET" in html
    assert "&lt;early&gt; locks before" in html and "&lt;reserve&gt;" in html
    assert "<starter>" not in html
    q.status = "OUT"
    q.projection = 0.
    e.locked = True
    html = actions.card(snap, optimize(snap))
    assert "Act now" in html and "Start &lt;reserve&gt;" in html
    q.locked = True
    assert not actions.card(snap, optimize(snap))


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_lock_and_observation(tmp_cfg, profile, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from grade_injury_actions import result
    cfg = tmp_cfg.for_profile(profile)
    schedule(cfg)
    snap, x, b, _ = fixture()
    opt = optimize(snap)
    assert actions.record(snap, opt, cfg, KICK) == 0
    assert actions.record(snap, opt, cfg, EARLY) == 1
    assert actions.record(snap, opt, cfg, EARLY) == 0
    path = cfg.results_dir / "injury_actions.json"
    games = deadlines.calendar(cfg, 2026)[0]
    def row():
        return list(json.loads(path.read_text()).values())[0]
    assert result(row(), games, {}) == ("pending", None)
    x.slot, b.slot = "BE", "WR"
    snap.synced_at = KICK.isoformat()
    assert actions.record(snap, opt, cfg, KICK) == 1
    assert result(row(), games, {}) == ("matched_pending", None)
    labels = {("KC", "starter"): dict(source="inactive", score=0),
              ("KC", "reserve"): dict(source="stats", score=13)}
    assert result(row(), games, labels) == ("matched_inactive", 13)
    labels["KC", "starter"]["source"] = "stats"
    assert result(row(), games, labels) == ("matched_without_inactive", None)
    schedule(cfg, "11:00")
    assert result(row(), deadlines.calendar(cfg, 2026)[0], labels) == ("invalid", None)


def test_one_matchup_not_two_saved_wins(tmp_cfg, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import grade_injury_actions as grader
    schedule(tmp_cfg)
    tmp_cfg.results_dir.mkdir(exist_ok=True, parents=True)
    path = tmp_cfg.results_dir / "injury_actions.json"
    path.write_text(json.dumps({str(i): dict(season=2026, week=7, backup=str(i)) for i in range(2)}))
    monkeypatch.setattr(grader, "result", lambda *args: ("matched_inactive", 6.))
    monkeypatch.setattr(grader, "margin", lambda *args: 10.)
    assert grader.grade(tmp_cfg)["estimated_wins_saved"] == 1
    monkeypatch.setattr(grader, "margin", lambda *args: 12.)
    assert grader.grade(tmp_cfg)["estimated_wins_saved"] == 0
    monkeypatch.setattr(grader, "margin", lambda *args: None)
    assert grader.grade(tmp_cfg)["estimated_wins_saved"] is None
