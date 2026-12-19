"""Offline calibration, reliability and paired forward tests on anonymous forecasts."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

EVENTS = ("boom", "bust")
QUANTILES = {"floor15": .15, "ceiling85": .85}
TARGETS = [*EVENTS, *QUANTILES]
KEY = ["profile", "position", "band"]
LEVELS = [5, 8, 12, 16, 20]
GROUPS = ["late", "rise", "fall", "breakout", "injury", "late_rise", "early_rise", "uncertain"]


def prepare(d):
    if (not np.isfinite(d[TARGETS + ["forecast"]]).all().all()
            or not np.isfinite(d.score.dropna()).all()
            or not d.score.isna().eq(d.source == "unknown").all()
            or (d.floor15 < 0).any() or (d.floor15 > d.ceiling85).any()
            or (d[list(EVENTS)] < 0).any().any() or (d.boom + d.bust > 1.00000001).any()
            or (d.forecast < np.where(d.position == "QB", 12, 5)).any()):
        raise ValueError("Invalid scoring panel")
    d = d.copy()
    d["band"] = np.asarray(LEVELS)[np.digitize(d.forecast, LEVELS) - 1]
    d["uncertain"] = (d.play < 1).where(d.play.notna())
    return d


def losses(g):
    y = g.score
    result = {}
    for target, t in QUANTILES.items():
        residual = y - g[target]
        result[target] = np.maximum(t * residual, (t - 1) * residual)
    for target, actual in zip(EVENTS, [y >= 20, y <= 5]):
        result[target] = (actual - g[target]) ** 2
    return pd.DataFrame(result)


def summary(g):
    y = g.score
    return dict(n=len(g), below=(y < g.floor15).mean(), at_floor=(y == g.floor15).mean(),
                above=(y > g.ceiling85).mean(), at_ceiling=(y == g.ceiling85).mean(),
                covered=y.between(g.floor15, g.ceiling85).mean(),
                width=(g.ceiling85 - g.floor15).mean(), boom_pred=g.boom.mean(),
                boom_obs=(y >= 20).mean(), bust_pred=g.bust.mean(), bust_obs=(y <= 5).mean(),
                **losses(g).mean().add_suffix("_loss").to_dict())


def bust_offset(train):
    residuals = (train.score <= 5) - train.bust
    groups = train.assign(residual=residuals).groupby(KEY).residual
    return (groups.sum() / (groups.size() + 100)).rename("offset")


def correct(d, year):
    """Fit corrections only on previously resolved seasons within each profile."""
    if year not in (2023, 2024, 2025):
        raise ValueError("Outside predeclared folds")
    train = d[d.year.between(2022, year-1)].dropna(subset=["score"]).copy()
    test = d[d.year == year].dropna(subset=["score"]).copy()
    bust = bust_offset(train)
    train["boom"] = (train.score >= 20) - train.boom
    for target in QUANTILES:
        train[target] = train.score - train[target]
    groups = train.groupby(KEY)
    offsets = groups[["boom"]].mean()
    for target, t in QUANTILES.items():
        offsets[target] = groups[target].quantile(t)
    n = groups.size()
    adj = offsets.mul(n / (n + 100), axis=0).add_prefix("adj_")
    adj["adj_bust"] = bust
    result = test.join(adj, on=KEY)
    for target in TARGETS:
        result[target] = (test[target] + result["adj_" + target].fillna(0)).clip(
            lower=0, upper=1 if target in EVENTS else None)
    result["ceiling85"] = np.maximum(result.ceiling85, result.floor15)
    return result[test.columns]


def by_position(data):
    yield "all", data
    yield from data.groupby("position")


def paired(d):
    adjusted = pd.concat([correct(d, year) for year in (2023, 2024, 2025)])
    rows = []
    for profile, data in adjusted.groupby("profile"):
        for pos, g in by_position(data):
            before = losses(d.loc[g.index])
            after = losses(g)
            for target in TARGETS:
                delta = after[target] - before[target]
                folds = delta.groupby(g.year).mean()
                for year, batch in [*g.groupby("year"), ("pooled", g)]:
                    i = batch.index
                    rows.append(dict(profile=profile, position=pos, target=target, year=year,
                                     n=len(i), changed=(g.loc[i, target] != d.loc[i, target]).sum(),
                                     base=before.loc[i, target].mean(), corrected=after.loc[i, target].mean(),
                                     delta=delta.loc[i].mean(), better=(folds < 0).sum(),
                                     worse=(folds > 0).sum()))
    return pd.DataFrame(rows)


def slices(g):
    yield "all", g
    for flag in GROUPS:
        if flag in g and g[flag].notna().any():
            yield flag, g[g[flag].eq(True)]
    for band, batch in g.groupby("band"):
        yield f"from_{band}", batch


def score(d):
    d = prepare(d)
    rows, calibration = [], []
    for profile, data in d.groupby("profile"):
        for period, subset in [("history", data[data.year < 2026]), *data.groupby("year")]:
            valid = subset.dropna(subset=["score"])
            for position, sample in by_position(valid):
                keys = dict(profile=profile, period=period, position=position)
                for tag, g in slices(sample):
                    rows.append(dict(**keys, group=tag, **summary(g)))
                for event in EVENTS:
                    bins = (sample[event] * 10).astype(int).clip(upper=9)
                    for b, batch in sample.groupby(bins):
                        actual = batch.score >= 20 if event == "boom" else batch.score <= 5
                        calibration.append(dict(**keys, event=event, lower=b/10, n=len(batch),
                                                predicted=batch[event].mean(), observed=actual.mean()))
            for tag, g in [("offense", valid[valid.offense_snaps > 0]),
                           ("zero_sensitivity", subset.fillna({"score": 0.}))]:
                rows.append(dict(profile=profile, period=period, position="all", group=tag, **summary(g)))
    return {"tail_summary": pd.DataFrame(rows), "tail_reliability": pd.DataFrame(calibration),
            "tail_forward": paired(d)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    reports = score(pd.read_csv(args.panel))
    if args.save:
        args.save.mkdir(exist_ok=True, parents=True)
        for name, report in reports.items():
            report.to_csv(args.save / (name + ".csv"), index=False, float_format="%.8f")
    for name, table in reports.items():
        if name == "tail_summary":
            print(table.query("group == 'all' and period in ['history', 2026]").round(4).to_string(index=False))
        if name == "tail_forward":
            print(table.query("year == 'pooled' and position == 'all'").round(6).to_string(index=False))
