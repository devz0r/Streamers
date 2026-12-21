"""Synthetic comparisons for the title search, without league data."""

from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def opt(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import title_draft

    return title_draft


def pool(opt):
    return {
        p + str(i): (p, np.array([6 * i + j, 6 * i + 5 - j]), None)
        for j, p in enumerate(opt.fd.POSITIONS)
        for i in range(70)
    }


def test_future_results_ignored(opt):
    players = pool(opt)
    history = {2021: (players, {k: (10, 100, 5) for k in players})}
    base = opt.estimate(players, history, 2022, "espn")
    history[2022] = (players, {k: (17, 900, 100) for k in players})
    assert opt.estimate(players, history, 2022, "espn") == base
    assert base["QB0"] == pytest.approx((10, 10 / 17))
    assert opt.estimate(players, history, 2022, "yahoo")["QB0"][0] == pytest.approx(11)


def test_reseeding_and_ties(opt):
    scores = np.zeros((1, 17, 6))
    # All regular games are tied, so initial seat order breaks ties.
    opponents = np.tile([1, 0, 3, 2, 5, 4], (14, 1))
    scores[0, 14, 5] = 5
    scores[0, 15] = [4, 1, 0, 2, 0, 3]
    scores[0, 16, 5] = 10
    assert opt.champions(scores, opponents, False).item() == 5
    assert opt.champions(scores, opponents, True).item() == 0


def test_forced_prefix_and_legal_finish(opt):
    players = pool(opt)
    prefs = opt.fd.preferences_for(players, 10, 11, 0, 0.5)

    def finish(prefix):
        return opt.fd.complete(players, 10, 14, 1, 0, "adp", *prefs, forced=prefix)

    ids, units = finish(("TE1", "WR5"))
    assert ids[0][0] == "TE1" and ids[1][0] == "WR5"
    assert len({k for team in ids + units for k in team}) == 160
    with pytest.raises(ValueError):
        finish(("WR1", "WR1"))
    with pytest.raises(ValueError):
        finish(("K1",))


def test_shared_draws_and_all_rounds(opt, monkeypatch):
    monkeypatch.setattr(opt, "DRAWS", 16)
    monkeypatch.setattr(opt, "COMPLETIONS", 1)
    players = pool(opt)
    estimates = {k: (10, 0.8) for k, (p, _, _) in players.items() if p in opt.fd.SKILL}
    search = opt.Search(players, estimates, "espn", 0, 21)
    odds = search.compare((), ["RB0", "RB0"])
    assert odds[0] == odds[1]
    opt.fd.draft(players, "espn", 1, 0, 0.65, "adp", choose=search)
    assert len(search.traces) == 16
    assert all(row["candidates"] >= 2 for row in search.traces)


def test_minimum_gain(opt, monkeypatch):
    search = opt.Search.__new__(opt.Search)
    search.n = 10
    search.pool = pool(opt)
    search.traces = []
    args = ((), "RB0", {"RB": "RB0", "QB": "QB0"}, {"RB": ["RB0", "RB1"]})
    monkeypatch.setattr(search, "compare", lambda *a: np.array([0.10, 0.109, 0.10]))
    assert search(*args) == "RB0"
    monkeypatch.setattr(search, "compare", lambda *a: np.array([0.10, 0.109, 0.12]))
    assert search(*args) == "RB1"


def test_reconciliation_rejects_different_control(opt):
    import check_title_draft as check
    import pandas as pd

    control = pd.DataFrame(
        [
            dict(
                profile="espn",
                season=2022,
                weight=0.35,
                rep=0,
                seat=1,
                policy="adp",
                title=0,
                points=1570,
            )
        ]
    )
    with pytest.raises(AssertionError):
        check.reconcile(control.assign(points=1571), control)


def test_known_starters_and_depth(opt):
    players = pool(opt)
    roster = ["QB0", "QB1", "TE0", "TE1", "RB0", "RB1", "RB2", "WR0", "WR1", "WR2"]
    estimates = {key: (10, 1) for key in roster}
    estimates["QB0"] = (20, 0)
    estimates["QB1"] = (15, 1)
    estimates["RB2"] = (3, 1)
    score = opt.lineup_means(players, estimates, 1, np.random.default_rng(0))
    assert score(roster) == 75
    assert score(roster[::-1]) == 75
