"""Synthetic rooms only. No external draft data needed."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import draft_construction

    return draft_construction


@pytest.mark.parametrize(
    "first,category",
    [
        ("WWWWT", "zero"),
        ("WRWWT", "hero"),
        ("WWRWT", "delayed"),
        ("WRRWT", "two"),
        ("RRRRT", "robust"),
    ],
)
def test_definitions(study, first, category):
    positions = dict(W=study.WR, R=study.RB, T=study.TE, Q=study.QB, D=study.DST, K=study.K)
    picks = np.array([positions[x] for x in first + "WWWQRDK"])
    d = study.build(picks, list(range(len(picks))))
    assert d["rb5"] == category
    assert d["qb"] == "late" and d["te"] == "middle"
    assert d["kicker"] == d["defense"] == "final_two"
    assert d["r5"] == f"{first.count('R')}RB_{first.count('W')}WR"


def test_stack_uses_first_qb_and_pairs_need_coverage(study):
    picks = np.array([study.RB, study.QB, study.RB, study.WR, study.TE, study.RB, study.QB])
    clubs = ["A", "B", "A", "C", "B", "D", "C"]
    d = study.build(picks, clubs)
    assert d["stack"] == "yes" and d["wr_stack"] == "no"
    assert d["rb_pair"] == "no"  # First two backs are only two rounds apart.
    clubs[5] = "A"
    assert study.build(picks, clubs)["rb_pair"] == "yes"
    clubs[5] = None
    assert study.build(picks, clubs)["rb_pair"] is None
    assert study.pair_status([], clubs) is None


def test_snake_seat_and_unit_gate(study, monkeypatch):
    monkeypatch.setattr(study, "week_one", lambda root, y: {})
    picks = np.full(12 * 12, study.WR)
    picks[23] = study.RB
    picks[-12:-3] = study.DST
    picks[-24:-16] = study.K
    room = SimpleNamespace(
        year=2025,
        points=1,
        pass_td=4,
        top=np.zeros(12),
        z=np.arange(12),
        ids=list(range(144)),
        picks=picks,
    )
    d = study.panel([room], None)
    assert d.iloc[0].r2 == "1RB_1WR" and d.iloc[11].r2 == "0RB_2WR"
    assert d.kicker.isna().all()
    assert (d.defense == "final_two").sum() == 9
    assert d.iloc[0].z == 0


def test_seat_room_adjustment_and_no_support(study):
    rows = []
    for room in range(24):
        for seat in range(4):
            arm = (seat + room) % 2 == 0
            rows.append(
                dict(room=room, seat=seat, arm=arm, z=20 * room + seat + 0.2 * arm, top6=5 * arm)
            )
    d = pd.DataFrame(rows)
    result = study.contrast(d, "arm", True, False)
    assert result["z"] == pytest.approx(0.2)
    assert result["top6_pp"] == pytest.approx(5)
    assert not result["sparse"]
    d["arm"] = d.seat == 1
    assert "z" not in study.contrast(d, "arm", True, False)
    d["arm"] = d.room == 0
    assert study.contrast(d, "arm", True, False)["rooms"] == 0


def test_no_future_selection(study):
    rows = []
    for year in (2021, 2022):
        for room in range(60):
            for seat in range(6):
                rb = (seat + room) % 2 == 0
                rows.append(
                    dict(
                        season=year,
                        room=year * 100 + room,
                        seat=seat,
                        r1="1RB_0WR" if rb else "0RB_1WR",
                        z=float(rb),
                        top6=0,
                    )
                )
    d = pd.DataFrame(rows)
    d.loc[d.season == 2022, "z"] *= -100
    assert study.choose(d, 1, 2022).allocation == "1RB_0WR"
    assert study.choose(d, 1, 2023).allocation == "0RB_1WR"
    assert study.choose(d, 1, 2021) is None


def test_roster_ambiguity_and_incomplete_source(study, tmp_path):
    rows = [(2025, "REG", 1, str(i), f"club-{i}") for i in range(32)]
    rows += [
        (2025, "REG", 1, "trade", "club-1"),
        (2025, "REG", 1, "trade", "club-2"),
        (2025, "REG", 2, "0", "club-2"),
        (2025, "PRE", 1, "0", "club-3"),
    ]
    df = pd.DataFrame(rows, columns=["season", "game_type", "week", "sleeper_id", "team"])
    path = tmp_path / "rosters_weekly_2025.parquet"
    df.to_parquet(path)
    clubs = study.week_one(tmp_path, 2025)
    assert clubs["0"] == "club-0" and "trade" not in clubs
    df.iloc[1:].to_parquet(path)
    with pytest.raises(ValueError, match="all Week 1 rosters"):
        study.week_one(tmp_path, 2025)
