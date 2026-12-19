"""Offline paired scores for the public contingency replay."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from score_lineup_choices import credit

KEY = ["profile", "year", "draft", "week", "seat"]
COMPARISONS = [("bench", "fixed"), ("flex", "bench"), ("flex", "fixed"),
               ("flex", "early"), ("covered", "flex"), ("win", "win_fixed"), ("win", "flex")]


def validate(data):
    primary = data[data.lead.ne(60)]
    expected = {(p, y, d, w, i) for p, n in (("espn", 10), ("yahoo", 14))
                for y in range(2022, 2026) for d in range(1701, 1709)
                for w in range(1, 15) for i in range(n)}
    if len(primary) != len(expected) or set(primary[KEY].itertuples(index=False, name=None)) != expected:
        raise ValueError("Incomplete seat coverage")
    if not data.status.isin(["short", "no_risk", "eligible"]).all():
        raise ValueError("Unknown status")
    e = data[data.status.eq("eligible")]
    if (not e.lead.isin([60, 90]).all() or e.duplicated(KEY+["lead"]).any()
            or not e.groupby(KEY).size().eq(2).all()):
        raise ValueError("Timing scenarios must be paired")


def strict_types():
    return {arm + "_swaps": "string" for pair in COMPARISONS for arm in pair}


def events(g, col):
    # IDs are anonymous player codes. Count each player-season-week once.
    return {(year, week, player) for year, week, ids in
            g[["year", "week", col]].dropna().itertuples(index=False, name=None)
            for player in str(ids).split()}


def summarize(d, candidate, base):
    usable = d.dropna(subset=[candidate, base, "opponent"])
    g = usable
    before, after = (credit(g[name], g.opponent) for name in [base, candidate])
    delta = after-before
    clustered = (delta-delta.mean()).groupby([g.year, g.week]).sum()
    n = len(clustered)
    se = np.sqrt((clustered**2).sum()*n/(n-1)) if n > 1 else np.nan
    changed = g[candidate+"_ids"] != g[base+"_ids"]
    if ((~changed) & g[candidate].ne(g[base])).any():
        raise ValueError("Equal starters scored differently")
    return dict(eligible=len(d), scored=len(g), missing=len(d)-len(g), changed=changed.sum(),
                events=len(events(g, candidate+"_swaps") | events(g, base+"_swaps")),
                base_wins=before.sum(), candidate_wins=after.sum(), net=delta.sum(), se=se,
                gains=(delta > 0).sum(), losses=(delta < 0).sum(), clusters=n,
                points=(g[candidate]-g[base]).sum())


def exposed(d, candidate, base):
    if base == "early":
        return d.flex_q > d.early_q
    if base == "bench":
        return (d.moves > 0) & (d.flex_q > 0)
    return (d[candidate+"_q"] > 0) | (d[base+"_q"] > 0)


def score(data):
    validate(data)
    rows, coverage = [], []
    for (profile, lead), batch in data[data.status.eq("eligible")].groupby(["profile", "lead"]):
        for season, g in [("all", batch), *batch.groupby("year")]:
            keys = dict(profile=profile, minutes=int(lead), season=season)
            for arm in ("bench", "flex", "early", "covered", "win"):
                swaps = g[arm+"_swaps"].dropna().astype(str).str.split().str.len()
                coverage.append(dict(**keys, arm=arm, risk_rosters=len(g), flex_moves=g.moves.sum(),
                                     risky_starts=g[arm+"_q"].sum(), plans=g[arm+"_plans"].sum(),
                                     inactive=g[arm+"_absent"].sum(), executions=swaps.sum(),
                                     distinct_events=len(events(g, arm+"_swaps"))))
            for candidate, base in COMPARISONS:
                eligible = g[exposed(g, candidate, base)]
                dated = eligible[eligible[base+"_dated"].eq(True) & eligible[candidate+"_dated"].eq(True)]
                for scope, sample in [("exposed", eligible), ("dated", dated), ("all_risk", g)]:
                    rows.append(dict(**keys, candidate=candidate, base=base, scope=scope,
                                     **summarize(sample, candidate, base)))
    return pd.DataFrame(rows), pd.DataFrame(coverage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    data = pd.read_csv(args.panel, dtype=strict_types())
    results, counts = score(data)
    if args.save:
        args.save.mkdir(exist_ok=True, parents=True)
        for key, frame in [("scores", results), ("coverage", counts)]:
            frame.to_csv(args.save / f"contingency_{key}.csv", index=False, float_format="%.8f")
    print(data[data.lead.ne(60)].groupby(["profile", "status"]).size())
    print(results.query("season=='all' and scope=='exposed' and minutes==90").round(3).to_string(index=False))
