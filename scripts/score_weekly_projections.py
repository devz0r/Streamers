"""Score the anonymous weekly projection panel, with strictly forward bias checks."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

GROUPS = ("all", "breakout", "rise", "fall", "injury", "early_rise", "late_rise", "late")
BAND = ["year", "position", "band"]


def panel(d):
    return d[["profile", "year", "week", "position", "forecast", "score", "source", "offense_snaps",
              *GROUPS[1:]]].round({"score": 6, "forecast": 6})


def select(d, group):
    return pd.Series(True, index=d.index) if group == "all" else d[group]


def evaluate(d, group):
    """Control residuals use the same year's other cases only for description."""
    mask = select(d, group)
    controls = d[~mask].groupby(BAND).error.agg(["mean", "size"])
    g = d[mask].join(controls, on=BAND)
    g["gap"] = (g.error - g["mean"]).where(g["size"] >= 10)
    return g


def forward(g, year):
    prior = g[g.year < year]
    if year not in (2023, 2024, 2025) or prior.empty:
        return None
    return prior.error.sum() / (len(prior) + 50)


def summary(g):
    return dict(n=len(g), forecast=g.forecast.mean(), actual=g.score.mean(), bias=g.error.mean(),
                mae=g.error.abs().mean(), rmse=np.sqrt(g.error.pow(2).mean()),
                matched=g.gap.count(), gap=g.gap.mean())


def validate(d):
    expected = {(p, y, w) for p in ("espn", "yahoo") for y in range(2022, 2027)
                for w in (range(3, 15) if y == 2026 else range(1, 18))}
    if set(d[["profile", "year", "week"]].itertuples(index=False, name=None)) != expected:
        raise ValueError("Incomplete league or week coverage")
    if (not d.position.isin(["QB", "RB", "WR", "TE"]).all()
            or (d.forecast < np.where(d.position == "QB", 12, 5)).any()
            or not d.late.eq(d.week >= 13).all() or (d.rise & d.fall).any()
            or not np.isfinite(d.score.dropna()).all()):
        raise ValueError("Invalid weekly cohort")


def score(d):
    validate(d)
    if (not d.source.isin(["unknown", "snap_zero", "stats", "inactive"]).all()
            or not d.score.isna().eq(d.source == "unknown").all()
            or (d.loc[d.source.isin(["snap_zero", "inactive"]), "score"] != 0).any()
            or not np.isfinite(d.forecast).all()
            or not d.late_rise.eq(d.rise & d.late).all()
            or not d.early_rise.eq(d.rise & ~d.late).all()):
        raise ValueError("Invalid panel")
    d = d.assign(error=d.score - d.forecast, band=d.forecast // 2)
    rows, tests = [], []
    for profile, data in d.groupby("profile"):
        for scope in ("main", "offense", "zero_sensitivity"):
            x = data.dropna(subset=["score"])
            if scope == "offense":
                x = x[x.offense_snaps > 0]
            if scope == "zero_sensitivity":
                x = data.assign(score=data.score.fillna(0), error=data.score.fillna(0)-data.forecast)
            for pos in ("all", "QB", "RB", "WR", "TE") if scope == "main" else ("all",):
                subset = x if pos == "all" else x[x.position == pos]
                for group in GROUPS:
                    g = evaluate(subset, group)
                    keys = dict(profile=profile, scope=scope, position=pos, group=group)
                    hist = g[g.year < 2026]
                    for year in [2022, 2023, 2024, 2025, 2026, "history"]:
                        a = hist if year == "history" else g[g.year == year]
                        rows.append(dict(**keys, period=year, **summary(a)))
                    if pos != "all" or scope != "main":
                        continue
                    folds = []
                    for year in (2023, 2024, 2025):
                        offset = forward(hist, year)
                        a = hist[hist.year == year].copy()
                        if offset is None or a.empty:
                            continue
                        a["adjusted"] = a.score - (a.forecast + offset).clip(lower=0)
                        folds.append(a)
                        tests.append(comparison(profile, group, year, a, offset))
                    if folds:
                        tests.append(comparison(profile, group, "pooled", pd.concat(folds), np.nan))
    return pd.DataFrame(rows), pd.DataFrame(tests)


def comparison(profile, group, period, a, offset):
    return dict(profile=profile, group=group, period=period, offset=offset, n=len(a),
                mae=a.error.abs().mean(), adjusted_mae=a.adjusted.abs().mean(),
                rmse=np.sqrt(a.error.pow(2).mean()), adjusted_rmse=np.sqrt(a.adjusted.pow(2).mean()))


def display(n):
    return "N/A" if pd.isna(n) else f"{n:+.2f}"


def transfer(d):
    """Post-audit sensitivity only. Freeze the offset on replay seasons."""
    rows = []
    for profile, data in d.dropna(subset=["score"]).groupby("profile"):
        for group in ("breakout", "injury"):
            a = data[data[group]].copy()
            a["error"] = a.score - a.forecast
            train = a[a.year < 2026]
            live = a[a.year == 2026].copy()
            offset = train.error.sum() / (len(train) + 50)
            live["adjusted"] = live.score - (live.forecast + offset).clip(lower=0)
            rows.append(comparison(profile, group, 2026, live, offset))
    return pd.DataFrame(rows)


def tables(d, scores, tests):
    print("|Profile|Year|Stat lines|Snap zero|Inactive|Unknown|")
    print("|---|---|---:|---:|---:|---:|")
    for (profile, year), a in d.groupby(["profile", "year"]):
        counts = a.source.value_counts()
        print(f"|{profile}|{year}|" + "|".join(str(counts.get(k, 0)) for k in
              ["stats", "snap_zero", "inactive", "unknown"]) + "|")
    main = scores[(scores.scope == "main") & (scores.position == "all")]
    print("\n|Profile|Group|History N|Bias|MAE|RMSE|Matched N|Gap|Offense bias|2026 N|Bias|MAE|RMSE|Gap|")
    print("|---|---|" + "---:|"*12)
    for (profile, group), a in main.groupby(["profile", "group"], sort=False):
        h = a[a.period == "history"].iloc[0]
        live = a[a.period == 2026].iloc[0]
        active = scores[(scores.scope == "offense") & (scores.profile == profile)
                        & (scores.group == group) & (scores.period == "history")].iloc[0]
        print(f"|{profile}|{group}|{h.n}|{h.bias:+.2f}|{h.mae:.2f}|{h.rmse:.2f}|{h.matched}|"
              f"{display(h.gap)}|{display(active.bias)}|{live.n}|{live.bias:+.2f}|{live.mae:.2f}|"
              f"{live.rmse:.2f}|{display(live.gap)}|")
    print("\n|Profile|Group|2022|2023|2024|2025|Repeated gap|")
    print("|---|---|---|---|---|---|---|")
    for (profile, group), a in main.groupby(["profile", "group"], sort=False):
        if group == "all":
            continue
        h = a[a.period == "history"].iloc[0]
        y = a[a.period.isin(range(2022, 2026))]
        repeated = abs(h.gap) >= 1 and ((y.matched >= 20) & (y.gap * h.gap > 0)).sum() >= 3
        cells = [f"{r.matched} / {display(r.gap)}" + ("*" if r.matched < 20 else "") for r in y.itertuples()]
        print(f"|{profile}|{group}|" + "|".join(cells) + f"|{'yes' if repeated else 'no'}|")
    print("\n|Profile|Group|N|MAE raw / offset|Δ|RMSE raw / offset|Δ|2023 ΔMAE|2024 ΔMAE|2025 ΔMAE|")
    print("|---|---|---:|---|---:|---|---:|---:|---:|---:|")
    for (profile, group), a in tests.groupby(["profile", "group"], sort=False):
        h = a[a.period == "pooled"].iloc[0]
        cells = [display(r.adjusted_mae-r.mae) for r in a[a.period != "pooled"].itertuples()]
        print(f"|{profile}|{group}|{h.n}|{h.mae:.3f} / {h.adjusted_mae:.3f}|{h.adjusted_mae-h.mae:+.3f}|"
              f"{h.rmse:.3f} / {h.adjusted_rmse:.3f}|{h.adjusted_rmse-h.rmse:+.3f}|" + "|".join(cells) + "|")


    print("\n|Profile|Injury position|History N|Bias|2026 N|Bias|")
    print("|---|---|---:|---:|---:|---:|")
    injuries = scores[(scores.scope == "main") & (scores.group == "injury") & (scores.position != "all")]
    for (profile, position), a in injuries.groupby(["profile", "position"]):
        h = a[a.period == "history"].iloc[0]
        live = a[a.period == 2026].iloc[0]
        print(f"|{profile}|{position}|{h.n}|{display(h.bias)}|{live.n}|{display(live.bias)}|")


    print("\n#### Exploratory transfer to 2026 live forecasts\n")
    print("|Profile|Group|N|Historical offset|Live MAE|Adjusted MAE|Live RMSE|Adjusted RMSE|")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for r in transfer(d).itertuples():
        print(f"|{r.profile}|{r.group}|{r.n}|{r.offset:+.3f}|{r.mae:.3f}|{r.adjusted_mae:.3f}|"
              f"{r.rmse:.3f}|{r.adjusted_rmse:.3f}|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    d = panel(pd.read_parquet(args.input) if args.input.suffix == ".parquet" else pd.read_csv(args.input))
    scores, tests = score(d)
    tables(d, scores, tests)
    if args.save:
        d.to_csv(args.save / "weekly_audit.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        scores.to_csv(args.save / "weekly_errors.csv", index=False, float_format="%.6f")
        tests.to_csv(args.save / "weekly_offsets.csv", index=False, float_format="%.6f")
