"""The exact draft program against brute force, and the replay's title-odds grader."""

import sys
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import draft_scoring_market as study
import exact_draft as exact


def reachable(size, picks):
    """Every set of names one seat can end with when the others take the next listed name."""
    last = max(picks)

    def walk(k, gone, mine):
        if k > last:
            yield frozenset(mine)
            return
        left = [i for i in range(1, size + 1) if i not in gone]
        if k in picks:
            for i in left:
                yield from walk(k + 1, gone | {i}, mine | {i})
        else:
            yield from walk(k + 1, gone | {left[0]}, mine)

    return set(walk(1, frozenset(), frozenset()))


@pytest.mark.parametrize("picks", [(1, 6, 7), (2, 5, 8), (3, 4), (1, 2, 5)])
def test_reachable_sets_match_the_listed_rank_rule(picks):
    size = 9
    rule = {
        frozenset(c)
        for c in combinations(range(1, size + 1), len(picks))
        if all(r >= k for r, k in zip(sorted(c), picks))
    }
    assert reachable(size, set(picks)) == rule


@pytest.mark.parametrize("seed", range(4))
def test_program_matches_brute_force(seed):
    rng = np.random.default_rng(seed)
    pos = np.array(["QB", "RB", "RB", "WR", "WR", "TE", "RB", "WR", "QB", "TE", "RB", "WR"])
    mu = rng.uniform(4, 22, len(pos))
    active = rng.random((len(pos), 5)) < 0.8
    picks = np.array([1, 2, 4, 5, 6, 8, 9])
    listing = np.arange(1, len(pos) + 1)
    best = 0
    for c in combinations(range(len(pos)), len(picks)):
        ids = np.array(c)
        counts = {p: sum(pos[ids] == p) for p in exact.rd.POS}
        if (listing[ids] < picks).any() or any(
            not exact.rd.NEEDS[p] <= counts[p] <= exact.CAPS[p] for p in counts
        ):
            continue
        best = max(best, exact.worth(pos[ids], mu[ids], active[ids], 1))
    chosen, value, bound = exact.solve(pos, mu, active, listing, picks, 0, 1, len(picks))
    assert (listing[chosen] >= picks).all()
    assert value == pytest.approx(exact.worth(pos[chosen], mu[chosen], active[chosen], 1))
    assert value == pytest.approx(best, rel=2e-3)
    assert bound >= best - 1e-6


def test_title_odds_follow_strength():
    rng = np.random.default_rng(1)
    scores = rng.normal(100, 1, (17, 10))
    scores[:, 3] += 50
    odds = study.title_odds(scores, np.random.default_rng(0), False, shuffle=True)
    assert odds[3] == 1 and odds.sum() == pytest.approx(1)


def test_title_odds_are_even_for_identical_teams_on_average():
    rng = np.random.default_rng(2)
    odds = np.mean(
        [
            study.title_odds(rng.normal(100, 20, (17, 14)), rng, True, shuffle=False)
            for _ in range(150)
        ],
        axis=0,
    )
    assert odds == pytest.approx(np.full(14, 1 / 14), abs=0.03)


def test_size_market_matches_full_ppr_counts():
    rooms = [
        SimpleNamespace(year=y, points=p, reference=i % 2 == 0)
        for y in (2024, 2025)
        for p in (1, 0.5)
        for i in range(10)
    ]
    ppr = study.select_rooms(rooms, "ppr")
    assert len(ppr) == 10 and all(r.points == 1 and r.reference for r in ppr)
    assert len(study.select_rooms(rooms, "size")) == 10
    assert len(study.select_rooms(rooms, "pooled")) == 20


def test_contrast_counts_seasons_not_seats():
    rows = []
    for profile in ("espn", "yahoo"):
        for season, gain in zip(range(2022, 2026), (0.1, 0.1, 0.1, -0.1)):
            for seat in range(5):
                for policy, lift in (("adp", 0), ("new", gain)):
                    rows.append(
                        dict(
                            market="ppr",
                            profile=profile,
                            season=season,
                            weight=0.35,
                            rep=0,
                            seat=seat,
                            policy=policy,
                            **dict.fromkeys(study.METRICS, 0.1 + lift),
                        )
                    )
    d = study.contrast(pd.DataFrame(rows))
    both = d[(d.profile == "both") & (d.policy == "new")].iloc[0]
    assert both.delta_odds == pytest.approx(0.05)
    assert both.up_odds == 3
    assert both.low_odds < 0 < both.high_odds
