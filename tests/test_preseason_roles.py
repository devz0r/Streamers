"""Offline checks for snapshot linkage, competition, forecast timing and labels."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def role(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import preseason_roles

    return preseason_roles


def test_links_do_not_resolve_conflicting_teams(role):
    d = pd.DataFrame({"sleeper_id": ["1", "2", "3", "4"]}, index=["a", "b", "c", "d"])
    snap = pd.DataFrame(
        dict(
            gsis_id=["a", "b", "b", "c", "e"],
            sleeper_id=["1", "8", "9", "0", "3"],
            team=["KCC", "TB", "SEA", "CLE", "NEP"],
        )
    )
    linked = role.listing(d, snap)
    assert linked["a"] == "KC" and linked.iloc[1:].isna().all()


def test_workload_excludes_self_and_unknowns(role):
    d = pd.DataFrame(
        dict(
            previous=["NYJ", "NYJ", "SF", None, "NYJ", "NYJ"],
            club=["NYJ", "FA", "NYJ", "NYJ", None, "NYJ"],
            position=["RB"] * 5 + ["WR"],
            carries=[50, 100, 10, 0, 120, 0],
            targets=[0, 10, 10, 0, 10, 40],
            late=[0, 0, 10, 0, 0, 20],
            capital=[0, 0, 0, 2, 0, 0],
        )
    )
    a = role.competition(d)
    assert a.other_volume.tolist() == [20, 0, 50, 70, 0, 0]
    assert a.vacancy.tolist() == [110, 0, 110, 110, 0, 0]
    assert a.changed.tolist() == [0, 0, 1, 0, 0, 0]
    assert a.free.tolist() == [0, 1, 0, 0, 0, 0]
    assert a.new_capital.tolist() == [2, 0, 2, 0, 0, 0]
    assert a.ahead.tolist() == [0, 0, 1, 2, 0, 0]
    assert a.lead.tolist() == [1, 0, 0, 0, 0, 1]


def test_holdout_never_enters_probability(role):
    d = pd.DataFrame(
        dict(
            year=[2021, 2021, 2022, 2023],
            position="RB",
            x=[0, 1, 100, 1],
            plays=[0, 1, 0, 1],
            target=[40, 30, 90, 100],
        )
    )
    p = role.forecast(d, 2022, ["x"], "plays")
    d.loc[d.year >= 2022, ["plays", "target"]] = 500
    d.loc[d.year == 2023, "x"] = 100000
    assert p.iloc[0] == 1
    pd.testing.assert_series_equal(p, role.forecast(d, 2022, ["x"], "plays"))


def test_missing_snap_feed_fails_closed(role, tmp_path):
    pd.DataFrame(
        dict(season=[2022], week=[1], game_type="REG", game_id="g", team="NYJ")
    ).to_parquet(tmp_path / "snap_counts_2022.parquet")
    with pytest.raises(ValueError, match="snap coverage"):
        role.labels(
            tmp_path,
            2022,
            pd.DataFrame(index=["a"]),
            pd.DataFrame(dict(pfr_id=["p"]), index=["a"]),
            pd.DataFrame(columns=["gsis_id", "pfr_player_id"]),
        )


def test_later_depth_update_excluded(role, tmp_path):
    d = pd.DataFrame(
        dict(year=[2025], position="RB", gid="g", volume=2, volume_new=3, weeks=1, target=5)
    )
    chart = pd.DataFrame(
        dict(
            dt="2025-08-25T07:16:31Z",
            team=np.arange(32),
            pos_abb="RB",
            gsis_id=["g"] + [str(i) for i in range(31)],
            pos_rank=3,
        )
    )
    pd.concat([chart, chart.assign(dt="2025-08-26T07:00:00Z", pos_rank=1)]).to_parquet(
        tmp_path / "depth2025.parquet"
    )
    assert role.depth(d, tmp_path).band.tolist() == ["2-3"]
