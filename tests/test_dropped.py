"""A drop that helps this week's opponent: time to claim him, and what it costs."""

from __future__ import annotations

import copy
from datetime import datetime
from types import SimpleNamespace as NS

import numpy as np
import pytest

from fixtures_league import _player, snapshot
from streamer.roster import dropped
from streamer.roster import lineup as lu
from streamer.roster.locked import EASTERN
from streamer.roster.matchup import build_report
from streamer.roster.title_moves import TitleEngine
from test_title_moves import _fa, _league, _wire


def _et(day, hour, minute=0):
    month = 12 if day > 20 else 1
    return datetime(2026 if month == 12 else 2027, month, day, hour, minute, tzinfo=EASTERN)


@pytest.mark.parametrize("platform, days, at, clears", [
    ("yahoo", 2, _et(22, 9), _et(25, 4)),            # each seen in the leagues' own syncs
    ("yahoo", 2, _et(23, 4), _et(26, 4)),
    ("yahoo", 2, _et(23, 21), _et(26, 4)),
    ("espn", 1, _et(23, 3, 50), _et(24, 4)),
    ("espn", 1, _et(23, 11), _et(25, 4)),
    ("yahoo", 0, _et(23, 11), _et(23, 11)),
])
def test_when_a_dropped_player_clears(platform, days, at, clears):
    assert dropped.free_at(at, days, platform) == clears


def test_a_claims_drop_leaves_when_the_claim_runs():
    assert dropped.leaves_at(_et(29, 9), True) == _et(30, 4)       # Tuesday: Wednesday's run
    assert dropped.leaves_at(_et(27, 20), True) == _et(30, 4)      # Sunday night too
    assert dropped.leaves_at(_et(31, 9), True) == _et(1, 4)
    assert dropped.leaves_at(_et(29, 9), False) == _et(29, 9)      # a free agent: at once


def _final(cfg, now=None, kick=None):
    """The championship: week 12 of a league whose last week it is."""
    snap = _league([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    snap.platform, snap.synced_at = "yahoo", (now or _et(29, 9)).isoformat()
    _wire(snap, [])
    snap.rules["waiver_days"] = 2
    for t in snap.teams:
        for p in t.roster:
            p.kickoff = (kick or _et(3, 13)).isoformat()
    return snap


def test_in_time_only_when_he_clears_before_kickoff(cfg):
    snap = _final(cfg)
    p, claim, free = snap.my_team.roster[1], _fa("w", "RB", 9.0), _fa("f", "RB", 9.0)
    claim.on_waivers, free.on_waivers = True, False
    assert dropped.in_time(snap, cfg, p, [claim]) and dropped.in_time(snap, cfg, p, [free])
    snap.synced_at = _et(31, 9).isoformat()                         # Thursday: clears Sunday morning ...
    assert dropped.in_time(snap, cfg, p, [free])
    assert not dropped.in_time(snap, cfg, p, [claim])               # ... a claim runs Friday: too late
    p.kickoff = None
    assert not dropped.in_time(snap, cfg, p, [free])


def test_a_star_dropped_in_time_costs_title_odds_this_week(cfg):
    """The last week: he used to join a rival the week after it, at no cost."""
    snap = _final(cfg)
    snap.week = max(w for w, _a, _b in snap.rules["schedule"])
    engine = TitleEngine(snap, cfg, n_sims=1500, candidates=4, confirm=False)
    me = snap.my_team
    star = max((p for p in me.roster if p.position == "RB"), key=lambda p: p.projection)
    star.ros_value = star.projection = 25.0
    add = snap.free_agents[0]
    k = engine.model.lag
    given = engine._dropped_to_rival(star, [add])
    assert given
    for tid, scores in given.items():
        assert scores[:, k].mean() > engine._rival_as_is(snap.team(tid))[:, k].mean()
    engine._dropped_cache.clear()
    snap.synced_at = _et(2, 9).isoformat()                          # Saturday: nobody can have him by Sunday
    for tid, scores in engine._dropped_to_rival(star, [add]).items():
        np.testing.assert_allclose(scores[:, k], engine._rival_as_is(snap.team(tid))[:, k])


def test_a_plan_and_a_single_move_price_the_same_drop_alike(cfg):
    snap = _final(cfg)
    engine = TitleEngine(snap, cfg, n_sims=800, candidates=4, confirm=False)
    add = engine.candidates[0]
    drop = next(p for p in snap.my_team.roster if p.position == "RB")
    drop.projection = drop.ros_value = 25.0
    after = [p for p in snap.my_team.roster if p is not drop] + [add]
    np.testing.assert_array_equal(engine.won_with(after), engine.value_now(add, drop, per_sim=True))


def _week(cfg, chance):
    snap = snapshot(week=3)
    snap.platform, snap.synced_at = "yahoo", _et(29, 9).isoformat()
    snap.rules["waiver_days"] = 2
    add = _player(401, "WR", 19.0, 7.0, "SEA", slot="FA")
    snap.free_agents = [add]
    for p in snap.all_players():
        p.kickoff = _et(3, 13).isoformat()
    report = build_report(snap, cfg, every=True)
    star = max((p for p in snap.my_team.roster if p.position == "RB"), key=lambda p: p.week_value)
    before = report.optimisation.sim.move(add, star)
    dropped.attach(report, NS(cfg=cfg, opponent_claims=lambda d: chance))
    return report, add, star, before


def test_p_win_counts_the_drop_on_the_other_side(cfg):
    report, add, star, before = _week(cfg, 0.5)
    after = report.optimisation.sim.move(add, star)
    assert after.lineup.win_probability < before.lineup.win_probability - 0.01
    assert after.rival_cost == pytest.approx(before.lineup.win_probability - after.lineup.win_probability)
    assert "50% chance of claiming" in dropped.note(after) and star.name in dropped.note(after)
    sure = _week(cfg, 1.0)
    assert sure[0].optimisation.sim.move(sure[1], sure[2]).rival_cost > after.rival_cost
    none = _week(cfg, 0.0)
    got = none[0].optimisation.sim.move(none[1], none[2])
    assert got.lineup.win_probability == none[3].lineup.win_probability and dropped.note(got) == ""


def test_a_drop_no_better_than_the_wire_gives_the_opponent_nothing(cfg):
    report, add, star, _before = _week(cfg, 1.0)
    twin = copy.copy(star)
    twin.player_id, twin.projection = "twin", star.projection + 0.1
    report.snapshot.free_agents.append(twin)
    assert report.optimisation.sim.to_opponent.chance(add, star) is None


def test_the_opponents_started_players_stay_put():
    done = _player(1, "RB", 3.0, 5.0, "PHI", slot="RB")
    done.locked, done.actual_points = True, 3.0
    todo = _player(2, "RB", 8.0, 5.0, "SEA", slot="RB")
    star = _player(3, "RB", 20.0, 5.0, "KC", slot="RB")
    full, gain = dropped.lineup_with({"RB": [done, todo]}, star, {"RB": 2})
    assert {p.player_id for p in full["RB"]} == {done.player_id, star.player_id} and gain == pytest.approx(12.0)
    assert dropped.lineup_with({"RB": [done]}, star, {"RB": 1}) is None
    assert lu._projected(full) == pytest.approx(23.0)
