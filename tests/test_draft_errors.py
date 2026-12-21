"""Small offline selection and forecast diagnostics."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def audit(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import grade_draft_errors as grade
    import trace_draft_errors as trace

    return grade, trace


def forecasts():
    return pd.DataFrame(
        [
            dict(
                profile="espn",
                year=2023,
                position="TE",
                method="player",
                pid=pid,
                price=price,
                mean=rate,
                prob=n / 17,
                projected=n * rate,
                points=y,
                weeks=w,
                ppg=y / w if w else np.nan,
                games=10,
                free=False,
                rookie=False,
            )
            for pid, price, rate, n, y, w in [
                ("a", 5, 10, 12, 130, 13),
                ("b", 6, 11, 13, 120, 12),
                ("c", 28, 10, 17, 0, 0),
            ]
        ]
    )


def test_costs_include_zero_outcomes(audit):
    g, _ = audit
    d = g.scores(forecasts()).set_index("pid")
    assert d.at["b", "week_cost"] == pytest.approx(11)
    assert d.at["b", "rate_cost"] == 12
    assert d.at["c", "week_cost"] == 170
    assert d.at["c", "rate_cost"] == 0 and pd.isna(d.at["c", "ppg"])
    assert d.at["c", "over16"]
    assert d.at["b", "adjusted"] == 16.5
    with pytest.raises(ValueError):
        g.scores(forecasts().assign(prob=2))
    with pytest.raises(ValueError):
        g.scores(pd.concat([forecasts(), forecasts()]))


def test_freeze_first_then_grade(audit):
    g, t = audit
    f = forecasts()
    picks = list(t.shortlist(list("abc"), dict(zip(f.pid, f.projected))))
    assert [k for _, k, _ in picks] == list("abccc")
    assert list(t.shortlist(["b", "a"], dict(a=2, b=2)))[-1][1] == "b"
    turns = pd.DataFrame(
        [
            dict(profile="espn", year=2023, round=4, base="a", width=w, pid=k, pool=pool)
            for w, k, pool in picks
        ]
    )
    d = g.scores(f)
    graded = g.pool_costs(g.attach(turns, d), d)
    assert graded.iloc[0].excess == 0
    assert graded.iloc[1].excess == pytest.approx(16.5)
    assert graded.iloc[-1].pool_bias == pytest.approx((-10 + 23 + 170) / 3)
    diff = g.disagreements(graded).iloc[0]
    assert diff.realized == -130 and diff.edge == 50
    assert diff.optimism == pytest.approx(diff.week_gap + diff.rate_gap)
    with pytest.raises(ValueError):
        g.attach(turns.assign(pid="absent"), d)


def test_repeated_pairs_are_deduplicated_within_phase(audit):
    g, _ = audit
    turns = pd.DataFrame(
        [
            dict(profile="espn", year=2023, round=i, base="a", pid="b", width="all")
            for i in (1, 2, 6)
        ]
    )
    report = g.pair_reports(g.disagreements(g.attach(turns, g.scores(forecasts()))))
    totals = report[report.split == "overall"].set_index("sample")
    assert totals.at["pair", "n"] == 1 and totals.at["turn", "n"] == 3
    assert report[(report.split == "phase") & (report["sample"] == "pair")].n.sum() == 2


def test_player_removal_covers_both_roles(audit):
    g, _ = audit
    d = pd.DataFrame(
        [
            dict(
                profile="espn",
                pid=k,
                base=b,
                year=y,
                phase="1-5",
                realized=v,
                optimism=10 - v,
                edge=10,
                position="QB",
                week_gap=10 - v,
                rate_gap=0,
            )
            for k, b, y, v in [("a", "b", 2022, 10), ("c", "a", 2023, 20), ("c", "d", 2023, -5)]
        ]
    )
    report = g.sensitivity(d)
    assert report[report.omit == "single_player_min"].realized.eq(-5).all()
    weights = g.concentration(d)
    assert weights.query(
        "split=='overall' and weighting=='selected_across_formats'"
    ).realized.item() == pytest.approx(8.75)


def test_missing_or_changed_board_rejected(audit):
    g, t = audit
    turn = dict(profile="espn", year=2023, round=1, rep=0, weight=0.35, seat=1, pid="a", base="a")
    picks = pd.DataFrame([dict(**turn, policy=k) for k in ("adp", *t.RULES)])
    choices = pd.DataFrame([dict(**turn, width=str(k)) for k in t.WIDTHS])
    g.check_boards(picks, choices)
    with pytest.raises(ValueError):
        g.check_boards(picks, choices.iloc[:-1])
    with pytest.raises(AssertionError):
        g.check_boards(picks, choices.assign(base="c"))
