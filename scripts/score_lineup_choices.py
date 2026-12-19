"""Score anonymous paired lineup choices offline."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

BANDS = ["below40", "40to50", "50to60", "60plus"]


def credit(score, opponent):
    return score.gt(opponent).astype(float) + .5 * score.eq(opponent)


def prepare(data):
    if data.duplicated(["profile", "year", "week", "draft", "seat"]).any():
        raise ValueError("Repeated matchup side")
    d = data[~data.short].copy()
    for field in ("changed", "complete", "repeat", "swaps"):
        if not d[field].isin([True, False]).all():
            raise ValueError("Missing decision")
        d[field] = d[field].astype(bool)
    if (not d.ev_prob.between(0, 1).all() or not d.win_prob.between(0, 1).all()
            or not np.isfinite(d[["ev_score", "win_score", "opponent", "cost", "risk"]]).all().all()
            or (d.cost < -1e-6).any() or not d.edge_check.notna().eq(d.changed).all()
            or ((~d.changed) & (d.ev_score != d.win_score)).any()):
        raise ValueError("Invalid paired inputs")
    d["band"] = pd.cut(d.ev_prob, [-1, .4, .5, .6, 2], labels=BANDS, right=False)
    d["base"] = credit(d.ev_score, d.opponent)
    d["choice"] = credit(d.win_score, d.opponent)
    d["delta"] = d.choice - d.base
    d["points"] = d.win_score - d.ev_score
    d["predicted"] = d.win_prob - d.ev_prob
    return d


def summary(g):
    c = g[g.changed]
    clusters = (g.delta - g.delta.mean()).groupby([g.year, g.week]).sum()
    n = len(clusters)
    se = np.sqrt((clusters**2).sum()*n/(n-1)) if n > 1 else np.nan
    return dict(n=len(g), changed=len(c), points_wins=g.base.sum(), optimizer_wins=g.choice.sum(),
                net=g.delta.sum(), net_se=se, clusters=n, gains=(g.delta > 0).sum(),
                losses=(g.delta < 0).sum(), points=g.points.sum(), projected_cost=c.cost.sum(),
                predicted_gain=c.predicted.sum(), fresh_gain=c.edge_check.sum(), repeated=c.repeat.sum(),
                wider=(c.risk > 0).sum(), narrower=(c.risk < 0).sum(), margin_sd_delta=c.risk.mean(),
                expected=g.ev_prob.mean(), observed=g.base.mean(), swap_cases=c.swaps.sum())


def score(data):
    d = prepare(data)
    rows = []
    for profile, sample in d.groupby("profile"):
        for year, batch in [("all", sample), *sample.groupby("year")]:
            main = batch[batch.complete]
            for scope, cases in [("main", main), ("zero", batch), ("no_swaps", main[~main.swaps]),
                                 ("repeated", main[main.repeat]), ("changed", main[main.changed])]:
                for band in ["all", *BANDS]:
                    g = cases if band == "all" else cases[cases.band == band]
                    if len(g):
                        rows.append(dict(profile=profile, year=year, scope=scope, band=band, **summary(g)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    panel = pd.read_csv(args.panel)
    result = score(panel)
    if args.save:
        result.to_csv(args.save, index=False, float_format="%.8f")
    print(panel.groupby("profile").short.agg(["size", "sum"]))
    print(result.query("scope == 'main' and (band == 'all' or year == 'all')").round(4).to_string(index=False))
