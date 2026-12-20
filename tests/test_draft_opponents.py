import numpy as np
import pytest

from streamer.roster import draft_opponents as op

PICKS = np.array([1, 2, 0, 3, 1, 2, 5, 4, 2, 3, 1, 4])


@pytest.mark.parametrize("stage", op.STAGES)
def test_prefix_and_turns(stage):
    model = op.fit(PICKS, 3, 4, stage)
    assert [op.seat(i, 3) for i in range(6)] == [0, 1, 2, 2, 1, 0]
    gap = op.next_turn(model, 3, 4, PICKS[:1], draws=20)
    assert gap.shape == (20, 6) and (gap.sum(axis=1) == 4).all()
    assert not op.next_turn(model, 3, 4, PICKS[:3]).any()
    assert op.next_turn(model, 3, 4, PICKS[:10]) is None
    assert np.array_equal(gap, op.next_turn(model, 3, 4, PICKS[:1], draws=20))
    future, held = op.simulate(model, 3, 4, PICKS, 12, 20, 0)
    assert future.shape == (20, 0)
    assert (held.sum(axis=2) == 4).all()
    assert (held[:, 0, 1] == 1).all()


def test_no_future_holdings_or_streak():
    a = list(op.observations(PICKS, 3, 4))
    b = list(op.observations(PICKS[:5].tolist() + [0] * 7, 3, 4))
    for left, right in zip(a[:6], b[:6]):
        for x, y in zip(left, right):
            np.testing.assert_array_equal(x, y)
    assert a[5][1].tolist() == [0, 1, 0, 0, 0, 0]
    assert a[5][2].tolist() == [1, 1, 1, 1, 0, 0]


def test_rank_promotions_and_unknowns():
    # If only the top player can go, number two survives one selection.
    np.testing.assert_array_equal(op.survival([1], [1.0, 0, 0]), [0, 1, 1])
    np.testing.assert_array_equal(op.survival([2], [1.0, 0, 0]), [0, 0, 1])
    np.testing.assert_allclose(op.survival([2], [0.5, 0.25, 0]), [0.25, 0.4375, 0.8125])
    board = [["a", "b", "c", "d"], [], [], []]
    h = op.rank_rates(board, [0, 0, 0], ["a", "b", "unknown"])
    assert h[0, 0] > h[0, 1] and (h.sum(axis=1) < 1).all()
    assert board[0][0] == "a"
    assert op.availability(np.zeros((2, 6), dtype=int), board, h) == {(0, k): 1 for k in "abc"}
    assert op.availability(None, board, h) is None
    with pytest.raises(ValueError):
        op.survival([1], [0.8, 0.3, 0])


def test_reject_malformed_drafts():
    for picks in [PICKS[:-1], [-1] * 12, [6] * 12]:
        with pytest.raises(ValueError):
            op.fit(picks, 3, 4, "needs")
