"""Offline checks for market drafts."""

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def sim(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import full_draft

    return full_draft


def pool(sim):
    return {
        f"{p}:{i}": (p, np.array([6 * i + j, 6 * i + 5 - j]), i)
        for j, p in enumerate(sim.POSITIONS)
        for i in range(90)
    }


@pytest.mark.parametrize("profile,size", [("espn", 16), ("yahoo", 15)])
def test_complete_snake(sim, profile, size):
    players = pool(sim)
    n = sim.dr.lr.FORMATS[profile].n_teams
    for policy in sim.POLICIES:
        ids, units = sim.draft(players, profile, 2, 0, 0.65, policy)
        assert len(ids) == len(units) == n
        assert len({k for v in ids + units for k in v}) == n * size
        for roster, pair in zip(ids, units):
            counts = Counter(players[k][0] for k in roster)
            assert len(roster) == size - 2
            assert all(
                need <= counts[p] <= sim.dr.lr.CAPS[p] for p, need in sim.dr.lr.NEEDS.items()
            )
            assert [players[k][0] for k in pair] == ["DST", "K"]
        assert (ids, units) == sim.draft(players, profile, 2, 0, 0.65, policy)


def test_responsive_opponents(sim):
    players = pool(sim)
    for k, (p, _, v) in players.items():
        i = int(k.split(":")[1])
        players[k] = (p, np.full(2, i + 100 * (p != "RB")), v)
    base = sim.draft(players, "espn", 5, 0, 0.35, "adp")[0]
    alternative = sim.draft(players, "espn", 5, 0, 0.35, "blend")[0]
    assert base[0][0] == "RB:0" and alternative[0][0] == "RB:12"
    assert base[1][0] == "RB:1" and alternative[1][0] == "RB:0"


def test_lookahead_stops_at_next_turn(sim):
    used = set()
    counts = [Counter() for _ in range(10)]
    order = {p: [p + str(i) for i in range(50)] for p in sim.SKILL}
    price = {k: i for i, k in enumerate(sum(order.values(), []))}
    assert not sim.next_prices(9, 10, 14, counts, used, order, price, 1)
    assert len(sim.next_prices(0, 10, 14, counts, used, order, price, 1)) == 18
    assert not used and not any(counts)


def test_summary_pairs(sim):
    d = pd.DataFrame(
        [
            dict(
                profile="espn",
                season=2022,
                weight=0.35,
                rep=0,
                seat=1,
                policy=k,
                changed=k != "adp",
                title=int(k == "blend"),
                wins=9,
                points=1800,
                made=1,
                bye=1,
                final=1,
                unmatched=0,
                unmapped=0,
            )
            for k in sim.POLICIES
        ]
    )
    report = sim.summarize(d)
    assert report[report.policy == "blend"].gains.eq(1).all()
    with pytest.raises(ValueError, match="Unpaired"):
        sim.summarize(d.iloc[1:])
    with pytest.raises(ValueError, match="diverged"):
        sim.summarize(d.assign(changed=False))


def test_week_one_uses_drafted_units(sim):
    units = [
        sim.dr.PlayerRow(str(i), str(i), pos) for i, pos in enumerate(["DST", "K", "DST", "K"])
    ]
    sides = {0: units[:2], 1: units[2:]}
    sim.dr.start_drafted_units(sides, units, [["2", "3"], ["0", "1"]])
    assert sides[0] == units[2:] and sides[1] == units[:2]
    with pytest.raises(ValueError):
        sim.dr.start_drafted_units(sides, units, [["2", "3"], ["0", "3"]])
