"""The landing curves that price a signing listed on a practice squad or active roster."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from streamer.roster.signing_landing import Curves

ROOT = Path(__file__).resolve().parents[1]


def _validator():
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("validate_signings", ROOT / "scripts" / "validate_signings.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["validate_signings"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_the_live_curves_are_the_validated_landing_model_refitted_on_every_season():
    v = _validator()
    table = pd.read_csv(ROOT / "data" / "signing_history.csv")
    rows = list(table.itertuples())
    fold = v.Fold(rows, held=None)
    curves = Curves(table)
    checked = 0
    for r in rows:
        if not r.complete or r.season not in range(2016, 2026):
            continue
        for k in list(v.checkpoints(r))[:3]:
            want = fold.predict(r, k)["landing"]
            play, wait = curves.predict(r.landed_as, k, int(r.planned) - k)
            assert play == pytest.approx(want.play) and np.allclose(wait, want.wait)
            checked += 1
        if checked > 200:
            break
    assert checked > 200


def test_a_practice_squad_signing_plays_less_often_than_an_active_one_and_than_the_17_cases():
    from streamer.roster.futures import after_signing

    curves = Curves(pd.read_csv(ROOT / "data" / "signing_history.csv"))
    for k, left in ((0, 12), (1, 4)):
        dev, act = curves.predict("DEV", k, left)[0], curves.predict("ACT", k, left)[0]
        assert dev < act and dev < after_signing(k)[0]
