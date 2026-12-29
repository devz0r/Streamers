"""Do last year's luck, trends, roles and teammates improve preseason points per game?

Offline research only. Writes the share of the player model's remaining squared error that each
group of signals removes on seasons it did not train on.
"""

import argparse
from pathlib import Path
from unittest.mock import patch

import injury_forecast as inj
import long_replay as lr
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from streamer.teams import normalize_team

pt, fd = lr.pt, lr.fd
GROUPS = {
    "luck": ["expected", "luck", "touchdown_luck"],
    "trend": ["late_change", "rate_before", "year_change"],
    "role": ["moved", "own_share", "vacated"],
    "teammates": ["mate_price", "mates", "passer_price"],
    "youth": ["rookie_price", "second_year", "third_year"],
}
ALL = [c for g in GROUPS.values() for c in g]
LISTED = 181


def season_lines(root, y, profile):
    """Per player: scoring rate, expected rate, touchdown luck and late-season rate."""
    s = pd.read_parquet(root / f"player_stats_{y}.parquet")
    s = s[(s.season == y) & s.season_type.eq("REG") & s.week.between(1, 17)].copy()
    bonus = 2 if profile == "yahoo" else 0
    s["points"] = s.fantasy_points_ppr + bonus * s.passing_tds
    s["chances"] = s.targets.fillna(0) + s.carries.fillna(0)
    s["team"] = s.team.map(normalize_team)
    x = pd.read_parquet(root / f"ff_opportunity_{y}.parquet")
    x = x.assign(week=x.week.astype(int))[
        ["player_id", "week", "total_fantasy_points_diff", "total_touchdown_diff"]
    ].drop_duplicates(["player_id", "week"])
    s = s.merge(x, on=["player_id", "week"], how="left")
    g = s.groupby("player_id")
    late = s[s.week >= 10].groupby("player_id").points.agg(["mean", "size"])
    d = pd.DataFrame(
        dict(
            now=g.points.mean(),
            luck=g.total_fantasy_points_diff.mean(),
            touchdown_luck=g.total_touchdown_diff.mean(),
            late=late["mean"].where(late["size"] >= 3),
            chances=g.chances.sum(),
            club=s.sort_values("week").groupby("player_id").team.last(),
        )
    )
    return d, s.groupby(["team", "player_id"]).chances.sum()


def opening_teams(root, y):
    r = pd.read_parquet(root / f"rosters_weekly_{y}.parquet")
    r = r[r.week.eq(1) & r.gsis_id.notna()].drop_duplicates("gsis_id").set_index("gsis_id")
    return r.team.map(normalize_team), r.years_exp


def signals(panel, root, profile):
    """Add every group. Uses earlier seasons, Week 1 teams and the prices themselves."""
    years = sorted(panel.year.unique())
    lines = {y: season_lines(root, y, profile) for y in range(years[0] - 2, years[-1])}
    parts = []
    for y, g in panel.groupby("year"):
        last, work = lines[y - 1]
        before = lines[y - 2][0]
        teams, seasons = opening_teams(root, y)
        g = g.set_index("pid").copy()
        old = last.reindex(g.index)
        g["club"] = teams.reindex(g.index).fillna(old.club)
        g["luck"], g["touchdown_luck"] = old.luck.fillna(0), old.touchdown_luck.fillna(0)
        g["expected"] = g.rate - g.luck
        g["late_change"] = (old.late - old.now).fillna(0)
        g["rate_before"] = before.now.reindex(g.index).fillna(g.rate)
        g["year_change"] = g.rate - g.rate_before
        g["moved"] = (old.club.notna() & (old.club != g.club)).astype(float)
        total = work.groupby("team").sum()
        here = work.reset_index()
        gone = here[here.player_id.map(teams) != here.team].groupby("team").chances.sum()
        g["vacated"] = g.club.map(gone.div(total).fillna(0)).fillna(0)
        g["own_share"] = (old.chances / old.club.map(total)).fillna(0)
        g = mates(g)
        exp = seasons.reindex(g.index)
        g["rookie_price"] = g.rookie * g.log_price
        g["second_year"], g["third_year"] = exp.eq(1).astype(float), exp.eq(2).astype(float)
        parts.append(g.reset_index())
    d = pd.concat(parts, ignore_index=True)
    d[ALL] = d[ALL].astype(float).fillna(0.0)
    return d


def mates(g):
    """Prices of same-position teammates and of the team's passer."""
    far = np.log1p(200)
    listed = g[g.price < LISTED]
    groups = {k: v.log_price for k, v in listed.groupby(["club", "position"])}
    best, count, passer = [], [], []
    for pid, club, pos in zip(g.index, g.club, g.position):
        others = groups.get((club, pos), pd.Series(dtype=float)).drop(pid, errors="ignore")
        best.append(others.min() if len(others) else far)
        count.append(len(others))
        qb = groups.get((club, "QB"), pd.Series(dtype=float))
        passer.append(qb.min() if len(qb) else far)
    return g.assign(mate_price=best, mates=count, passer_price=passer)


def forecasts(panel, years):
    """Scoring-rate forecasts for each signal set. Availability stays the base model's."""
    sets = {"base": [], **GROUPS, "all": ALL}
    out = []
    for y in years:
        base = pt.forecast(panel, y)
        for name, extra in sets.items():
            with patch.object(pt, "FEATURES", [*pt.FEATURES, *extra]):
                new = pt.forecast(panel, y)
            out.append(base.assign(mean=new["mean"], model=name))
        # The same signals, learned from players the market lists rather than every backup.
        near = panel[(panel.price < LISTED) | (panel.year == y)]
        out.append(base.assign(mean=pt.forecast(near, y)["mean"], model="listed_only"))
        with patch.object(pt, "FEATURES", [*pt.FEATURES, *ALL]):
            out.append(base.assign(mean=pt.forecast(near, y)["mean"], model="listed_all"))
        out.append(base.assign(mean=trees(near, y), model="trees_all"))
    return pd.concat(out, ignore_index=True)


def trees(panel, y):
    columns = [*pt.FEATURES, *ALL]
    train = panel[(panel.year < y) & (panel.weeks > 0)]
    test = panel[panel.year == y]
    x, z = (
        f.assign(kind=f.position.map(fd.SKILL.index))[["kind", *columns]].to_numpy(float)
        for f in (train, test)
    )
    model = HistGradientBoostingRegressor(
        max_iter=150, learning_rate=0.04, max_leaf_nodes=8, min_samples_leaf=40, random_state=0
    )
    return np.maximum(0, model.fit(x, train.ppg).predict(z))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("ffc", "root", "output"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    pools = {y: lr.pool_for(a.ffc, a.root, y)[0] for y in range(lr.FIRST, lr.LAST + 1)}
    parts = []
    for profile in fd.dr.lr.FORMATS:
        panel = signals(lr.panel_for(pools, a.root, profile), a.root, profile)
        parts.append(forecasts(panel, range(lr.SCORED, lr.LAST + 1)).assign(profile=profile))
    d = inj.explained(pd.concat(parts), late=())
    d[d.target != "weeks"].to_csv(a.output, index=False, float_format="%.5f", mode="x")


if __name__ == "__main__":
    main()
