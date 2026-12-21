"""Synthetic fixtures for paired draft diagnostics."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def audit(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import audit_title_search

    return audit_title_search


def test_frozen_decisions_and_crossed_streams(audit, monkeypatch):
    search = audit.Audit.__new__(audit.Audit)
    search.n = 10
    search.frozen = {}
    search.audit = []
    search.triple = False
    search.repeats = [SimpleNamespace(), SimpleNamespace()]
    calls = []
    for idx, s in enumerate([search, *search.repeats]):
        s.rng = idx
        s.strength = idx

    def compare(self, prefix, choices):
        calls.append((prefix, self.rng, self.strength))
        self.rng += 1
        return np.array([0.10, 0.14 if self.strength == 0 else 0.08])

    monkeypatch.setattr(audit.td.Search, "compare", compare)
    options = ["p", "q"]
    assert audit.pick(search.compare(("a",), options)) == 1
    row = search.audit[0]
    assert row["availability"] == 0 and row["completion"] == 1
    assert row["retained"] == 0 and row["independent"] == pytest.approx(-0.02)
    assert calls == [(("a",), i, j) for i, j in [(0, 0), (1, 1), (2, 2), (0, 1), (1, 0)]]
    assert search.rng == 1
    search.triple = True
    assert audit.pick(search.compare(("a",), options)) == 0
    assert len(calls) == 5
    search.compare(("b",), options)
    assert calls[-3:] == [(("b",), i, i) for i in range(3)]
    with pytest.raises(ValueError):
        search.compare(("a",), ["p", "r"])


def test_labels_exclude_postseason_and_units(audit):
    data = SimpleNamespace(points={(1, "a"): 0.0, (2, "a"): 12.0, (18, "a"): 100.0, (1, "K"): 3.0})
    labels = audit.actuals(data, {"a": None, "b": None})
    assert labels == {"a": (6.0, 2 / 17), "b": (0.0, 0.0)}
    assert audit.total(labels["a"]) == pytest.approx(12.0)


def test_room_winner_uses_seed_and_tied_forecast_rank(audit):
    state = SimpleNamespace(
        seeds=[1, 0, 2],
        teams=[SimpleNamespace(points_for=x) for x in [10, 30, 20]],
        results=[dict(teams=["0", "1"], scores={"0": 100, "1": 100})],
    )
    g = audit.grade_room(state, np.array([0.1, 0.8, 0.1]))
    assert g["winner_rank"] == 1 and g["top_won"] == 1
    assert g["brier"] == pytest.approx(0.02) and g["brier"] < g["flat"]
    with pytest.raises(ValueError):
        audit.grade_room(state, np.zeros(3))


def test_same_position_only(audit):
    rows = [dict(switch=1, base="a", choice="b"), dict(switch=1, base="a", choice="c")]
    pool = {"a": ("RB",), "b": ("RB",), "c": ("TE",)}
    g = audit.score_switches(rows, pool, {"a": (8, 1), "b": (10, 1)}, {"a": (10, 1), "b": (5, 1)})
    assert g[0]["expected_gap"] == 34
    assert g[0]["realized_gap"] == -85
    assert "expected_gap" not in g[1]


def test_budget_matching_not_row_order(audit):
    import grade_title_search as grade

    d = pd.DataFrame(
        [
            dict(
                profile="espn",
                season=2024,
                weight=0.35,
                rep=0,
                seat=i,
                policy=policy,
                title=int((i == 1) == (policy == "title")),
                wins=7,
                points=1000,
                made=1,
                bye=1,
            )
            for i in range(3)
            for policy in ("triple", "title")
        ]
    )
    g = grade.compare_budget(d.sample(frac=1, random_state=21))
    assert g.gains.eq(2).all() and g.losses.eq(1).all() and g.delta_titles.eq(1).all()


def test_hindsight_rate_does_not_infer_missing_players(audit):
    from title_value_audit import substitute

    prior = {"a": (10, 0.8), "b": (7, 0.4)}
    labels = {"a": (20, 0.3), "b": (0.0, 0.0)}
    arms = substitute(prior, labels)
    assert arms["rate_only"] == {"a": (20, 0.8), "b": (7, 0.4)}
    assert arms["weeks_only"] == {"a": (10, 0.3), "b": (7, 0.0)}
    assert arms["prior"] == prior and arms["hindsight"] == labels
