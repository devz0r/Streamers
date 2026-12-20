from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def audit(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import draft_retention

    return draft_retention


def test_wire_is_ranked_before_scoring(audit):
    players = [
        dict(platform_projection=p, actual=a) for p, a in [(1, 99), (2, 0), (3, None), (4, 8)]
    ]
    assert audit.wire(players, lambda p: p["actual"]) == 4
    assert audit.wire(players[2:], lambda p: p["actual"]) is None


def test_later_options_unique_window_and_different_owner(audit):
    board = pd.DataFrame(
        dict(
            position=["K", "K", "RB", "RB", "WR", "WR"],
            group=["K", "K", "RB", "RB", "WR", "WR"],
            seat=[1, 2, 1, 3, 4, 5],
        )
    )
    assert audit.compare(board, ["K"], 3) == [(0, 3), (1, 2)]
    assert audit.compare(board, ["K"], 1) == [(1, 2)]


def test_mapping_rejects_duplicate_best_match(audit):
    board = pd.DataFrame(dict(pid=list("abcdefghijklmnop"), seat=[1] * 8 + [2] * 8))
    teams = [dict(team_id=i, roster=[{"player_id": p} for p in "abcdefgh"]) for i in (3, 4)]
    with pytest.raises(ValueError):
        audit.identify(board, {"teams": teams})
