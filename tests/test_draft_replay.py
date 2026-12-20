from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from streamer.roster import draft_replay as dr

ROW = dict(
    player_id="00-0000123",
    position="RB",
    season="2024",
    profile="yahoo",
    value="12",
    as_of="2024-08-01T10:00:00-04:00",
    draft_at="2024-08-01T15:00:00Z",
)
OPENER = datetime(2024, 9, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "change",
    [
        dict(as_of="2024-08-01T11:00:00-04:00"),
        dict(as_of="2024-07-01"),
        dict(draft_at="2024-09-01T00:00:00Z"),
        dict(profile="espn"),
        dict(season="2023"),
        dict(value="nan"),
        dict(player_id="123"),
    ],
)
def test_board_guard(change):
    with pytest.raises(ValueError):
        dr.dated_board([{**ROW, **change}], "yahoo", 2024, OPENER)


def test_import_excludes_labels():
    (a,) = dr.dated_board([dict(ROW, actual_points=99)], "yahoo", 2024, OPENER)
    assert a.actual_points is None and a.ros_value == 12
    with pytest.raises(ValueError):
        dr.dated_board([ROW, ROW], "yahoo", 2024, OPENER)


@pytest.mark.parametrize("profile,size", [("espn", 14), ("yahoo", 13)])
def test_paired_drafts(profile, size):
    fmt = dr.lr.FORMATS[profile]
    players = [
        dr.PlayerRow(f"{p}{i}", p, p, ros_value=50 if p in ("QB", "TE") else 10)
        for p in dr.lr.NEEDS
        for i in range(90)
    ]
    base = dr.room(players, profile, 123, 1, "base")
    alt = dr.room(players, profile, 123, 1, "one_each")
    expected = dr.lr.draft(
        players,
        fmt.n_teams,
        np.random.default_rng(123),
        bench=size - sum(fmt.slot_counts.values()),
        slots=fmt.slot_counts,
    )
    assert [[p.player_id for p in t.roster] for t in base.teams] == expected
    assert base.schedule == alt.schedule and base.order == alt.order
    assert all(len(t.roster) == size for t in alt.teams)
    assert sum(p.position in ("QB", "TE") for p in alt.teams[1].roster) == 2
    assert sum(p.position in ("QB", "TE") for p in alt.teams[0].roster) == 4
    assert alt.teams[0].roster[0] == base.teams[0].roster[0]
    assert len({p.player_id for t in alt.teams for p in t.roster}) == fmt.n_teams * size
    with pytest.raises(ValueError):
        dr.room(players[:10], profile, 123, 1, "base")


def test_flip_counts_and_pair_guards():
    rows = [
        dict(
            profile="espn",
            source="week1_proxy",
            seed=seed,
            seat=1,
            season=2023,
            waivers=True,
            policy=policy,
            changed=policy == "one_qb",
            wins=7,
            points=1000,
            made=1,
            bye=0,
            final=1,
            title=int((policy == "one_qb") != bool(seed)),
            adds=2,
        )
        for seed in range(2)
        for policy in dr.POLICIES
    ]
    summary = dr.summarize(pd.DataFrame(rows))
    single = summary.query("season=='overall' and policy=='one_qb'").iloc[0]
    assert single.gains == single.losses == 1 and single.n == 2
    for invalid in [rows[:-1], rows + rows[:1], [dict(r, changed=False) for r in rows]]:
        with pytest.raises(ValueError):
            dr.summarize(pd.DataFrame(invalid))


def test_published_pairs():
    from pathlib import Path

    folder = Path(__file__).resolve().parents[1] / "reports"
    seats = pd.read_csv(folder / "draft_replay_seats.csv")
    assert len(seats) == 768 and seats.source.eq("week1_proxy").all()
    assert seats.loc[~seats.waivers, "adds"].eq(0).all()
    assert (
        seats.groupby(["profile", "season", "seed", "policy"])[["QB", "RB", "WR", "TE"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    expected = pd.read_csv(folder / "draft_replay.csv")
    actual = dr.summarize(seats)
    actual["season"] = actual.season.astype(str)
    pd.testing.assert_frame_equal(actual, expected, atol=0.00051)
