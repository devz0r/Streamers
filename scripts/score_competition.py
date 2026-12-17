"""Aggregate the two forecast targets and paired waiver policy results."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from streamer.roster.competition import COLUMNS

KEYS = ["Current", *COLUMNS]
ARMS = ["Current", "Own", "Demand", "Full"]


def score(g, name):
    actual = g[["any", "ahead"]].to_numpy(float)
    p = g[[name, name + "_ahead"]].to_numpy(float)
    if not (len(p) and np.all(np.isfinite(actual)) and (p >= -1e-12).all() and (p <= 1 + 1e-12).all()
            and (p[:, 1] <= p[:, 0] + 1e-12).all() and (actual[:, 1] <= actual[:, 0]).all()):
        raise ValueError("Missing or inconsistent probability pair")
    q = p.clip(1e-6, 1 - 1e-6)
    return np.array([p.mean(axis=0), -(actual * np.log(q) + (1 - actual) * np.log1p(-q)).mean(axis=0),
                     ((p - actual) ** 2).mean(axis=0)])


def fmt(pair, digits=4):
    return " / ".join(f"{v:.{digits}f}" for v in pair)


def compare(data, period):
    print("\nPeriod | N | Events | Model | Mean odds | Log loss | Brier | Log loss change | Worse periods")
    print("---|" * 8 + "---")
    worse = {key: np.zeros(2, dtype=int) for key in KEYS}
    for name, g in [*data.groupby(period), ("All", data), ("Top ten", data.loc[data.top]),
                    ("Recommended", data.loc[data.recommended])]:
        if not len(g):
            print(name, "| 0 | — | No paired observations | — | — | — | — | —")
            continue
        current = score(g, "Current")
        for key in KEYS:
            p, ll, br = score(g, key)
            delta = ll - current[1]
            if isinstance(name, (int, np.integer)):
                worse[key] += delta > 1e-12
            print(name, len(g), fmt(g[["any", "ahead"]].sum(), 0), key, fmt(p), fmt(ll), fmt(br), fmt(delta),
                  fmt(worse[key], 0) if name == "All" and key != "Current" else "—", sep=" | ")
    print("\nTarget | Model | Below 5% | 5 to <20% | 20 to <50% | 50% or higher | Mean absolute bin gap")
    print("---|" * 6 + "---")
    for target in ("any", "ahead"):
        for key in ("Current", "Full"):
            col = key if target == "any" else key + "_ahead"
            band = np.searchsorted([.05, .20, .50], data[col], side="right")
            bins = []
            gap = 0.
            for j in range(4):
                h = data.loc[band == j]
                if h.empty:
                    bins.append("—")
                    continue
                expected, actual = h[col].mean(), h[target].mean()
                gap += len(h) * abs(expected - actual)
                bins.append(f"{len(h)} / {expected:.1%} / {actual:.1%}")
            print(target, key, *bins, f"{gap / len(data):.2%}", sep=" | ")
    print("\nFull versus | Log loss change | Brier change | Worse periods by log loss")
    print("---|" * 3 + "---")
    for key in KEYS[:-1]:
        diff = score(data, "Full") - score(data, key)
        bad = np.sum([score(g, "Full")[1] > score(g, key)[1] + 1e-12 for _, g in data.groupby(period)], axis=0)
        print(key, fmt(diff[1]), fmt(diff[2]), fmt(bad, 0), sep=" | ")


def live(data, horizon):
    g = data.loc[(data.horizon == horizon) & (data.week >= 10)]
    if set(g.week) != set(range(10, 16 if horizon == "Wednesday" else 15)):
        raise ValueError("Incomplete archive")
    print(f"\n**{horizon}**\n")
    print("Week | Pool | Own pickups | Missing | Missing weekly forecast | Paired")
    print("---|" * 5 + "---")
    for name, rows in [*g.groupby("week"), ("All", g)]:
        print(name, len(rows), sum(~rows.observed & ~rows.missing), rows.missing.sum(), rows.no_forecast.sum(),
              rows.observed.sum(), sep=" | ")
    paired = g.loc[g.observed].copy()
    for col in ("any", "ahead"):
        paired[col] = paired[col].astype(float)
    compare(paired, "week")


def replay(root, profile, n):
    results, scores = [], []
    for year in range(2022, 2026):
        r = pd.read_csv(root / f"results-{profile}-{year}.csv")
        s = pd.read_csv(root / f"scores-{profile}-{year}.csv")
        seeds = {1000 * year + i for i in range(201, 201 + n)}
        if (not r.year.eq(year).all() or not s.year.eq(year).all() or set(s.seed) != seeds
                or len(r) != n * len(ARMS) or any(set(r.loc[r.arm == a, "seed"]) != seeds for a in ARMS)
                or r.drop(columns="unsupported").isna().any().any()
                or r.landed.gt(r.requests).any() or not r.loc[r.arm == "Current", "unsupported"].eq(0).all()
                or r.loc[r.arm == "Current", "requests"].sum() != s.recommended.sum()):
            raise ValueError("Incomplete paired replay")
        results.append(r)
        scores.append(s)
    r = pd.concat(results, ignore_index=True)
    s = pd.concat(scores, ignore_index=True)
    print("\n**Plan outcomes**\n")
    print("Season | Arm | Drafts | Plans | Changed | Requests | Landed | First won | Wins | Playoffs | Titles | Gained / lost")
    print("---|" * 11 + "---")
    for year, g in [*r.groupby("year"), ("All", r)]:
        inc = g.loc[g.arm == "Current"].set_index("seed")
        for arm in ARMS:
            rows = g.loc[g.arm == arm].set_index("seed")
            flips = rows.title - inc.title
            print(year, arm, len(rows), rows.requests.gt(1).sum(), rows.changed.sum(), rows.requests.sum(),
                  rows.landed.sum(), rows["first"].sum(), f"{rows.wins.sum():g}", rows.playoffs.sum(), rows.title.sum(),
                  f"{(flips > 0).sum()} / {(flips < 0).sum()}", sep=" | ")
    print("\n**Replay forecasts**")
    compare(s, "year")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("source", choices=("archive", "replay"))
    parser.add_argument("--leagues", type=int, default=16)
    args = parser.parse_args()
    for profile in ("espn", "yahoo"):
        print(f"\n### {profile.upper()} {args.source}")
        if args.source == "archive":
            data = pd.read_csv(args.folder / f"archive-{profile}.csv")
            for h in ("Next", "Wednesday"):
                live(data, h)
        else:
            replay(args.folder, profile, args.leagues)
