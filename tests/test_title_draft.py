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


def test_player_rates_exclude_future_and_keep_zero_weeks(opt):
    import pandas as pd
    import player_title as pt

    panel = pd.DataFrame(0.0, index=range(4), columns=pt.FEATURES).assign(
        year=[2020, 2020, 2021, 2022],
        position="WR",
        ppg=[12, np.nan, np.nan, 10],
        weeks=[14, 0, 0, 17],
    )
    before = pt.forecast(panel, 2021)
    panel.loc[panel.year >= 2021, ["ppg", "weeks"]] = [90, 16]
    after = pt.forecast(panel, 2021)
    for frame in (before, after):
        assert frame["mean"].item() == 12
        assert frame.prob.item() == pytest.approx(7 / 17)


def test_shocks_cannot_change_starters_or_duplicate_flex(opt):
    import player_title as pt

    players = pool(opt)
    estimates = {
        "QB0": (18, 1),
        "QB1": (25, 0),
        "TE0": (9, 1),
        "TE1": (8, 1),
        "WR0": (11, 1),
        "WR1": (10, 1),
        "WR2": (10, 1),
        "RB0": (14, 1),
        "RB1": (13, 1),
    }
    shocks = {"QB": [2], "WR": [0], "RB": [0], "TE": [20]}
    strength = pt.lineup(players, estimates, shocks, 1, np.random.default_rng(0))
    values = strength(list(estimates))
    assert values.shape == (opt.DRAWS, 1)
    # TE1 would beat the flex if selected with hindsight.
    assert np.all(values == 20 + 29 + 31 + 27)
    assert np.array_equal(values, strength(list(reversed(estimates))))


@pytest.mark.parametrize("gain,expected", [(0.005, "RB0"), (0.02, "QB0")])
def test_independent_confirmation(opt, monkeypatch, gain, expected):
    import player_title as pt

    players = pool(opt)
    estimates = {k: (12, 1) for k, (p, *_) in players.items() if p in opt.fd.SKILL}
    search = pt.Confirmed(players, (estimates, {p: [0] for p in opt.fd.SKILL}), "espn", 0, 1)
    calls = []

    def compare(self, prefix, choices):
        calls.append((self.rng.random(), prefix, choices))
        return np.array([0.1, 0.14, 0.13]) if self is search else np.array([0.1, 0.1 + gain])

    monkeypatch.setattr(pt.PlayerSearch, "compare", compare)
    assert search(("RB3",), "RB0", {"QB": "QB0"}, {"RB": ["RB0", "RB1"]}) == expected
    assert len(calls) == 2
    assert calls[0][0] != calls[1][0]
    assert calls[1][1:] == (("RB3",), ["RB0", "QB0"])
    assert search.traces[0]["repeat"] == pytest.approx(gain)


def test_player_report_matches_by_scenario_and_checks_outcomes(opt):
    import pandas as pd
    import player_title as pt

    rows = pd.DataFrame(
        [
            dict(
                profile=profile,
                season=2022,
                weight=0.35,
                rep=0,
                seat=1,
                policy=policy,
                changed=False,
                unmatched=0,
                unmapped=0,
                wins=7,
                points=1600.0,
                made=1,
                bye=0,
                final=1,
                title=int(profile == "espn"),
            )
            for profile in ["espn", "yahoo"]
            for policy in ["adp", "title"]
        ]
    )
    results = rows.iloc[::-1].replace({"policy": {"title": "confirmed"}})
    choices = pd.DataFrame(
        [dict(profile="espn", season=2022, seat=1, repeat=x, switched=0) for x in [np.nan, 0.005]]
    )
    errors = pd.DataFrame(
        [
            dict(
                profile="espn",
                year=2022,
                pid="id",
                position="WR",
                method="price",
                ppg=np.nan,
                rate_error=np.nan,
                week_error=1,
                points_error=15,
            )
        ]
    )
    tables = pt.reports(results, choices, errors, rows)
    assert tables["checks"].proposed.eq(1).all()
    assert tables["forecasts"].played.eq(0).all()
    assert tables["forecasts"].points_mae.eq(15).all()
    with pytest.raises(AssertionError):
        pt.reports(results, choices, errors, rows.assign(title=0))
