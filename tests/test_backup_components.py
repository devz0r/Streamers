"""Independent backup thresholds, deterministic shared decisions and paired scoring."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from test_league_replay import _p
from test_lineup_backups import board

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_switches_change_only_their_thresholds(monkeypatch):
    import grade_lineup_backups as g
    from grade_backup_components import SWITCHES
    snap = board()
    snap.my_team.waiver_rank = 4  # one point of future priority
    cut = snap.my_team.roster[-1]
    choices = [(_p(str(i), "WR", 12, proj=12 + i), cut) for i in [.25, 1., 1.5, 2.5]]
    monkeypatch.setattr(g, "backups", lambda *args: {"primary": choices})
    data = SimpleNamespace(year=2025, cfg=None, bye={})
    policies = {a: g.Screen(data, require_gain=f, charge_priority=p) for a, (f,p) in SWITCHES.items()}
    assert {a: len(rule(snap, [])["primary"]) for a, rule in policies.items()} == {
        "neither": 4, "priority": 3, "lineup": 2, "both": 1}
    assert policies["both"](snap, []) == g.Screen(data)(snap, [])
    snap.week = 17
    assert policies["priority"](snap, []) == policies["neither"](snap, [])
    assert policies["both"](snap, []) == policies["lineup"](snap, [])


class Board:
    def __init__(self):
        self.players = [_p("add", "WR", 12), _p("cut", "WR", 6)]

    def all_players(self):
        return self.players


def test_memo_binds_current_objects_and_invalidates_on_board_or_key_change():
    from grade_backup_components import memoized
    calls = []

    @memoized
    def choose(snap, cfg, key):
        calls.append(key)
        return [tuple(snap.players)]

    a = Board()
    b = deepcopy(a)
    choose(a, None, 1)
    assert choose(b, None, 1)[0][0] is b.players[0]
    b.players[0].projection = 4
    choose(b, None, 1)
    choose(a, None, 2)
    assert calls == [1, 1, 2]


def test_do_not_cache_mutating_decisions():
    from grade_backup_components import memoized

    @memoized
    def choose(snap, cfg, key):
        snap.mutated = True
        return []

    for snap in (Board(), Board()):
        choose(snap, None, 1)
        assert snap.mutated


def test_four_comparisons_use_stricter_threshold_and_year_sensitivity():
    from score_backup_components import compare
    years = pd.Index([y for y in range(2022, 2026) for _ in range(30)], name="season")
    delta = pd.Series(0, index=years)
    assert compare(delta)[-2:] == (1., False)
    delta.iloc[:10] = 1
    assert not compare(delta)[-1]
    delta.iloc[6:10] = 0
    delta.iloc[30] = 1
    assert compare(delta)[-2:] == (.015625, False)
    delta.iloc[31] = 1
    assert compare(delta)[-1]


def test_component_panel_and_archived_tables(capsys):
    from score_backup_components import report, validate
    d = pd.read_csv(ROOT / "reports/backup_components.csv")
    report(d)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    with pytest.raises(ValueError, match="unmatched"):
        validate(d.iloc[1:])
    with pytest.raises(ValueError, match="Same acquisitions"):
        validate(d.assign(acquisition_path=0))
    # Preserve option totals while falsely charging an inactive switch.
    row = d[(d.arm == "lineup") & (d.rejected_gain > 0)].index[0]
    d.loc[row, "rejected_gain"] -= 1
    d.loc[row, "rejected_priority"] += 1
    with pytest.raises(ValueError, match="Disabled"):
        validate(d)
