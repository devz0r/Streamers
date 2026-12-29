import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import price_moves as pm


@pytest.mark.parametrize(
    "raw,name",
    [
        ("Saquon BarkleyS. Barkley NYG", "Saquon Barkley"),
        ("A.J. BrownA. Brown TEN", "A.J. Brown"),
        ("Odell Beckham Jr.O. Beckham Jr. CLE", "Odell Beckham Jr."),
    ],
)
def test_2019_names(raw, name):
    assert pm.short(raw) == name


def test_a_player_who_climbed_has_a_positive_move():
    dates = pm.LISTS[2021]
    e = pd.DataFrame(dict(date=dates, key="a", pos="RB", ecr=[20.0, 40.0, 30.0]))
    m = pm.moves(e, 2021).iloc[0]
    assert m.month == pytest.approx(np.log(2)) and m.fortnight == pytest.approx(np.log(1.5))


def test_grade_finds_a_planted_effect_and_ignores_noise():
    rng = np.random.default_rng(0)
    n = 700
    d = pd.DataFrame(dict(year=np.repeat(range(2019, 2026), 100), position="WR", expected=100.0))
    d["month"], d["fortnight"] = rng.normal(size=(2, n))
    d["points"] = 100 + 10 * d.month + rng.normal(size=n)
    out = pm.grade(d, {k: [k] for k in ("month", "fortnight")}).set_index("signal")
    assert out.cut["month"] > 0.9 and out.up["month"] == 7
    assert out.points["month"] == pytest.approx(-10 * np.log(0.9), abs=0.05)
    assert abs(out.cut["fortnight"]) < 0.05


def test_every_list_predates_the_first_kickoff():
    first = {2019: "09-05", 2020: "09-10", 2021: "09-09", 2022: "09-08"}
    first |= {2023: "09-07", 2024: "09-05", 2025: "09-04", 2026: "09-09"}
    for y, (last, month, fortnight) in pm.LISTS.items():
        assert month < fortnight < last < f"{y}-{first[y]}"
