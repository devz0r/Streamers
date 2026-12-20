"""Synthetic preseason checks. No external feeds required."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import preseason

    return preseason


def test_trade_cutoff(study):
    d = pd.DataFrame(
        {"trade_date": ["2024-01-14", "2024-01-15", "2024-07-31", "2024-08-01", "2025-01-20"]}
    )
    assert study.offseason(d, 2024).index.tolist() == [1, 2]


def test_preprocessing_and_labels_use_previous_years_only(study):
    d = pd.DataFrame(
        dict(
            year=[2020, 2020, 2021, 2021, 2022],
            position=["RB"] * 5,
            prior=[40, 100, 70, 60, 100],
            target=[80, 140, 5, 80, 120],
        )
    )
    first = study.predict(d, 2021, ["prior"])
    assert first.iloc[0] == pytest.approx(110)
    d.loc[d.year >= 2021, "target"] = 1e6
    d.loc[3:, "prior"] = 1e6
    assert study.predict(d, 2021, ["prior"]).iloc[0] == first.iloc[0]
    with pytest.raises(ValueError, match="Missing prior"):
        study.predict(d, 2020, ["prior"])


def test_rookie_and_no_stat_line(study):
    frame = pd.DataFrame(
        dict(
            year=2022,
            position="WR",
            rookie=[1, 0, 0],
            moved=[0, 1, 0],
            fantasy_points=[0, 10, 0],
            receptions=[0, 5, 0],
        ),
        index=["rook", "vet", "other"],
    )
    totals = pd.DataFrame(
        dict(fantasy_points=[3, 120], receptions=[5, 25]), index=["rook", "other"]
    )
    d = study.season_panel({2022: frame}, {2022: (totals, None)}, 0.5)
    assert d.gid.tolist() == ["rook", "vet"]
    assert d.prior.tolist() == [0, 12.5]
    assert d.moved_points.tolist() == [0, 12.5]
    assert d.no_line.tolist() == [False, True]
    assert d.target.tolist() == [5.5, 0]


def test_pair_drops_unobservable_turns_and_weights_rooms(study):
    d = pd.DataFrame(
        dict(
            year=2023,
            room=[1, 1, 2],
            pick=[36, 40, 42],
            greedy=1,
            policy=1,
            log_greedy=[1, np.nan, 1],
            log_policy=[1, np.nan, 1],
        )
    )
    after = d.copy()
    after["policy"] = [2, 2, 4]
    after.loc[0, "log_policy"] = np.nan
    result = study.paired(d, after)
    all_years = result[result.year == "all"].set_index("strategy")
    assert all_years.loc["policy", "delta"] == 2
    assert all_years.loc["log_policy", "turns"] == 1
    with pytest.raises(ValueError, match="decision sets"):
        study.paired(d, after.iloc[::-1])


def test_traded_workload_and_rookie_capital(study, tmp_path):
    players = pd.DataFrame(dict(gsis_id=["a", "b"], sleeper_id=["1", "2"], position="RB"))
    roster = players.assign(
        season=2021,
        game_type="REG",
        week=17,
        team="A",
        birth_date="1996-01-01",
        years_exp=2,
        pfr_id=["x", "y"],
        status="ACT",
    )
    roster.to_parquet(tmp_path / "rosters_weekly_2021.parquet")
    stats = pd.DataFrame(
        dict(
            player_id=["a", "b"],
            season=2021,
            season_type="REG",
            week=17,
            carries=[10, 1],
            targets=[2, 1],
            rushing_yards=20,
            receiving_yards=4,
        )
    )
    stats.to_parquet(tmp_path / "player_stats_2021.parquet")
    pd.DataFrame(
        dict(gsis_id=["a"], season=2021, game_type="REG", week=12, report_status="Out")
    ).to_parquet(tmp_path / "injuries_2021.parquet")
    trades = pd.DataFrame(
        dict(pfr_id=["x", "y"], trade_date=["2022-04-01", "2022-09-01"], gave="A", received="B")
    )
    draft = pd.DataFrame(dict(season=[2022], position="RB", team="A", age=22, pick=30, gsis_id="c"))
    totals = pd.DataFrame(dict(fantasy_points=[20, 5], receptions=[1, 1]), index=["a", "b"])
    panel = study.features(tmp_path, 2022, (totals, players), draft, trades, {"c": "3"})
    assert panel.moved.tolist() == [1, 0, 0]
    assert panel.vacated.tolist() == [0, 12, 12]
    assert panel.out.tolist() == [1, 0, 0]
    assert panel.loc["c", "capital"] == pytest.approx(np.log(10))
    assert panel.loc["a", "experience"] == 3
