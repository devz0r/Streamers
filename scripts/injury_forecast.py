"""Do injury histories improve the preseason forecasts, and what would perfect ones be worth?

Offline research only. `forecast` writes how much of the remaining error each group of injury
features explains on later seasons. `ceiling` replays drafts that know only the weeks played, or
only the scoring rate, in advance.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import draft_scoring_market as ds
import long_replay as lr
import numpy as np
import pandas as pd
from scipy.stats import t as student
from sklearn.ensemble import HistGradientBoostingRegressor

pt, fd = lr.pt, lr.fd
SOFT = "Hamstring|Calf|Groin|Quad|Thigh"
MAJOR = "Knee|Achilles|Foot"
GROUPS = {
    "missed": ["missed1", "missed2", "listed1", "ended"],
    "type": ["soft1", "major1", "head1"],
    "workload": ["short1", "full_rate"],
    "opening": ["reserve_now"],
}
SHARED = [c for k in ("missed", "type", "workload") for c in GROUPS[k]]
DRAFTED = 175
CLEAN = 2016
OUT = ("Out", "Doubtful")


def season_health(root, y, profile):
    """One row per player: what one season's reports, rosters and snaps said about health."""
    stats = pd.read_parquet(root / f"player_stats_{y}.parquet")
    stats = stats[(stats.season == y) & stats.season_type.eq("REG") & stats.week.between(1, 17)]
    stats = stats.assign(
        points=stats.fantasy_points_ppr + (2 if profile == "yahoo" else 0) * stats.passing_tds
    )
    played = set(zip(stats.player_id, stats.week))
    injuries = pd.read_parquet(root / f"injuries_{y}.parquet")
    injuries = injuries[injuries.game_type.eq("REG") & injuries.week.between(1, 17)]
    injuries = injuries[injuries.gsis_id.notna()]
    rosters = pd.read_parquet(root / f"rosters_weekly_{y}.parquet")
    rosters = rosters[rosters.game_type.eq("REG") & rosters.week.between(1, 17)]
    reserve = rosters[rosters.status.eq("RES") & rosters.gsis_id.notna()]
    out = injuries[injuries.report_status.isin(OUT)]
    absent = set(zip(out.gsis_id, out.week)) | set(zip(reserve.gsis_id, reserve.week))
    absent = pd.DataFrame(sorted(absent - played), columns=["pid", "week"])
    part = injuries.report_primary_injury.fillna("")
    d = pd.DataFrame(
        {
            "missed1": absent.groupby("pid").size(),
            "ended": absent[absent.week >= 16].groupby("pid").size().clip(upper=1),
            "listed1": injuries.groupby("gsis_id").week.nunique(),
            "soft1": injuries[part.str.contains(SOFT)].groupby("gsis_id").week.nunique(),
            "major1": injuries[part.str.contains(MAJOR)].groupby("gsis_id").week.nunique(),
            "head1": injuries[part.str.contains("Concussion|Head")]
            .groupby("gsis_id")
            .week.nunique(),
        }
    )
    rate = stats.groupby("player_id").points.mean()
    d = d.reindex(d.index.union(rate.index))
    d["full_rate"] = rate
    if y >= 2012:
        snaps = pd.read_parquet(root / f"snap_counts_{y}.parquet")
        snaps = snaps[snaps.game_type.eq("REG") & snaps.week.between(1, 17)]
        ids = rosters.dropna(subset=["pfr_id", "gsis_id"]).drop_duplicates("pfr_id")
        snaps = snaps.assign(pid=snaps.pfr_player_id.map(ids.set_index("pfr_id").gsis_id))
        usual = snaps.groupby("pid").offense_pct.transform("median")
        # A game far below the usual share is an early exit or a limited return.
        short = snaps[(usual >= 0.3) & (snaps.offense_pct < usual / 2) & (snaps.offense_pct > 0)]
        d["short1"] = short.groupby("pid").size()
        cut = set(zip(short.pid, short.week))
        full = stats[[k not in cut for k in zip(stats.player_id, stats.week)]]
        d["full_rate"] = full.groupby("player_id").points.mean().combine_first(rate)
    return d


def opening(root, y):
    """On a reserve list and out of the first game. Lists can close days after the drafts.

    Rosters before 2016 carry each player's final status all year, so they say nothing here.
    """
    if y < CLEAN:
        return set()
    r = pd.read_parquet(root / f"rosters_weekly_{y}.parquet")
    r = r[r.week.eq(1) & r.gsis_id.notna()]
    stats = pd.read_parquet(root / f"player_stats_{y}.parquet", columns=["player_id", "week"])
    listed = r.loc[r.status.isin(["RES", "PUP", "SUS", "RSR", "RSN"]), "gsis_id"]
    return set(listed) - set(stats[stats.week == 1].player_id)


def add_health(panel, root, profile):
    years = sorted(panel.year.unique())
    health = {y: season_health(root, y, profile) for y in range(years[0] - 1, years[-1])}
    parts = []
    for y, g in panel.groupby("year"):
        last = health[y - 1].reindex(g.pid)
        before = health.get(y - 2, pd.DataFrame(columns=["missed1"])).missed1.reindex(g.pid)
        g = g.assign(**{c: last[c].to_numpy(float) for c in last if c in SHARED})
        g["missed2"] = before.to_numpy(float)
        g["full_rate"] = g.full_rate.fillna(g.rate)
        g["reserve_now"] = g.pid.isin(opening(root, y)).astype(float)
        parts.append(g)
    d = pd.concat(parts, ignore_index=True)
    columns = [*SHARED, "reserve_now"]
    d[columns] = d[columns].fillna(0.0)
    return d


def trees(panel, y, columns):
    """The same two forecasts from boosted trees, which can use interactions."""
    train, test = panel[panel.year < y], panel[panel.year == y].copy()
    coded = [f.assign(kind=f.position.map(fd.SKILL.index)) for f in (train, test)]
    x, z = (f[["kind", *columns]].to_numpy(float) for f in coded)

    def fit(rows, target):
        model = HistGradientBoostingRegressor(
            max_iter=150, learning_rate=0.04, max_leaf_nodes=8, min_samples_leaf=40, random_state=0
        )
        return np.maximum(0, model.fit(x[rows], target).predict(z))

    some = (train.weeks > 0).to_numpy()
    test["mean"] = fit(some, train.ppg[some])
    test["prob"] = fit(np.ones(len(train), bool), train.weeks / 17).clip(max=1)
    return test


def forecasts(panel, years):
    """Every feature set's forecasts, each season trained only on earlier ones."""
    sets = {"base": [], **GROUPS, "history": SHARED, "all": [*SHARED, "reserve_now"]}
    out = []
    for y in years:
        for name, extra in sets.items():
            columns = [*pt.FEATURES, *extra]
            with patch.object(pt, "FEATURES", columns):
                out.append(pt.forecast(panel, y).assign(model=name))
        for name, extra in (("trees", []), ("trees_history", SHARED)):
            out.append(trees(panel, y, [*pt.FEATURES, *extra]).assign(model=name))
    return pd.concat(out, ignore_index=True)


def explained(d, late=("opening", "all")):
    """Share of the base model's remaining squared error that each model removes, by season."""
    d = d[d.price < DRAFTED].copy()
    d["errors_weeks"] = (d.weeks.clip(upper=17) / 17 - d.prob) ** 2
    d["errors_ppg"] = (d.ppg - d["mean"]) ** 2
    d["errors_points"] = (d.points - 17 * d["mean"] * d.prob) ** 2
    rows = []
    for target in ("weeks", "ppg", "points"):
        sums = d.groupby(["profile", "year", "model"])["errors_" + target].sum().unstack()
        gain = (1 - sums.div(sums.base, axis=0)).groupby("year").mean()
        for name in gain.columns.drop("base"):
            # The Week 1 list needs two clean seasons to learn from.
            v = gain[name][gain.index >= CLEAN + 2] if name in late else gain[name]
            half = student.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
            rows.append(
                dict(
                    target=target,
                    model=name,
                    explained=v.mean(),
                    low=v.mean() - half,
                    high=v.mean() + half,
                    up=int((v > 0).sum()),
                    seasons=len(v),
                )
            )
    return pd.DataFrame(rows)


def oracle(frame, known):
    """Forecasts that know the weeks played or the scoring rate. A yardstick, not a policy."""
    rate = frame.ppg.fillna(frame.player_ppg) if known == "rate" else frame.player_ppg
    prob = frame.weeks.clip(upper=17) / 17 if known == "weeks" else frame.prob
    return dict(zip(frame.pid, zip(rate, prob)))


def ceiling(job):
    """Two-pick and nearby-player drafts under each kind of perfect knowledge."""
    out = []
    for known in ("weeks", "rate"):
        with patch.object(ds, "hindsight", lambda frame, share, k=known: oracle(frame, k)):
            rows = lr.simulate(job)
        out += [{**r, "policy": r["policy"].replace("@1.0", "+" + known)} for r in rows]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("forecast")
    c = sub.add_parser("ceiling")
    for p, keys in ((f, ("ffc", "root", "output")), (c, ("ffc", "root", "weekly", "output"))):
        for key in keys:
            p.add_argument(key, type=Path)
    a = parser.parse_args()
    years = list(range(lr.SCORED, lr.LAST + 1))
    if a.command == "forecast":
        pools = {y: lr.pool_for(a.ffc, a.root, y)[0] for y in range(lr.FIRST, lr.LAST + 1)}
        parts = []
        for profile in fd.dr.lr.FORMATS:
            panel = add_health(lr.panel_for(pools, a.root, profile), a.root, profile)
            parts.append(forecasts(panel, years).assign(profile=profile))
        explained(pd.concat(parts)).to_csv(a.output, index=False, float_format="%.5f", mode="x")
        return
    jobs, _, _ = lr.build(a.ffc, a.root, a.weekly, years, [0], ("adp", "pair@1.0", "local@1.0"))
    with ProcessPoolExecutor(4) as executor:
        rows = [r for batch in executor.map(ceiling, jobs) for r in batch]
    d = pd.DataFrame(rows).drop_duplicates(["market", *ds.KEYS, "policy"])
    d.to_csv(a.output, index=False, float_format="%.6f", mode="x")


if __name__ == "__main__":
    main()
