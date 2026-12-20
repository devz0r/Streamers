"""Offline synthetic checks. Raw draft files are never test fixtures."""

from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest

from streamer.roster import draft_opponents as op


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import grade_public_drafts

    return grade_public_drafts


def test_eligibility_and_traded_seats(study):
    from public_drafts import exclusion

    m = SimpleNamespace(
        primary_sample=True,
        team_count=12,
        qb_start_slots=1,
        superflex_slots=0,
        te_start_slots=1,
        te_premium=0,
        draft_rounds=12,
        keeper_pick_count=0,
        scoring_type="ppr",
        reception_points=1,
        season=2021,
        league_id=1,
    )
    i = np.arange(144)
    slots = np.array([op.seat(k, 12) + 1 for k in i])
    b = pd.DataFrame(
        dict(
            season=2021,
            league_id=1,
            pick_no=i + 1,
            round=i // 12 + 1,
            pick_in_round=i % 12 + 1,
            draft_slot=slots,
            roster_id=slots + 10,
            sleeper_player_id=i,
            player_position="RB",
            is_keeper=False,
        )
    )
    assert exclusion(m, b) is None
    assert exclusion(m, b.iloc[1:]) == "invalid_board"
    assert exclusion(m, b.assign(is_keeper=True)) == "invalid_board"
    assert exclusion(m, b.assign(sleeper_player_id="same")) == "invalid_board"
    assert exclusion(m, b.assign(player_position="LB")) == "unsupported_position"
    b.loc[0, "roster_id"] = 12
    assert exclusion(m, b) == "seat_change"
    m.reception_points = 0.5
    assert exclusion(m, b) == "scoring_mismatch"


def test_yearly_prior_board(study, monkeypatch):
    def reader(path):
        assert path.name == "player_stats_2021.parquet"
        return pd.DataFrame(
            dict(
                season=2021,
                season_type="REG",
                player_display_name=list("abcd"),
                position=op.POSITIONS[:4],
                player_id=list("abcd"),
                fantasy_points_ppr=10,
            )
        )

    monkeypatch.setattr(pd, "read_parquet", reader)
    assert study.grade.prior_board(2021) == [[a] for a in "abcd"]
    monkeypatch.setattr(pd, "read_parquet", lambda path: reader(path).assign(season=2025))
    with pytest.raises(ValueError, match="prior-year"):
        study.grade.prior_board(2021)


def test_pool_resets_and_forward_split(study):
    picks = np.array([0, 1, 2, 3] * 6)
    rooms = [
        SimpleNamespace(year=y, picks=picks.copy(), rounds=2) for y in [2020, 2021, 2022, 2023]
    ]
    train, test = study.split(rooms, 2022)
    assert [r.year for r in train] == [2020, 2021] and [r.year for r in test] == [2022]
    model = study.train(train, "runs")
    for r in rooms[2:]:
        r.picks[:] = 5
    assert np.array_equal(model.slopes, study.train(study.split(rooms, 2022)[0], "runs").slopes)
    board = [["a", "b"], [], [], []]
    counts = op.rank_counts(board, [0], ["a"])
    assert counts[0, 0] == 1
    pooled = op.pooled_rates([(board, [0], ["a"])] * 2)
    assert pooled[0, 0] > pooled[0, 1] and board[0] == ["a", "b"]


def test_prices_disjoint_and_censored(study):
    def room(ref, ids):
        return SimpleNamespace(reference=ref, ids=ids, year=2024, picks=[0] * len(ids))

    prices = study.market([room(True, list(range(24))), room(False, list(range(12, 36)))])
    assert prices.opportunities.item() == 12
    assert prices.undrafted.item() == prices.late_or_undrafted.item() == 12
    assert prices.early.item() == 0


def test_within_room_contrast(study):
    seats = pd.DataFrame(
        dict(
            season=2024,
            room=[1, 1, 1, 2, 3],
            group=["single", "single", "both_depth", "single", "both_depth"],
            z=[1, 2, 0, 5, 4],
            top6=[1, 1, 0, 1, 1],
        )
    )
    overall = study.contrasts(seats).query("season=='all'")
    assert overall.rooms.item() == 1 and overall.z.item() == 1.5 and overall.top6.item() == 1


def test_pin_fails_closed(study, tmp_path):
    from public_drafts import verify

    p = tmp_path / "draft_picks.csv"
    p.write_text("corrupt")
    with pytest.raises(ValueError):
        verify(p)


def test_published_counts_and_transfer():
    root = Path(__file__).resolve().parents[1] / "reports"

    def report(name):
        data = pd.read_csv(root / f"public_draft_{name}.csv")
        assert not {
            "league_id",
            "draft_id",
            "roster_id",
            "manager_hash",
            "player_name",
            "player_id",
        } & set(data)
        return data

    audit = report("audit")
    assert audit.rooms.sum() == 3641
    included = audit[audit.reason == "included"].set_index("season").rooms
    assert included.sum() == 1358
    summaries = report("strategy")
    assert summaries[summaries.season == "all"].teams.sum() == 12 * included.sum()
    rounds = report("rounds")
    assert rounds.picks.sum() == 247968
    coverage = report("coverage")
    assert (coverage.matched > 0).all()
    assert coverage.picks.sum() == rounds[rounds.position.isin(op.POSITIONS[:4])].picks.sum()
    forward = report("forward")
    for _, group in forward[forward.reception == "all"].groupby("model"):
        assert group.set_index("season").rooms.to_dict() == included.loc[2022:].to_dict()
    transfer = report("transfer")
    player = transfer[transfer.target == "player_taken"]
    assert len(player) == 12
    assert (player.predicted > 1).all()
    assert (player.groupby("league").n.nunique() == 1).all()
