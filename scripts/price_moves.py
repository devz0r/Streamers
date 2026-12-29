"""Do players whose rank rose in August beat their final draft price?

Offline research only. Weekly expert full-PPR rankings (a dated copy kept by dynastyprocess/data)
supply the moves, Fantasy Football Calculator's last averages before kickoff supply the price.
Prints and writes totals only.
"""

import argparse
import re
from pathlib import Path

import long_replay as lr
import numpy as np
import pandas as pd
from scipy.stats import t as student

pt, td, fd = lr.pt, lr.td, lr.fd
# The last list before the first kickoff, then the closest to four and two weeks earlier.
LISTS = {
    2019: ("2019-09-03", "2019-08-06", "2019-08-20"),
    2020: ("2020-09-03", "2020-08-07", "2020-08-13"),
    2021: ("2021-09-03", "2021-08-06", "2021-08-20"),
    2022: ("2022-09-02", "2022-08-05", "2022-08-19"),
    2023: ("2023-09-01", "2023-08-04", "2023-08-18"),
    2024: ("2024-08-30", "2024-08-02", "2024-08-16"),
    2025: ("2025-08-29", "2025-08-01", "2025-08-15"),
    2026: ("2026-09-04", "2026-08-07", "2026-08-21"),
}
SETS = {
    "month": ["month"],
    "fortnight": ["fortnight"],
    "gap": ["gap"],
    "all": ["month", "fortnight", "gap"],
}
DRAFTED, HOLDOUT = 150, 2026


def ranks(folder):
    """Expert average rank by list date, name and position."""
    d = pd.read_parquet(folder / "db_fpecr.parquet")
    d = d[d.fp_page.str.contains("ppr-cheatsheets") & d.ecr_type.eq("ro")]
    d = d[["scrape_date", "player", "pos", "ecr"]].assign(date=d.scrape_date.astype(str).str[:10])
    parts = [d[["date", "player", "pos", "ecr"]]]
    for date in LISTS[2019]:
        f = pd.read_csv(
            folder / f"archives/fantasypros/ppr-cheatsheets-{date.replace('-', '')}.csv"
        )
        f = f[pd.to_numeric(f.Avg, errors="coerce").notna()]
        parts.append(
            pd.DataFrame(
                dict(
                    date=date,
                    player=f["Overall (Team)"].map(short),
                    pos=f.Pos.str.extract(r"([A-Z]+)")[0],
                    ecr=f.Avg.astype(float),
                )
            )
        )
    d = pd.concat(parts, ignore_index=True)
    d["key"] = d.player.map(lambda x: lr.NAMES.get(lr.clean(x), lr.clean(x)))
    return d[d.pos.isin(fd.SKILL)].drop_duplicates(["date", "key", "pos"])


def short(name):
    """The 2019 files repeat the name: 'Saquon BarkleyS. Barkley NYG'."""
    return re.sub(rf"(?<=\S){re.escape(name[0])}\. .*$", "", name)


def moves(experts, year):
    """Final rank and the log rise to it: positive means the player moved up the list."""
    last, month, fortnight = (
        experts[experts.date == d].set_index(["key", "pos"]).ecr for d in LISTS[year]
    )
    out = pd.DataFrame(dict(final=last))
    out["month"] = np.log(month.reindex(out.index) / out.final)
    out["fortnight"] = np.log(fortnight.reindex(out.index) / out.final)
    return out.reset_index()


def names(root, year):
    r = pd.read_parquet(root / f"rosters_weekly_{year}.parquet").dropna(
        subset=["gsis_id", "full_name"]
    )
    key = r.full_name.map(lr.clean)
    r = r.assign(key=key.map(lambda k: lr.NAMES.get(k, k)), pos=r.position.replace({"FB": "RB"}))
    return r.sort_values("week").drop_duplicates("gsis_id")[["key", "pos", "gsis_id"]]


def points(root, year):
    """Regular season points through Week 17, averaged over the two leagues' scoring."""
    a, b = (pt.production(root, year, p) for p in ("espn", "yahoo"))
    return a.assign(points=(a.prior + b.prior) / 2)[["games", "points"]]


def study(ffc, root, experts):
    """Listed players of each scored season: price, expected points from price, moves, result."""
    pools = {y: lr.pool_for(ffc, root, y)[0] for y in range(lr.FIRST, HOLDOUT)}
    past = {
        y: (p, {k: (g, x, 0) for k, g, x in points(root, y).itertuples()}) for y, p in pools.items()
    }
    parts = []
    for y in range(2019, HOLDOUT):
        price = td.estimate(pools[y], past, y, "espn")
        d = pd.DataFrame(
            [(k, pools[y][k][0], pools[y][k][1].mean(), 17 * a * b) for k, (a, b) in price.items()],
            columns=["pid", "position", "adp", "expected"],
        )
        d = d[d.adp <= DRAFTED]
        who = names(root, y).merge(moves(experts, y), on=["key", "pos"])
        d = d.merge(who.drop_duplicates("gsis_id"), left_on="pid", right_on="gsis_id", how="left")
        d["gap"] = np.log(d.adp / d.final)
        d["points"] = points(root, y).points.reindex(d.pid).fillna(0).to_numpy()
        parts.append(d.assign(year=y))
    return pd.concat(parts, ignore_index=True)


def holdout(root, experts):
    """The same table priced by the final expert rank, which also covers 2026."""
    tables = {}
    for y in LISTS:
        d = moves(experts, y).merge(names(root, y), on=["key", "pos"], how="left")
        d = d[d.final <= DRAFTED].rename(columns={"pos": "position", "gsis_id": "pid"})
        d["points"] = points(root, y).points.reindex(d.pid).fillna(0).to_numpy()
        tables[y] = d
    old = pd.concat([v for y, v in tables.items() if y < HOLDOUT])
    parts = []
    for y, d in tables.items():
        rows = (
            old
            if y == HOLDOUT
            else pd.concat([v for z, v in tables.items() if z not in (y, HOLDOUT)])
        )
        near = np.exp(
            -0.5
            * (
                np.subtract.outer(np.log1p(d.final.to_numpy()), np.log1p(rows.final.to_numpy()))
                / 0.35
            )
            ** 2
        ) * np.equal.outer(d.position.to_numpy(), rows.position.to_numpy())
        parts.append(d.assign(year=y, expected=near @ rows.points.to_numpy() / near.sum(1)))
    return pd.concat(parts, ignore_index=True)


def residual(d, columns):
    """Points above expectation and signals, each centred within season and position."""
    d = d.dropna(subset=list({*columns, "month", "fortnight"})).copy()
    group = [d.year, d.position]
    d["error"] = d.points - d.expected
    for c in ("error", *columns):
        d[c] = d[c] - d.groupby(group)[c].transform("mean")
    return d


def slope(d, columns):
    return np.linalg.lstsq(d[columns].to_numpy(), d.error.to_numpy(), rcond=None)[0]


def interval(v):
    half = student.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    return v.mean(), v.mean() - half, v.mean() + half


def grade(d, sets):
    """Per-season slope, and error removed when the slope is learned on the other seasons."""
    rows = []
    for name, columns in sets.items():
        r = residual(d, columns)
        years = sorted(r.year.unique())
        cut = []
        for y in years:
            test, train = r[r.year == y], r[r.year != y]
            guess = test[columns].to_numpy() @ slope(train, columns)
            cut.append(1 - ((test.error - guess) ** 2).sum() / (test.error**2).sum())
        row = dict(signal=name, players=len(r), seasons=len(years))
        row.update(zip(("cut", "cut_low", "cut_high"), interval(np.array(cut))))
        if len(columns) == 1:
            # A tenth lower rank number, such as 50 to 45.
            each = np.array([slope(g, columns)[0] for _, g in r.groupby("year")]) * -np.log(0.9)
            row.update(zip(("points", "points_low", "points_high"), interval(each)))
            row["up"] = int((each > 0).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("ranks", "ffc", "root", "output"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    experts = ranks(a.ranks)
    d = study(a.ffc, a.root, experts)
    print(d.groupby("year").agg(n=("pid", "size"), ranked=("month", "count")).T.to_string())
    out = [grade(d, SETS).assign(sample="price")]
    for label, part in (("price, picks 1-60", d[d.adp <= 60]), ("price, 61-150", d[d.adp > 60])):
        out.append(grade(part, {k: SETS[k] for k in ("month", "gap")}).assign(sample=label))
    e = holdout(a.root, experts)
    short_sets = {k: SETS[k] for k in ("month", "fortnight")}
    out.append(grade(e[e.year < HOLDOUT], short_sets).assign(sample="expert rank"))
    for name, columns in short_sets.items():
        r = residual(e, columns)
        new, old = r[r.year == HOLDOUT], r[r.year < HOLDOUT]
        guess = new[columns].to_numpy() @ slope(old, columns)
        out.append(
            pd.DataFrame(
                dict(
                    signal=[name],
                    sample=["2026 through Week 16"],
                    players=[len(new)],
                    seasons=[1],
                    cut=[1 - ((new.error - guess) ** 2).sum() / (new.error**2).sum()],
                    points=[slope(new, columns)[0] * -np.log(0.9)],
                )
            )
        )
    pd.concat(out, ignore_index=True).to_csv(a.output, index=False, float_format="%.4f", mode="x")


if __name__ == "__main__":
    main()
