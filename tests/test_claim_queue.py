"""Reachable rosters, mutually exclusive claims, and the cost of priority."""

from types import SimpleNamespace

import numpy as np
import pytest

from streamer.roster.claim_queue import Planner, outcomes
from test_season import _league
from test_title_moves import _fa


def target(pid, position="RB"):
    player = _fa(pid, position, 16.0)
    player.on_waivers = True
    return player


def probabilities(queue, rolling=True, shared=False):
    odds = {"A": (0.8, 0.3), "B": (0.6, 0.2)}
    branches = outcomes(queue, odds, rolling, shared)
    assert sum(b.probability for b in branches) == pytest.approx(1)
    return {b.acquired: b.probability for b in branches}


def test_priority_is_spent_only_on_success():
    queue = ((target("A"), target("X")), (target("B"), target("Y")))
    assert probabilities(queue) == pytest.approx({(): .06, (0,): .42, (1,): .24, (0, 1): .28})
    assert probabilities(queue, rolling=False)[0, 1] == pytest.approx(.56)
    assert probabilities(queue, shared=True) == pytest.approx({(): .2, (0,): .3, (1,): .1, (0, 1): .4})


def test_one_cut_cannot_buy_two_players():
    cut = target("X")
    queue = ((target("A"), cut), (target("B"), cut))
    assert probabilities(queue) == pytest.approx({(): .06, (0,): .7, (1,): .24})


def engine():
    snap = _league([1.0] * 4)
    snap.free_agents = [target("A"), target("B", "WR"), target("C")]
    return SimpleNamespace(snapshot=snap, me=snap.my_team, base_won=np.zeros(100),
                           priority_waivers=True, priority_cost=lambda pid: .01,
                           claim_odds=lambda p: {"A": (.8, .3), "B": (.6, .2), "C": (0., 0.)}[p.player_id],
                           _won=lambda ids: np.full(100, float("A" in ids or "B" in ids)))


def test_branch_value_cost_and_instructions():
    e = engine()
    a, b, c = e.snapshot.free_agents
    x, y = [p for p in e.me.roster if p.position == "RB"][:2]
    c.on_waivers = False
    planner = Planner(e)
    price = planner.price(((c, y), (a, x), (b, x)))
    assert price.cost == pytest.approx(.94 * .01)
    assert price.value == pytest.approx(.94 - .0094)
    assert "if #2 fails" in price.instructions()[2]
    assert "24.0%" in price.instructions()[2]
    assert planner.price(((a, x), (c, y))) is None
    assert planner.price(((c, y),)).cost == 0
    assert planner.price(((a, x), (b, y))).cost == pytest.approx(.0094)


def test_reject_a_plan_legal_only_if_both_succeed():
    e = engine()
    a, b, _ = e.snapshot.free_agents
    rb, wr = [next(p for p in e.me.roster if p.position == pos) for pos in ("RB", "WR")]
    e.snapshot.rules["position_limits"] = {"WR": 3}
    # A clears a WR spot for B, but missing A would leave four receivers.
    assert Planner(e).price(((a, wr), (b, rb))) is None
    assert Planner(e).price(((a, rb), (b, wr))) is not None


def test_unknown_status_locked_roster_and_invalid_ir():
    e = engine()
    a, b, c = e.snapshot.free_agents
    rb = next(p for p in e.me.roster if p.position == "RB")
    a.on_waivers = None
    b.locked = True
    assert Planner(e).price(((a, rb),)) is None
    assert Planner(e).price(((b, rb),)) is None
    e.me.roster[0].slot = "IR"
    assert Planner(e).price(((c, rb),)) is None


def test_replay_miss_uses_backup_before_later_rival_and_success_goes_last():
    from scripts.grade_claims import clear

    e = engine()
    a, b, c = e.snapshot.free_agents
    a.ros_value, b.ros_value, c.ros_value = 25., 23., 21.
    x, y = [p for p in e.me.roster if p.position == "RB"][:2]
    order, won = clear(e.snapshot, [1, 0, 2, 3], 0, ((a, x), (b, x), (c, y)))
    assert won == [1]
    assert order == [3, 1, 0, 2]
    assert b in e.me.roster and x not in e.me.roster and y in e.me.roster
    assert a in e.snapshot.teams[1].roster and c in e.snapshot.teams[2].roster


def test_replay_second_success_returns_to_back_and_skips_spent_cut():
    from scripts.grade_claims import clear

    e = engine()
    a, b, c = e.snapshot.free_agents
    b.ros_value, c.ros_value = 20., 1.
    x, y = [p for p in e.me.roster if p.position == "RB"][:2]
    order, won = clear(e.snapshot, [0, 1, 2, 3], 0, ((a, x), (b, x), (c, y)))
    assert won == [0, 2]
    assert order == [2, 3, 1, 0]
    assert a in e.me.roster and c in e.me.roster and b in e.snapshot.teams[1].roster


@pytest.mark.parametrize("confirm_edge", [True, False])
def test_queue_requires_a_fresh_gain_over_single(monkeypatch, confirm_edge):
    from streamer.roster import claim_queue

    e = engine()
    e.cfg, e.objective, e._seed, e._args = None, "title", 22, {}
    e.worth_mean = lambda: {}
    a, b, _ = e.snapshot.free_agents
    x = next(p for p in e.me.roster if p.position == "RB")
    moves = [SimpleNamespace(add=p, drop=x, how="") for p in (a, b)]

    def independent(snap, cfg, seed, confirm):
        assert seed != e._seed and not confirm
        fresh = SimpleNamespace(**vars(e))
        if not confirm_edge:
            fresh._won = lambda ids: np.full(100, float("B" in ids))
        return fresh

    monkeypatch.setattr(claim_queue, "TitleEngine", independent)
    result = claim_queue.recommend(e, moves, ((b, x),))
    assert len(result.single.queue) == 1
    assert len(result.candidate.queue) == 2
    assert result.chosen is (result.candidate if confirm_edge else result.incumbent)
