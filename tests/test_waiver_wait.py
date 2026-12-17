"""Offline checks for the one-week waiver replay."""

import numpy as np
import pandas as pd
import pytest

from scripts import grade_wait, score_wait
from scripts.check_wire_survival import status
from streamer.league.model import PlayerRow
from streamer.roster import league_replay as lr, season, waiver_wait as wait
from streamer.roster.title_moves import TitleEngine, TitleMove
from test_season import _league


def league():
    snap = _league([1., .9, 1., 1.1])
    snap.profile = "replay"
    for i, team in enumerate(snap.teams):
        team.waiver_rank = i + 1
    add = PlayerRow(player_id="waiver", name="Waiver", team="LA", position="WR", eligible_slots=["WR", "FLEX"],
                    projection=20., ros_value=20., projection_sd=6., outcome_sd=6., on_waivers=True)
    snap.free_agents = [add]
    return snap, add, snap.my_team.roster[-2]


@pytest.mark.parametrize("fmt", [lr.ESPN, lr.YAHOO])
def test_visible_levels_match_realized_lineup_rule(fmt):
    snap, add, drop = league()
    rows = [p for p in snap.my_team.roster if p is not drop] + [drop, add]
    # Add on bye, then an upgrade. Nobody can occupy a position and FLEX twice.
    levels = np.array([[p.projection for p in rows]] * 2)
    levels[0, -1] = 0
    np.testing.assert_array_equal(wait.improves([p.position for p in rows], levels, fmt.slot_counts),
                                  [False, True])
    for level in levels:
        add.projection = level[-1]
        projected = wait.projected_lineup([p.position for p in rows], level[None, :], fmt.slot_counts)
        assert projected[0] == pytest.approx(sum(p.projection for p in lr.best_lineup(rows, fmt.slot_counts)))


def test_rival_priority_and_exercise_are_mutually_exclusive():
    exercise = np.array([True, False])
    def gain(anyone, ahead):
        return wait.advantage(anyone, ahead, exercise, now=10, later=8, base=5,
                              behind_now=4, ahead_next=3, behind_next=2)
    np.testing.assert_allclose(gain(0, 0), [2, 5])
    np.testing.assert_allclose(gain(1, 1), [0, 0])
    np.testing.assert_allclose(gain(1, 0), [6, 6])
    # Ahead today cancels, behind today gets 4 on a pass. Half survive.
    np.testing.assert_allclose(gain(.5, .2), [8 - .3 * 4 - .5 * (.2 * 3 + .8 * 8),
                                             8 - .3 * 4 - .5 * (.2 * 3 + .3 * 2 + .5 * 5)])
    with pytest.raises(ValueError):
        gain(.2, .3)


def test_second_window_uses_new_projection_and_requires_original_pair():
    snap, add, drop = league()
    pair = (add.player_id, drop.player_id)
    assert grade_wait.request(snap, pair, True)[1] == "submitted"
    add.on_bye = True
    assert grade_wait.request(snap, pair, True)[1] == "declined"
    add.on_bye = False
    add.projection = 1.
    add.actual_points = 50.
    assert grade_wait.request(snap, pair, True)[1] == "declined"
    snap.my_team.roster.remove(drop)
    assert grade_wait.request(snap, pair, True)[1] == "illegal"
    snap.free_agents.clear()
    assert grade_wait.request(snap, pair, True)[1] == "missing"
    snap.teams[1].roster.append(add)
    assert grade_wait.request(snap, pair, True)[1] == "rival"


def test_resolution_rolls_winner_only_and_does_not_release_failed_cut():
    for order in ([0, 1, 2, 3], [1, 0, 2, 3]):
        snap, add, drop = league()
        held, next_order, won = grade_wait.clear(snap, order, 0, (add, drop))
        assert next_order == order[1:] + order[:1]
        assert won == (order[0] == 0)
        assert add.player_id in held[order[0]]
        assert (drop.player_id in held[0]) != won


def test_paired_simulation_respects_review_date_and_horizon(monkeypatch, cfg):
    monkeypatch.setattr(season, "nfl_byes", lambda *args: {})
    snap, add, drop = league()
    engine = TitleEngine(snap, cfg, n_sims=150, seed=541)
    move = TitleMove(add, drop, 0., 0., 0., .001, "claim")
    visible = engine.model.futures.levels
    column = engine.model.pid[add.player_id]
    k = engine.model.lag + 1
    visible[:, column, k] = 0
    visible[:, column, k + 1:] = 99
    assert wait.price(engine, move)["exercise"] == 0.
    visible[:, column, k] = 99
    assert wait.price(engine, move)["exercise"] == 1.
    engine.model.lag = len(engine.model.weeks) - 1
    with pytest.raises(ValueError):
        wait.price(engine, move)


def test_absent_from_wire_is_not_a_rival_claim():
    data = {"teams": [{"roster": [{"player_id": 1}], "is_mine": True},
                      {"roster": [{"player_id": 2}], "is_mine": False}],
            "free_agents": [{"player_id": 3}]}
    assert [status(data, str(i)) for i in range(1, 5)] == ["ours", "rival", "listed", "missing"]


def test_incomplete_batch_rejected_and_no_claim_included(tmp_path):
    row = {f"{arm}_{m}": x for m in score_wait.METRICS for arm, x in [("now", 1), ("wait", 0), ("hold", 0)]}
    g = pd.DataFrame([dict(row, season=2022, seed=2022101, eligible=True, defer=True, safe_defer=False),
                      dict(row, season=2022, seed=2022102, eligible=False)])
    g.to_csv(tmp_path / "wait-espn-2022.csv", index=False)
    with pytest.raises(ValueError, match="Incomplete"):
        score_wait.read(tmp_path, "espn", 24)
    scores = {key: frame.titles.sum() for key, frame, _ in score_wait.policies(g)}
    assert scores == {"Now": 2, "Proposal": 1, "Review": 1, "Hold": 1, "Assured": 2, "Skip": 1}


@pytest.mark.parametrize("turns,protect,available", [
    ([0, 1, 2, 3], False, False), ([0, 1, 2, 3], True, True), ([1, 0, 2, 3], True, False)
])
def test_review_can_precede_only_lower_priority_coverage(turns, protect, available):
    snap, add, drop = league()
    for player in snap.teams[1].roster:
        if player.position == "WR":
            player.on_bye = True
    pair = (add.player_id, drop.player_id)
    grade_wait.cover(snap, turns, 0, pair if protect else None)
    assert (add in snap.free_agents) == available
    assert (add in snap.teams[1].roster) != available
