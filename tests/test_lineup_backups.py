"""Lineup screens use only the current roster, current forecasts and published byes."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_league_replay import _p

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def rules(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import grade_lineup_backups
    return grade_lineup_backups


def board(week=8):
    core = _p("first", "WR", 12, team="KC")
    cut = _p("cut", "WR", 6, team="MIA")
    team = SimpleNamespace(roster=[core, cut], waiver_rank=1, team_id="0")
    return SimpleNamespace(my_team=team, starting_slots={"WR": 1}, teams=list(range(10)), week=week)


def test_gain_compares_against_starter_and_accounts_for_upcoming_byes(rules):
    snap = board()
    cut = snap.my_team.roster[-1]
    add = _p("add", "WR", 10, team="BUF")
    assert rules.gain(snap, add, cut, {}, False) == 0
    assert rules.gain(snap, add, cut, {"KC": {9}}, False) == 3
    assert rules.gain(snap, add, cut, {"KC": {9}, "BUF": {9}}, False) is None
    add.return_week = 10
    assert rules.gain(snap, add, cut, {"KC": {9}}, False) is None
    assert not add.on_bye and add.projection == 10


def test_lost_depth_rejects_current_upgrade(rules):
    snap = board()
    cut = snap.my_team.roster[-1]
    add = _p("add", "WR", 20, team="BUF")
    assert rules.gain(snap, add, cut, {"KC": {10}, "BUF": {10}}, False) is None
    snap.my_team.roster.append(_p("other", "WR", 8, team="LA"))
    assert rules.gain(snap, add, cut, {"KC": {10}, "BUF": {10}}, False) == 14


def test_playoff_bye_and_week_17_cap(rules):
    snap = board(15)
    cut = snap.my_team.roster[-1]
    add = _p("add", "WR", 13, proj=18)
    assert rules.gain(snap, add, cut, {}, True) == 1.25
    snap.week = 17
    assert rules.gain(snap, add, cut, {}, False) == 6
    assert rules.premium(1, 10, 17) == 0
    assert rules.premium(1, 10, 16) == .75


def test_high_priority_has_a_higher_bar_and_options_are_reordered(rules, monkeypatch):
    snap = board()
    cut = snap.my_team.roster[-1]
    a, b = _p("a", "WR", 12, proj=14), _p("b", "WR", 12, proj=16)
    monkeypatch.setattr(rules, "backups", lambda *args: {"target": [(a, cut), (b, cut)]})
    screen = rules.Screen(SimpleNamespace(cfg=None, bye={}, year=2025))
    assert screen(snap, []) == {"target": [(b, cut)]}
    assert screen.counts["rejected_priority"] == 1
    snap.my_team.waiver_rank = 10
    assert screen(snap, []) == {"target": [(b, cut), (a, cut)]}


def test_no_future_cancellation_leak_or_schedule_mutation(rules):
    data = SimpleNamespace(cfg=None, bye={"BUF": {7, 17}, "CIN": {10, 17}}, year=2022)
    assert rules.Screen(data).byes == {"BUF": {7}, "CIN": {10}}
    assert 17 in data.bye["BUF"]


def test_fresh_policy_panel_and_tables(rules, capsys):
    import pandas as pd
    from score_lineup_backups import report, validate
    frame = pd.read_csv(ROOT / "reports/lineup_backups.csv")
    report(frame)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    with pytest.raises(ValueError, match="unmatched"):
        validate(frame.iloc[1:])
    with pytest.raises(ValueError, match="screening"):
        validate(frame.assign(considered=0))
