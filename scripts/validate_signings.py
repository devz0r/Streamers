"""Offline paired season holdouts. Protocol in DECISIONS, before the score tables."""

from __future__ import annotations

import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import numpy as np
import pandas as pd

from streamer.roster.futures import after_signing

if __package__:
    from .build_signing_history import verify
else:
    from build_signing_history import verify

YEARS = range(2016, 2026)
SUPPORT = np.arange(18)
PARENT = 10
MODELS = ("legacy", "pool", "landing", "position", "detail", "need", "lead", "contract")
PAIRS = (("legacy", "pool"), ("legacy", "landing"), ("pool", "landing"),
         ("landing", "position"), ("position", "detail"), ("landing", "need"),
         ("landing", "lead"), ("landing", "contract"))


def fields(r):
    return dict(landing=r.landed_as if r.landed_as in ("ACT", "DEV") else "other",
                position=r.position, need=None if pd.isna(r.need) else r.need > 0,
                lead=None if pd.isna(r.lead_share) else r.lead_share >= .6,
                contract=None if pd.isna(r.minimum) else bool(r.minimum))


def checkpoints(r):
    """k is measured before the next possible game. Finals, never pending rows."""
    if not r.complete or pd.isna(r.played):
        return range(0)
    return range(min(r.planned, int(r.debut_wait)+1) if r.played else r.team_games_left)


def cells(r, k):
    f = fields(r)
    remaining = r.planned - k
    bucket = 0 if remaining <= 4 else 1 if remaining <= 9 else 2
    group = (k, bucket)
    land = group + (f["landing"],)
    pos = land + (r.position,)
    keys = dict(pool=group, landing=land, position=pos, detail=pos+(remaining,))
    for col in ("need", "lead", "contract"):
        if f[col] is not None:
            keys[col] = land + (col, f[col])
    return keys


@dataclass(frozen=True)
class Forecast:
    play: float
    wait: np.ndarray
    level: float


def pmf(values, remaining):
    counts = np.zeros(len(SUPPORT))
    counts[:min(remaining, len(values))] = values[:remaining]
    if not counts.sum():
        counts[remaining-1] = 1
    return counts / counts.sum()


class Fold:
    def __init__(self, rows, held):
        self.counts = defaultdict(int)
        self.waits = defaultdict(lambda: np.zeros(len(SUPPORT)))
        levels = defaultdict(list)
        for r in rows:
            if r.season not in YEARS or r.season == held:
                continue
            for k in checkpoints(r):
                for key in [(k,), *cells(r, k).values()]:
                    self.counts[key] += 1
                    if r.played:
                        self.waits[key][int(r.debut_wait)-k] += 1
                        if k == 0:
                            levels[key].append(r.ppg)
        self.levels = {key: median(v) for key, v in levels.items()}

    def predict(self, r, k):
        remaining = r.planned - k
        p, wait = after_signing(k)
        out = {"legacy": Forecast(p, pmf(wait, remaining), r.prior_ppg)}
        base = (k,) if self.counts.get((k,)) else (0,)
        if not self.counts.get((0,)) or (0,) not in self.levels:
            return None
        counts = self.waits[base]
        root = Forecast((counts.sum()+.5)/(self.counts[base]+1),
                        pmf(counts if counts.sum() else self.waits[0,], remaining),
                        self.levels[0,])
        keys = cells(r, k)
        for name in MODELS[1:]:
            parent = {"pool": None, "landing": "pool", "position": "landing",
                      "detail": "position"}.get(name, "landing")
            prior = out[parent] if parent else root
            key = keys.get(name)
            if key not in self.counts:
                out[name] = prior
                continue
            counts = self.waits[key]
            n = counts.sum()
            level = self.levels.get(key, prior.level)
            out[name] = Forecast((n + PARENT*prior.play)/(self.counts[key]+PARENT),
                                 pmf(counts + PARENT*prior.wait, remaining),
                                 (n*level + PARENT*prior.level)/(n+PARENT))
        # Diagnostic only: suppress elapsed information while keeping the
        # same remaining opportunities, landing and position at prediction.
        if k:
            blind = self.predict(r._replace(planned=remaining), 0)
            out["no elapsed"] = blind["position"]
        else:
            out["no elapsed"] = out["position"]
        return out


def score(rows):
    records = []
    for y in YEARS:
        fold = Fold(rows, y)
        for i, r in enumerate(rows):
            if r.season != y:
                continue
            for k in checkpoints(r):
                preds = fold.predict(r, k)
                if not preds:
                    continue
                for name, pred in preds.items():
                    p = min(1-1e-6, max(1e-6, pred.play))
                    loss = -math.log(p if r.played else 1-p)
                    brier = (pred.play-int(r.played))**2
                    metrics = {"play": loss, "Brier": brier}
                    if r.played:
                        metrics["wait"] = np.square(pred.wait.cumsum() - (SUPPORT >= r.debut_wait-k)).sum()
                    if k == 0:
                        if r.played:
                            metrics["PPG"] = abs(pred.level-r.ppg)
                        share = pred.play * (pred.wait @ np.maximum(0, r.planned-SUPPORT)) / r.planned
                        metrics["Fixed"] = abs(r.prior_ppg*share-r.ptg)
                        metrics["PTG"] = abs(pred.level*share-r.ptg)
                    records.append(dict(year=y, signing=i, k=k, model=name, high=r.prior_ppg >= 6, **metrics))
    return pd.DataFrame(records)


def audit(d):
    print("#### Counts and contrasts\n")
    print("Year | N | 6+ | ACT/DEV/other | QB/RB/WR/TE | played/pending | need/lead/contract known")
    print("---|---|---|---|---|---|---")
    for y, g in d.groupby("season"):
        def tally(column, labels):
            return "/".join(str((g[column] == value).sum()) for value in labels)
        coverage = "/".join(str(g[col].count()) for col in ("need", "lead_share", "minimum"))
        print(f"{y} | {len(g)} | {(g.prior_ppg >= 6).sum()} | {tally('landing', ['ACT','DEV','other'])} | "
              f"{tally('position', ['QB','RB','WR','TE'])} | {g.played.sum()}/{g.played.isna().sum()} | {coverage}")
    print("\nYear | 6+ ACT/DEV/other | 6+ QB/RB/WR/TE | 6+ debuts | 6+ known need/lead/contract")
    print("---|---|---|---|---")
    for y, g in d[d.prior_ppg >= 6].groupby("season"):
        def split(col, labels):
            return "/".join(str((g[col] == label).sum()) for label in labels)
        known = "/".join(str(g[col].count()) for col in ("need", "lead_share", "minimum"))
        print(y, split("landing", ("ACT", "DEV", "other")), split("position", ("QB", "RB", "WR", "TE")),
              g.played.sum(), known, sep=" | ")
    print("\nWithin-season contrasts give debuts/signings on each side. An asterisk marks a side below five. "
          "A dash means one or both groups absent. Contract is unavailable throughout.\n")
    print("Year | ACT vs DEV | need vs none | lead ≥60% vs below\n---|---|---|---")
    for y in YEARS:
        g = d[d.season == y]
        pairs = []
        for col, a, b in (("landing", "ACT", "DEV"), ("need_flag", True, False), ("lead", True, False)):
            groups = [g[g[col] == x] for x in (a, b)]
            pairs.append(" vs ".join(f"{z.played.sum()}/{len(z)}" for z in groups)
                         + ("*" if min(map(len, groups)) < 5 else "") if all(map(len, groups)) else "—")
        print(y, *pairs, sep=" | ")


def report(scores, high):
    if high:
        scores = scores[scores.high]
    print("\n#### " + ("6+ prior PPR diagnostic" if high else "All eligible signings"))
    print("\nEach cell is baseline / candidate / change in loss. N counts distinct signings, K counts "
          "checkpoints. E counts signings with changed loss. E=0 is uninformative. "
          "Overall rows give years better/worse, excluding ties. N/A means no observed paired target. "
          "Contract is N/A in every season for every target (no dated deals). "
          "PPG has no elapsed detail at signing. Historical PPG is the unscaled prior.\n")
    for label, target, initial in (("Play at signing", "play", True), ("Play at risk", "play", False),
                                   ("Wait at signing", "wait", True), ("Wait at risk", "wait", False),
                                   ("PPG", "PPG", True), ("PTG", "PTG", True),
                                   ("PTG holding prior PPR fixed", "Fixed", True)):
        data = scores[scores.k == 0] if initial else scores
        data = data.dropna(subset=[target])
        metrics = [target, "Brier"] if target == "play" else [target]
        wide = data.groupby(["year", "signing", "model"])[metrics].mean().unstack("model")
        counts = data[data.model == "legacy"].groupby("year").size()
        print(f"\n**{label}**\n")
        pairs = list(PAIRS)
        if not initial:
            pairs.append(("no elapsed", "position"))
        if target == "Fixed":
            pairs = list(PAIRS[:3])
        if target == "PTG":
            pairs += [("legacy", m) for m in ("position", "detail", "need", "lead")]
        for ref, candidate in pairs:
            if candidate == "contract" or (candidate == "detail" and target == "PPG"):
                continue
            print(f"\n{ref} → {candidate} | N | K | E | " + " | ".join(metrics))
            print("---|" * (3+len(metrics)) + "---")
            changes = defaultdict(list)
            for year in [*YEARS, "All"]:
                g = wide if year == "All" else wide[wide.index.get_level_values(0) == year]
                if not len(g):
                    print(f"{year} | 0 | 0 | 0 | N/A")
                    continue
                k = counts.sum() if year == "All" else counts[year]
                exposed = (g[target][ref] - g[target][candidate]).abs() > 1e-12
                line = [year, len(g), k, int(exposed.sum())]
                for metric in metrics:
                    a, b = g[metric][ref].mean(), g[metric][candidate].mean()
                    delta = b-a
                    cell = f"{a:.5f}/{b:.5f}/{delta:+.5f}"
                    if year != "All":
                        changes[metric].append(delta)
                    else:
                        v = np.array(changes[metric])
                        cell += f" ({sum(v < -1e-12)}/{sum(v > 1e-12)})"
                    line.append(cell)
                print(*line, sep=" | ")


def main(path):
    d = pd.read_csv(path)
    verify(d)
    if not set(YEARS) <= set(d.season) or not d[d.season.isin(YEARS)].complete.all():
        raise ValueError("incomplete evaluation seasons")
    rows = list(d.itertuples())
    d = d.assign(**pd.DataFrame([fields(r) for r in rows]).rename(columns={"need": "need_flag"}))
    audit(d)
    scores = score(rows)
    for high in (False, True):
        report(scores, high)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path("data/signing_history.csv"))
