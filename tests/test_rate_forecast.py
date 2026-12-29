"""Preseason scoring-rate signals: teammates by price and the error measure's season filter."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import injury_forecast as inj
import rate_forecast as rate


def test_teammates_ignore_the_player_and_unlisted_names():
    g = pd.DataFrame(
        [
            ("a", "KC", "RB", 10.0),
            ("b", "KC", "RB", 50.0),
            ("c", "KC", "RB", 190.0),
            ("q", "KC", "QB", 30.0),
            ("d", "SF", "RB", 20.0),
        ],
        columns=["pid", "club", "position", "price"],
    ).set_index("pid")
    out = rate.mates(g.assign(log_price=np.log1p(g.price)))
    assert out.mates.to_dict() == {"a": 1, "b": 1, "c": 2, "q": 0, "d": 0}
    assert out.mate_price["a"] == pytest.approx(np.log1p(50))
    assert out.mate_price["b"] == pytest.approx(np.log1p(10))
    assert out.mate_price["d"] == pytest.approx(np.log1p(200))
    assert out.passer_price["a"] == pytest.approx(np.log1p(30))


def test_only_named_groups_wait_for_clean_seasons():
    rows = [
        dict(year=y, profile="espn", model=m, price=5, ppg=v, weeks=17, points=17 * v, prob=1.0)
        | {"mean": 0.0}
        for y in range(2013, 2026)
        for m in ("base", "all")
        for v in (8.0, 12.0)
    ]
    d = pd.DataFrame(rows)
    d.loc[d.year % 2 == 0, "mean"] = 1.0
    assert set(inj.explained(d, late=()).seasons) == {13}
    assert set(inj.explained(d).seasons) == {8}
