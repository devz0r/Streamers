"""Offline checks of decision-time information, competing ownership and priority."""
from copy import deepcopy

import numpy as np
import pandas as pd
import pytest

from scripts.competition_archive import incumbent, ownership
from scripts.grade_competition import before, labels, reorder
from scripts.score_competition import score
from streamer.league.model import PlayerRow
from streamer.roster import competition as comp
from streamer.roster.title_moves import pickup_fit
from streamer.roster.waiver_plans import Plan
from test_season import _league


def league():
    snap = _league([1., .8, .9, 1.1])
    for t, rank in zip(snap.teams, [2, 1, 4, 3]):
        t.waiver_rank = rank
    snap.free_agents = [PlayerRow(player_id=str(i), name="", position="RB", team="SEA",
                                  ros_value=v, projection=v, on_waivers=True, percent_owned=25.)
                        for i, v in enumerate([20., 8., 5., 1.])]
    return snap


def test_unknown_owner_and_our_pickup_are_censored():
    w = comp.features(league(), {}, {})
    obs = ownership({"teams": [{"team_id": "1", "roster": [{"player_id": 0}]},
                               {"team_id": "0", "roster": [{"player_id": 1}]}],
                     "free_agents": [{"player_id": 2}]})
    y = w.labels(obs)
    assert y.tolist() == [1, -1, 0, -1]
    flags = comp.targets(w, y)
    assert flags[0].tolist() == [True, True]
    assert flags[2].tolist() == [False, False]
    assert comp.targets(w, w.labels({"0": "2"}))[0].tolist() == [True, False]


def test_pre_batch_priority_activity_need_and_ownership_delta():
    snap = league()
    snap.free_agents[2].on_waivers = False
    snap.free_agents[3].status = "INJURY_RESERVE"
    w = comp.features(snap, {"1": 3}, {"0": 45.})
    assert w.pids == ["0", "1"]
    assert w.ahead.tolist() == [True, False, False]
    assert w.features[0, 0, :5].tolist() == [1., 1., 1., 1.5, 1.]
    assert w.features[0, 0, 7] == -2.
    assert w.features[1, 0, 7] == 0.
    assert w.features[1, 0, 4] == 0.
    snap.teams[1].waiver_rank = 2
    with pytest.raises(ValueError):
        comp.features(snap, {}, {})


def test_later_outcomes_and_missing_labels_do_not_enter_fit():
    w = comp.features(league(), {}, {})
    known = np.array([1, 2, 0, -1])
    past = [(8, w, known)]
    fit = comp.fit(past, 9, "Full")
    altered = deepcopy(w)
    altered.features[-1] = 9999
    other = [(8, altered, known), (9, w, np.zeros(4, int)), (10, w, np.ones(4, int))]
    np.testing.assert_allclose(fit, comp.fit(other, 9, "Full"))
    with pytest.raises(ValueError):
        comp.fit(other, 8, "Full")
    for model in comp.COLUMNS:
        p = comp.predict(w, model, comp.fit(past, 9, model))
        assert np.all((p >= 0.) & (p <= 1.))
        assert np.all(p[:, 1] <= p[:, 0])


def test_no_rival_ahead_or_all_ahead():
    snap = league()
    for rank, ranks in [(1, [2, 3, 4]), (4, [1, 2, 3])]:
        for t, order in zip(snap.teams, [rank, *ranks]):
            t.waiver_rank = order
        w = comp.features(snap, {}, {})
        p = comp.predict(w, "Own", np.zeros(2))
        np.testing.assert_allclose(p[:, 0], .75)
        np.testing.assert_allclose(p[:, 1], 0. if rank == 1 else .75)


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_phase_adjustment_uses_pre_window_playoff_chances(profile):
    snap = league()
    snap.profile = profile
    chances = {t.team_id: .5 for t in snap.teams}
    odds = incumbent(snap, chances)
    fit = pickup_fit(profile)
    assert odds["0"][0] == pytest.approx(1 / (1 + np.exp(-fit["intercept"] - .25 * fit["slope"])))
    assert 0 < odds["0"][1] < odds["0"][0]
    snap.week = 15
    assert incumbent(snap, chances)["0"][0] < odds["0"][0]


def test_observing_rival_claim_does_not_change_actual_waiver_batch():
    snap = league()
    order = before(snap)
    w = comp.features(snap, {}, {})
    state = snap.to_json()
    y = labels(snap, order, 0, w)
    assert y[0] == 1
    assert snap.to_json() == state


def test_order_uses_same_pairs_and_leaves_original_plan_untouched():
    snap = league()
    pairs = list(zip(snap.free_agents[:2], snap.my_team.roster[1:3]))
    plan = Plan(moves=list(pairs), proxy=0., single_gains={"0": .02, "1": .02})
    new = reorder(plan, {"0": (.8, .7), "1": (.6, .1)})
    assert new == pairs[::-1] and plan.moves == pairs
    assert not plan.claim_odds


def test_scoring_refuses_incoherent_probability_pairs():
    frame = pd.DataFrame([dict(any=True, ahead=False, Full=.25, Full_ahead=.4)])
    with pytest.raises(ValueError):
        score(frame, "Full")
    frame["Full_ahead"] = 0.
    _, loss, brier = score(frame, "Full")
    assert np.isfinite(loss).all()
    np.testing.assert_allclose(brier, [.75 ** 2, 0.])
