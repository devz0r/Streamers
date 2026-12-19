"""Conditional backups preserve primary requests and only spend priority on wins."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_league_replay import _p
from test_rival_queues import teams

from streamer.roster import championship_replay as cr

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))


def test_plan_reserves_primary_targets_and_reuses_exact_cut():
    from grade_espn_backups import backups
    group = teams()
    mine = group[0]
    one, two = mine.roster[-2:]
    a, b, c, d, e = [_p(k, "WR", 12-i) for i, k in enumerate("abcde")]
    snap = SimpleNamespace(teams=group, my_team=mine,
                           free_agents=[e, b, c, d, a, _p("low", "WR", 2), _p("other", "RB", 30)])
    primary = [(a, one), (b, two)]
    assert backups(snap, []) == {}
    assert backups(snap, [(a, one), (b, one)]) == {}
    assert backups(snap, primary) == {"a": [(c, one), (d, one)], "b": [(e, two)]}
    assert primary == [(a, one), (b, two)]


@pytest.mark.parametrize("taken", [0, 1, 2, 3])
def test_only_losses_unlock_next_option(taken):
    from grade_rival_queues import clear
    a, b, mine = teams()
    state = cr.State([a, b, mine], [0, 1, 2], [])
    x, y, z = [_p(k, "WR", 12) for k in "xyz"]
    pool = {p.player_id: p for p in [x, y, z]}
    cut = mine.roster[-1]
    queues = {0: [(x, a.roster[-1])][:taken], 1: [(y, b.roster[-1])][:max(0, taken-1)],
              2: [(x, cut)]}
    if taken == 3:
        # Third rival needs to beat our team to the second alternative.
        extra = teams()[0]
        extra.team_id = "3"
        for player in extra.roster:
            player.player_id = "extra" + player.player_id
        state.teams.append(extra)
        state.order.insert(2, 3)
        queues[3] = [(z, extra.roster[-1])]
    clear(state, pool, queues, 2, backups={"x": [(y, cut), (z, cut)]})
    assert state.stats["attempts"] == min(taken, 2)
    assert state.stats["rescued"] == int(taken in (1, 2))
    assert state.stats["second_wins"] == int(taken == 2)
    assert state.stats["lost"] == taken
    assert mine.acquisitions == int(taken < 3)
    if taken < 3:
        assert [x, y, z][taken] in mine.roster and cut not in mine.roster
        assert state.order[-1] == 2
    else:
        assert cut in mine.roster and state.order[0] == 2
    cr.check(state)


def test_later_primary_precedes_activated_backup():
    from grade_rival_queues import clear
    a, mine, rival = teams()
    state = cr.State([a, mine, rival], [0, 1, 2], [])
    x, y, z = [_p(k, "WR", 14) for k in "xyz"]
    pool = {p.player_id: p for p in (x, y, z)}
    cut, other = mine.roster[-2:]
    clear(state, pool, {0: [(x, a.roster[-1])], 1: [(x, cut), (z, other)],
                        2: [(y, rival.roster[-1])]}, 1, backups={"x": [(y, cut)]})
    assert y in rival.roster and z in mine.roster and cut in mine.roster
    assert state.stats["backup_lost"] == 1 and state.stats["rescued"] == 0
    cr.check(state)


def test_illegal_primary_does_not_activate_backup():
    from grade_rival_queues import clear
    state = cr.State(teams(), [0, 1, 2], [])
    x, y = _p("x", "WR", 10), _p("y", "WR", 9)
    cut = state.teams[0].roster[0]
    clear(state, {"x": x, "y": y}, {0: [(x, cut)]}, 0, backups={"x": [(y, cut)]})
    assert state.stats["illegal"] == 1 and not state.stats["attempts"]
    assert state.order == [0, 1, 2]


def test_frozen_pairs_and_backup_accounting(capsys):
    import pandas as pd
    from score_espn_backups import report, validate
    panel = pd.read_csv(ROOT / "reports/espn_backups.csv")
    report(panel)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    with pytest.raises(ValueError, match="unmatched"):
        validate(panel.iloc[1:])
    with pytest.raises(ValueError, match="Inconsistent"):
        validate(panel.assign(attempts=0))
