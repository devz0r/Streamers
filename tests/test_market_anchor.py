"""Market anchoring uses only information available before a draft."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import market_anchor

    return market_anchor


def test_earlier_scoring_profile_only(study):
    history = pd.DataFrame(
        [
            dict(
                year=year,
                profile=profile,
                position="RB",
                phase="1-5",
                price_weeks=10,
                player_weeks=14,
                weeks=12,
                price_ppg=8,
                player_ppg=11,
                ppg=7,
            )
            for year, profile in [(2021, "espn"), (2022, "espn"), (2023, "espn"), (2021, "yahoo")]
        ]
    )
    proposals = history.rename(columns={"year": "season"}).assign(pick="x", optimism=14)
    base = study.parameters(history, proposals, "espn", 2022)
    history.loc[1:, ["weeks", "ppg"]] = [16, 30]
    proposals.loc[1:, "optimism"] = -100
    pd.testing.assert_frame_equal(base, study.parameters(history, proposals, "espn", 2022))
    cell = base[(base.position == "RB") & (base.phase == "1-5")].iloc[0]
    assert cell.players == cell.played == cell.proposers == 1
    assert 0 < cell.week_weight < 0.5
    assert cell.rate_weight == 0
    assert 0 < cell.penalty < 14


def test_missing_stat_line_only_enters_availability(study):
    history = pd.DataFrame(
        [
            dict(
                position="WR",
                phase="11+",
                price_weeks=10,
                player_weeks=6,
                weeks=0,
                price_ppg=7,
                player_ppg=5,
                ppg=np.nan,
            )
        ]
    )
    assert study.weight(history, "WR", "11+", "ppg") == (0.0, 0)
    w, n = study.weight(history, "WR", "11+", "weeks")
    assert n == 1 and 0 < w <= 1


def test_penalty_does_not_count_repeated_seats(study):
    data = pd.DataFrame(
        [
            dict(season=2021, pick=k, optimism=v, position="RB", phase="1-5")
            for k, v in [("x", 10), ("y", -5)]
        ]
    )
    once = study.penalty(data, "RB", "1-5")
    repeated = study.penalty(pd.concat([data, *[data.iloc[:1]] * 50]), "RB", "1-5")
    assert once == repeated and once[1] == 2
    assert study.penalty(data.iloc[:0], "RB", "1-5") == (None, 0)
    assert study.penalty(data.assign(optimism=-5), "RB", "1-5")[0] == 0


def test_blend_endpoints_and_cap(study):
    row = dict(position="TE", phase="1-5")
    params = pd.DataFrame([dict(**row, rate_weight=0.25, week_weight=0.75)])
    data = pd.DataFrame([dict(**row, price_weeks=15, player_weeks=17, price_ppg=8, player_ppg=12)])
    out = study.blend(data, params).iloc[0]
    assert out.anchor == 16 * 9
    assert out.equal == 16 * 10
    assert out.player == 17 * 12
    assert out.price == 15 * 8


def test_overrides_within_position_and_one_round(study):
    data = pd.DataFrame(
        [
            dict(pid=k, adp=a, price=b, player=c, equal=(b + c) / 2, anchor=d)
            for k, a, b, c, d in [
                ("a", 2, 100, 100, 100),
                ("b", 12, 92, 130, 110),
                ("c", 13, 95, 150, 120),
            ]
        ]
    )
    params = pd.DataFrame(
        [
            dict(position="RB", phase=phase, penalty=p)
            for phase, p in zip(study.PHASES, [10, 5, None])
        ]
    )
    selector = study.Selector(data, params, "espn")
    order = {"RB": ["a", "b", "c"]}
    assert selector.candidates((), "a", order, "RB") == ["a", "b"]
    assert selector.candidates(("b",), "a", order, "RB") == ["a"]
    assert selector.choose("guarded", (), "a", {"RB": "a"}, order) == "a"
    assert selector.choose("local_anchor", (), "a", {"RB": "a"}, order) == "b"
    assert selector.decide("guarded", "a", ["a", "b"], "RB", 6) == "b"
    assert selector.decide("guarded", "a", ["a", "b"], "RB", 11) == "a"
    selector.values["b"]["player"] = 90
    assert selector.decide("guarded", "a", ["a", "b"], "RB", 6) == "a"
    assert selector.choose("guarded", (), "K:x", {}, order) == "K:x"


def test_guard_must_not_substitute_another_candidate(study):
    import grade_market_anchor as grade

    key = dict(profile="espn", season=2022, rep=0, weight=0.35, seat=1)
    seats = pd.DataFrame([dict(**key, policy="adp")])
    turns = pd.DataFrame(
        [
            dict(**key, round=i, policy=p, base="a", pick="a" if p == "adp" else "b")
            for p in study.POLICIES
            for i in range(1, 15)
        ]
    )
    grade.validate_turns(turns, seats)
    turns.loc[turns.policy == "guarded", "pick"] = "c"
    with pytest.raises(ValueError, match="substituted"):
        grade.validate_turns(turns, seats)


def test_distinct_pairs_count_each_policy_separately(study):
    import grade_market_anchor as grade

    data = pd.DataFrame(
        [
            dict(
                profile="espn",
                season=2022,
                round=1,
                phase="1-5",
                policy=policy,
                position="RB",
                base="a",
                pick="b",
            )
            for policy in ("local_anchor", "guarded")
            for _ in range(3)
        ]
    )
    forecasts = pd.DataFrame(
        [
            dict(
                profile="espn",
                season=2022,
                position="RB",
                pid=k,
                adp=p,
                points=y,
                price=x,
                player=x,
                anchor=x,
                equal=x,
            )
            for k, p, y, x in [("a", 1, 100, 90), ("b", 5, 80, 95)]
        ]
    )
    joined = grade.join_turns(data, forecasts)
    report = grade.decisions(joined)
    selected = report[
        (report["sample"] == "distinct") & (report.profile == "all") & (report.season == "all")
    ]
    assert set(selected.policy) == {"guarded", "local_anchor"}
    assert selected.n.eq(1).all() and selected.optimism.eq(25).all()
    with pytest.raises(ValueError, match="Outside"):
        grade.join_turns(data, forecasts.assign(adp=[1, 12]))
