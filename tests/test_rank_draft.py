"""Independent checks of draft-time optimization and replay pairing."""

from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import linear_sum_assignment


@pytest.fixture
def rank(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import rank_draft

    return rank_draft


def test_replacement_fills_flex_once(rank):
    scores = {"QB": [20, 15], "RB": [14, 13, 12, 9], "WR": [15, 14, 11, 10], "TE": [14, 10]}
    points = {(p, i): x for p, values in scores.items() for i, x in enumerate(values)}
    pos = {k: k[0] for k in points}
    assert rank.replacement(pos, points, 1, 1) == {"QB": 15, "RB": 9, "WR": 11, "TE": 10}
    assert rank.replacement(pos, points, 1, 2)["WR"] == 10


@pytest.mark.parametrize("flex", [1, 2])
def test_joint_matches_exhaustive_assignment(rank, flex):
    rng = np.random.default_rng(44)
    active = {p: list(rng.integers(0, 23, (4, rank.STATES))) for p in rank.POS}
    pos = np.arange(8) % 4
    mu = np.array([18.0, 16.0, 13.0, 10.0, 20.0, 8.0, 13.0, 4.0])
    prob = np.array([0.35, 0.6, 1.0, 0.85, 0.0, 0.65, 0.8, 0.5])
    single, joint = rank.gains(active, flex, pos, mu, prob)
    slots = [p for p, n in rank.NEEDS.items() for _ in range(n)] + ["FLEX"] * flex

    def total(extra):
        result = 0
        for s in range(rank.STATES):
            players = [(p, x[s]) for p in rank.POS for x in active[p]]
            players.extend((rank.POS[pos[k]], mu[k]) for k in extra)
            players.extend((p, rank.FLOORS.get(p, 6)) for p in slots)
            matrix = np.array(
                [
                    [
                        x if p == slot or (slot == "FLEX" and p != "QB") else -np.inf
                        for p, x in players
                    ]
                    for slot in slots
                ]
            )
            result += matrix[linear_sum_assignment(matrix, maximize=True)].sum()
        return result / rank.STATES

    base = total([])
    always = [total([i]) - base for i in range(len(pos))]
    np.testing.assert_allclose(single, prob * always)
    for i, j in combinations(range(len(pos)), 2):
        expected = (
            prob[i] * prob[j] * (total([i, j]) - base)
            + prob[i] * (1 - prob[j]) * always[i]
            + prob[j] * (1 - prob[i]) * always[j]
        )
        assert joint[i, j] == pytest.approx(expected)
        assert joint[j, i] == pytest.approx(expected)


@pytest.mark.parametrize("gap", [0, 2])
def test_follow_up_observes_board_before_choosing(rank, gap):
    pos = np.array([0, 0, 1, 1, 1, 1])
    joint = np.add.outer([9, 10, 8, 7, 3, 1], [9, 10, 8, 7, 3, 1])
    ranks = np.array([[1, 0, 2, 3, 4, 5], [0, 4, 3, 2, 1, 5]])
    legal = np.array([[False, True], [True, True]])
    got = rank.continuation(joint, pos, legal, ranks, gap)
    for i in range(6):
        values = []
        for r in ranks:
            alive = [j for j in r.argsort() if i != j][gap:]
            values.append(max(joint[i, j] for j in alive if legal[pos[i], pos[j]]))
        assert got[i] == np.mean(values)


def test_wait_for_deep_position(rank):
    # A and B are interchangeable. Only C will be gone before the next turn.
    joint = np.add.outer([10, 10, 9, 1], [10, 10, 9, 1])
    pos = np.array([0, 0, 1, 1])
    values = rank.continuation(
        joint, pos, np.array([[False, True], [True, False]]), np.array([[1, 2, 0, 3]]), 1
    )
    assert values.tolist() == [11, 11, 19, 11]


def test_full_ranking_and_unit_fallback(rank):
    pool = {
        f"{p}{i}": (p, np.array([4 * i + j, 4 * i + j + 1]), None)
        for j, p in enumerate(rank.fd.POSITIONS)
        for i in range(70)
    }
    forecasts = {
        k: (18 - row.mean() / 20, 0.85) for k, (p, row, _) in pool.items() if p in rank.POS
    }
    for profile in ("espn", "yahoo"):
        board = rank.Board(pool, profile, forecasts)
        scores = board.rank("pair", 67, 0, (), rank.POS)
        assert len(scores) == len(forecasts)
        assert {k for k, _ in scores} == set(forecasts)
        assert scores == board.rank("pair", 67, 0, (), rank.POS)
        for rule in rank.RULES:
            ids, units = rank.fd.draft(
                pool, profile, 67, 0, 0.35, "adp", choose=board.selector(rule, 67, 0)
            )
            assert len(ids[0]) == board.rounds
            assert {pool[k][0] for k in units[0]} == {"DST", "K"}


def test_reconciliation_preserves_seat_and_seed(rank):
    import grade_rank_draft as grade
    import pandas as pd

    data = pd.DataFrame(
        [
            dict(profile="espn", season=2022, weight=0.35, rep=r, seat=1, policy="adp", title=r - 1)
            for r in [1, 2]
        ]
    )
    grade.reconcile(data, data.iloc[::-1])
    with pytest.raises(AssertionError):
        grade.reconcile(data, data.assign(rep=[2, 1]))
    with pytest.raises(ValueError):
        grade.reconcile(data, data.assign(rep=1))
    both = pd.concat([data, data.assign(policy="pair", title=[1, 0])]).assign(
        points=1, wins=1, bye=0, made=1
    )
    detail = grade.paired(both)
    assert detail.gained.eq(1).all() and detail.lost.eq(1).all()
    assert detail.n.eq(2).all()


def test_counterfactual_respects_next_snake_turn(rank, monkeypatch):
    from types import SimpleNamespace

    import audit_rank_draft as audit

    board = SimpleNamespace(n=2, rounds=10, flex=1)
    pool = {k: (p, None, None) for k, p in zip("abcdef", ["QB", "RB", "TE", "WR", "RB", "TE"])}
    # Seat 1 takes a instead of d. Opponent takes b,c. d remains.
    monkeypatch.setattr(rank.fd, "complete", lambda *a, **kw: ([["a", "d"], ["b", "c"]], []))
    for pick, available in [("d", True), ("b", False), ("c", False)]:
        assert audit.could_wait(board, (), "a", pick, 0, pool, None, None) == available
    # Consecutive picks for seat 2. No opponent pick intervenes.
    assert audit.could_wait(board, ("a",), "b", "c", 1, pool, None, None)
