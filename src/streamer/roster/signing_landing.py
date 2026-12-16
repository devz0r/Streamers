"""The chance a veteran signed in season plays, and when, given where he is listed.

This is the "landing" model of the held-out test on the signing history
(``scripts/validate_signings.py``; DECISIONS "Veteran signing rebuild and
predeclared tests (week 15)"), refitted on every complete season 2016-2025:
the empirical chance of a debut and the wait for it, at k completed club
games without one, pooled by k and the club's remaining games (1-4, 5-9,
10+), then split by landing (active roster, practice squad, other), each
child shrunk toward its parent by ten cases. It beat the 17-case curve and
the pooled one on play log loss in all ten held-out seasons at signing, and
on the wait. It was kept display only because nflverse's weekly files for
past seasons may already show moves made after the signing -- a worry about
the history, not about today's listing, which is read when it is published
(``roster.signing_status``). So it prices a current signing only from a
live listing (DECISIONS "Practice-squad signings priced from the
practice-squad history (week 15)"). Tested against the validator's own
predictions in ``tests/test_signing_landing.py``.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

YEARS = range(2016, 2026)
SUPPORT = 18
PARENT = 10
LANDINGS = ("ACT", "DEV")


def _bucket(remaining: int) -> int:
    return 0 if remaining <= 4 else 1 if remaining <= 9 else 2


def _pmf(values: np.ndarray, remaining: int) -> np.ndarray:
    counts = np.zeros(SUPPORT)
    counts[:min(remaining, len(values))] = values[:remaining]
    if not counts.sum():
        counts[remaining - 1] = 1
    return counts / counts.sum()


def _checkpoints(r) -> range:
    if not r.complete or pd.isna(r.played):
        return range(0)
    return range(min(int(r.planned), int(r.debut_wait) + 1) if r.played else int(r.team_games_left))


class Curves:
    """Counts of signings at risk and debut waits, by (k), (k, bucket) and (k, bucket, landing)."""

    def __init__(self, table: pd.DataFrame):
        self.counts: dict = defaultdict(int)
        self.waits: dict = defaultdict(lambda: np.zeros(SUPPORT))
        for r in table.itertuples():
            if r.season not in YEARS:
                continue
            landing = r.landed_as if r.landed_as in LANDINGS else "other"
            for k in _checkpoints(r):
                group = (k, _bucket(int(r.planned) - k))
                for key in ((k,), group, group + (landing,)):
                    self.counts[key] += 1
                    if r.played:
                        self.waits[key][int(r.debut_wait) - k] += 1

    def predict(self, landing: str, k: int, remaining: int) -> tuple[float, np.ndarray] | None:
        """P(he plays this season) and the wait for his first game (residual club
        games, 0 = the next one), k games after signing with ``remaining`` left."""
        if remaining <= 0 or not self.counts.get((0,)):
            return None
        base = (k,) if self.counts.get((k,)) else (0,)
        w = self.waits[base]
        play = (w.sum() + .5) / (self.counts[base] + 1)
        wait = _pmf(w if w.sum() else self.waits[(0,)], remaining)
        group = (k, _bucket(remaining))
        for key in (group, group + (landing if landing in LANDINGS else "other",)):
            if key not in self.counts:
                continue
            c = self.waits[key]
            play = (c.sum() + PARENT * play) / (self.counts[key] + PARENT)
            wait = _pmf(c + PARENT * wait, remaining)
        return float(play), wait


@lru_cache(maxsize=4)
def _curves(path: str) -> Curves | None:
    p = Path(path)
    if not p.exists():
        return None
    try:
        return Curves(pd.read_csv(p, usecols=["season", "landed_as", "complete", "played", "planned",
                                              "debut_wait", "team_games_left"]))
    except Exception as exc:  # noqa: BLE001 - without the history the 17-case curve prices him
        log.warning("signing landing curves unavailable: %s", type(exc).__name__)
        return None


def curve(cfg, landing: str | None, k: int, remaining: int) -> tuple[float, np.ndarray] | None:
    """The landing curve for a live listing; None (the 17-case curve) without one."""
    if landing not in LANDINGS:
        return None
    c = _curves(str(cfg.data_dir / "signing_history.csv"))
    return c.predict(landing, int(k), int(remaining)) if c is not None else None
