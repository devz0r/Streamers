"""Offline tests for matched draws and paired title effects."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import grade_title_factors as grade
    import title_factors as factors

    return factors, grade


def tiny(f):
    pool = {p + str(i): (p, np.array([i]), None) for p in f.td.fd.SKILL for i in range(4)}
    price = {pid: (15 + i % 4, 0.65) for i, pid in enumerate(pool)}
    player = dict(reversed(list(price.items())))
    return pool, (player, {p: [0.0] for p in f.td.fd.SKILL}, price)


def test_matched_draws_and_lineups(study):
    f, _ = study
    pool, model = tiny(f)
    baseline = f.td.Search(pool, model[-1], "espn", 0, 123)
    expected = baseline.strength(list(pool))
    noise = baseline.noise()
    next_draw = baseline.rng.integers(2**32)
    for arm in f.ARMS:
        search = f.Paired(pool, model, "espn", 0, 123, arm=arm)
        np.testing.assert_allclose(search.strength(list(pool)), expected)
        diff = search.noise() - noise
        if arm[1]:
            assert np.any(diff)
            np.testing.assert_allclose(diff - diff[:, :1], 0, atol=1e-12)
        else:
            assert not np.any(diff)
        assert search.rng.integers(2**32) == next_draw


def test_confirmation_round_independent_of_earlier_proposals(study, monkeypatch):
    f, _ = study
    pool, model = tiny(f)
    seeds = []

    def judge(self, prefix, choices):
        if self.arm[2]:
            return np.array([0.1, 0.13, 0.12])
        seeds.append((self.seed, choices))
        return np.array([0.1, 0.105])

    monkeypatch.setattr(f.td.Search, "compare", judge)
    for earlier in (True, False):
        search = f.Paired(pool, model, "espn", 0, 12, arm=(True, True, True))
        if earlier:
            search.compare((), ["a", "b", "c"])
        assert search.compare(("a",) * 12, ["d", "e", "f"]).argmax() == 0
    assert seeds[0][0] != seeds[1][0]
    assert seeds[1] == seeds[2] == (2000012, ["d", "e"])


def test_factor_interaction_keeps_seat_count(study):
    f, g = study
    rows = pd.DataFrame(
        [
            dict(
                profile="espn",
                season=2022,
                rep=0,
                weight=0.35,
                seat=seat,
                policy=f.name(a),
                title=int(a[0] and a[1]),
                made=1,
                points=1.0,
                switches=2 - int(a[2]),
            )
            for a in f.ARMS
            for seat in (1, 2)
        ]
    )
    results = g.contrasts(rows.sample(frac=1, random_state=1))
    mean = results[(results.season == "all") & (results.baseline == "mean")].set_index("factor")
    assert mean.n.eq(2).all()
    assert mean.titles.to_dict() == {"player": 1, "position": 1, "confirm": 0}
    assert mean.at["confirm", "switches"] == -2
    with pytest.raises(AssertionError):
        g.contrasts(rows.iloc[1:])


def test_shared_candidate_pairs_and_ties(study):
    f, _ = study
    boards = pd.DataFrame(
        [dict(profile="espn", season=2022, round=1, policy="original", board=["a", "b", "c", "K"])]
    )
    errors = pd.DataFrame(
        [
            dict(profile="espn", year=2022, pid=k, points=y, projected=x, method=m)
            for m in ["player", "price"]
            for k, y, x in [("a", 10, 11), ("b", 12, 11), ("c", 10, 12)]
        ]
    )
    summary = f.margins(boards, errors)
    assert summary.candidates.eq(3).all()
    assert summary.pairs.eq(2).all()
    assert summary.nonties.eq(1).all()
    assert summary.accuracy.eq(0.5).all()
    assert summary.gap_mae.eq(1.5).all()
