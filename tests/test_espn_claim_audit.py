"""Synthetic same-board clearance, priority threshold and policy controls."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_league_replay import _p
from test_rival_queues import teams

from streamer.roster import championship_replay as cr
from streamer.roster import league_replay as lr


@pytest.fixture(autouse=True)
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))


def test_shadow_rolls_without_mutating_teams_or_wire():
    from trace_espn import shadow
    a, b, idle = teams()
    state = cr.State([a, b, idle], [0, 1, 2], [])
    x, y = [_p(k, "WR", 17) for k in "xy"]
    x.on_waivers = y.on_waivers = True
    pool = {"x": x, "y": y}
    first, next_cut = b.roster[-2:]
    queues = {0: [(x, a.roster[-1])], 1: [(x, first)]}
    baseline = shadow(state, pool, queues, 1, queues[1])
    other = shadow(state, pool, queues, 1, [*queues[1], (y, next_cut)])
    assert other - baseline == {"y"} and baseline - other == {next_cut.player_id}
    assert first in b.roster and next_cut in b.roster and x not in a.roster
    assert state.order == [0, 1, 2] and state.stats == {}
    assert not a.acquisitions and not b.acquisitions and len(pool) == 2
    assert x.on_waivers and y.on_waivers


def test_priority_charge_must_cross_claim_threshold():
    from trace_espn import priority_blocked
    m = SimpleNamespace(drop=_p("d", "TE", 7), how="", add=_p("a", "WR", 9),
                        verdict="lean", net=.001, noise=.002, priority_cost=.004)
    assert priority_blocked(m)
    m.noise = .01
    assert not priority_blocked(m)
    m.noise = 0
    m.net = .005
    assert not priority_blocked(m)


def test_idle_only_uses_first_safe_upgrade(monkeypatch):
    import grade_espn_policies as g
    team = teams()[0]
    team.roster.append(_p("extra", "WR", 1))
    bad, ok = _p("bad", "WR", 12), _p("ok", "WR", 10)
    snap = SimpleNamespace(my_team=team, starting_slots=lr.SLOTS, free_agents=[bad, ok])
    monkeypatch.setattr(g.cr.sanity, "move_problems", lambda s, a, c: a is bad)
    chosen = g.idle(snap, None, [])
    assert len(chosen) == 1 and chosen[0][0] == ok
    existing = [(bad, team.roster[-1])]
    assert g.idle(snap, None, existing) is existing


def test_guard_removes_only_negative_swaps_in_order():
    from grade_espn_policies import guard
    moves = [(_p(str(i), "WR", i), _p("cut" + str(i), "WR", 4)) for i in [6, 3, 4]]
    assert guard(None, None, moves) == [moves[0], moves[2]]


def test_same_board_trace_reconciles_to_season_totals(capsys):
    import pandas as pd
    from score_espn_trace import ROOT, report
    trace = pd.read_csv(ROOT / "reports/espn_claim_trace.csv")
    prior = pd.read_csv(ROOT / "reports/pickup_replay.csv")
    report(trace, prior)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    trace.loc[(trace.policy == "engine") & (trace.won == 1), "won"] = 0
    with pytest.raises(ValueError, match="Mismatch in won"):
        report(trace, prior)


def test_fresh_policies_pairing_and_scores(capsys):
    import pandas as pd
    from grade_espn_policies import ROOT, report
    panel = pd.read_csv(ROOT / "reports/espn_policies.csv")
    report(panel)
    assert capsys.readouterr().out in (ROOT / "DECISIONS.md").read_text()
    with pytest.raises(ValueError, match="fresh panel"):
        report(panel.iloc[1:])
