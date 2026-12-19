"""Synthetic checks for recorded starts, roster stints and isolated priority effects."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_league_replay import _p
from test_rival_queues import teams

from streamer.roster import championship_replay as cr
from streamer.roster import league_replay as lr

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_replacement_allows_flex_reassignment_and_excludes_byes():
    from trace_waiver_usage import replacement
    rows = teams()[0].roster
    lineup = lr.best_lineup(rows, lr.SLOTS)
    rb = _p("r", "RB", 9)
    bye = _p("bye", "WR", 30)
    bye.on_bye = True
    starter = next(p for p in lineup if p.position == "WR")
    assert replacement(starter, lineup, [*rows, rb, bye], lr.SLOTS) == rb
    assert replacement(lineup[0], lineup, [*rows, rb, bye], lr.SLOTS) is None


def test_bye_drop_and_reacquisition_start_a_new_stint():
    from trace_waiver_usage import Trace
    state = cr.State(teams(), [0, 1, 2], [])
    t = state.teams[0]
    snap = SimpleNamespace(my_team=t, starting_slots=lr.SLOTS)
    trace = Trace({(3, "x"): 5})
    x = _p("x", "WR", 18)
    for w in range(2, 6):
        trace.before(w, state, {}, {0: []}, 0, None)
        if w in [2, 5]:
            trace.win(0, x, t.roster[-1], 1)
            t.roster[-1] = x
        trace.after(snap, lr.best_lineup(t.roster, lr.SLOTS), w != 2)
        if w == 3:
            t.roster[-1] = _p("new", "WR", 1)
    first, second = trace.stints
    assert first["dropped"] == 4 and first["last"] == 3 and first["games"] == 1
    assert first["starts"][0][:2] == [3, 5]
    assert second["week"] == 5 and second["starts"][0][:2] == [5, 0.]


def test_backup_priority_cost_changes_later_primary_without_mutating_actual_path():
    from grade_rival_queues import clear
    from trace_waiver_usage import Trace
    state = cr.State(teams(), [1, 0, 2], [])
    t, rival, other = state.teams
    snap = SimpleNamespace(my_team=t, starting_slots=lr.SLOTS)
    trace = Trace({})
    x, y, z = [_p(k, "WR", 18) for k in "xyz"]
    cut = t.roster[-1]
    pool = {"x": x, "y": y}
    requests = {0: [(x, cut)], 1: [(x, rival.roster[-1])]}
    backups = {"x": [(y, cut)]}
    trace.before(2, state, pool, requests, 0, backups)
    clear(state, pool, requests, 0, backups=backups, on_win=trace.win)
    trace.after(snap, [], False)
    assert trace.free == trace.saved == [0, 2, 1]
    assert state.order == [2, 1, 0]
    pool = {"z": z}
    requests = {0: [(z, y)], 2: [(z, other.roster[-1])]}
    trace.before(3, state, pool, requests, 0, None)
    assert z not in t.roster and z in pool.values() and state.order == [2, 1, 0]
    clear(state, pool, requests, 0, on_win=trace.win)
    trace.after(snap, [], True)
    row = trace.requests[-1]
    assert row["actual"] == 0 and row["free"] == row["saved"] == 1
    assert row["backup_week"] == 2 and z in other.roster and y in t.roster
    assert trace.free == [0, 1, 2]


def test_primary_win_resets_only_the_backup_waiver():
    from trace_waiver_usage import Trace
    state = cr.State(teams(), [0, 1, 2], [])
    trace = Trace({})
    trace.before(2, state, {}, {0: []}, 0, None)
    trace.win(0, _p("x", "WR", 11), state.teams[0].roster[-1], 0)
    trace.after(SimpleNamespace(my_team=state.teams[0]), [], False)
    assert trace.saved == [0, 1, 2]
    assert trace.free == [1, 2, 0]


def test_committed_stints_and_requests_reconcile(capsys):
    import pandas as pd
    from score_waiver_usage import read, report, validate
    folder = ROOT / "reports"
    stints, requests = [read(folder, name) for name in ("stints", "priority")]
    archive = pd.read_csv(folder / "espn_backups.csv")
    report(stints, requests, archive)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    with pytest.raises(ValueError, match="count"):
        validate(stints.iloc[1:], requests, archive)
    with pytest.raises(ValueError, match="priority"):
        validate(stints, requests.assign(free_rank=requests["rank"]), archive)
