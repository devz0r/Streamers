import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import full_draft as fd
import qb_habits as qh


def pool():
    out, price = {}, 1.0
    for i in range(100):
        for pos in ("RB", "WR", "QB", "TE"):
            if pos in ("RB", "WR") or i < 40:
                out[f"{pos}{i}"] = (pos, np.full(3, price), None)
                price += 1
    for pos in fd.dr.lr.UNIT_SLOTS:
        out.update({f"{pos}:{i}": (pos, np.full(3, 900.0 + i), None) for i in range(32)})
    return out


def test_opponents_take_a_first_quarterback_in_the_given_round():
    due = {t: 2 + t % 5 for t in range(14) if t != 3}
    ids, _ = fd.draft(pool(), "yahoo", 1, 3, 0.35, "adp", qb_from=due)
    for t, r in due.items():
        assert [k[:2] for k in ids[t]].index("QB") == r


def test_habits_are_centred_and_shrink_thin_histories():
    rows = [(o, y, r) for y in range(2020, 2027) for o, r in (("a", 2), ("b", 9), ("c", 6))]
    rows += [("d", 2026, 2)]
    table = pd.DataFrame(rows, columns=["owner", "year", "first_qb_round"])
    _, _, teams = qh.habits(table, 2026)
    shift, spread = np.array(teams).T
    assert shift.sum() == pytest.approx(0)
    assert shift[0] < shift[3] < shift[1]
    assert spread[3] > spread[0]


def test_chance_of_a_quarterback():
    assert qh.taken([4], 4.5, 1e-6) == pytest.approx(1)  # Due in round 5, which is index 4.
    assert qh.taken([4], 5.5, 1e-6) == pytest.approx(0)
    assert qh.counts([0.5, 0.5]).tolist() == [0.25, 0.5, 0.25]


@pytest.mark.parametrize("due,expected", [(1.5, "QB0"), (9.5, "RB0")])
def test_quarterback_goes_now_only_when_opponents_are_about_to_take_them(due, expected):
    board = pool()
    price = {
        k: (30 - 3 * int(k[2:]) if k[:2] == "QB" else 20.0, 1.0) for k in board if ":" not in k
    }
    rule = qh.Timing(board, price, {t: (due, 1e-6) for t in range(1, 14)}, 14, 15, 0)
    order = {
        p: sorted((k for k in board if k.startswith(p)), key=lambda k: board[k][1].mean())
        for p in ("QB", "RB", "WR", "TE")
    }
    options = {p: order[p][0] for p in order}
    assert rule((), "RB0", options, order) == expected


@pytest.mark.parametrize("due,expected", [(1.0, "QB0"), (9.0, "RB0")])
def test_the_whole_draft_plan_uses_when_opponents_take_quarterbacks(due, expected):
    board = pool()
    price = {k: (max(5, 24 - int(k[2:]) / 3), 1.0) for k in board if ":" not in k}
    price |= {f"QB{i}": (40.0 if i == 0 else 14.0, 1.0) for i in range(40)}
    plan = qh.Plan(
        qh.Room(board, price, 14, 15, 2), {t: (due, 1e-6) for t in range(1, 14)}, 1, 0, 0.35
    )
    order = {p: [k for k in board if k.startswith(p)] for p in ("QB", "RB", "WR", "TE")}
    assert plan((), "RB0", {p: order[p][0] for p in order}, order) == expected
