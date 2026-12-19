"""Fit prior-year injury residuals and compare on identical player-weeks."""
import argparse
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import audit_weekly_projections as audit
from streamer.config import get_config
from streamer.roster import injury_roles as roles

FEATURES = roles.FEATURES
VARIANTS = {"current": None, "position": (), "roles": FEATURES,
            **{"no_" + col: tuple(k for k in FEATURES if k != col) for col in FEATURES}}


def build(folder):
    rows = []
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        weekly = pickle.loads((folder / f"{profile}-weekly.pkl").read_bytes())
        for year in audit.YEARS:
            games = audit.calendar(cfg.raw_dir, year)
            stats = roles.history(cfg, year, games)
            f = audit.forecasts(cfg, weekly, year)
            d = roles.cases(f, stats, games)
            obs = audit.observations(cfg, year, games)
            old = audit.features(f, obs, games)
            old = old[old.injury & old.position.isin(roles.POSITIONS)]
            joined = d.merge(old[roles.KEY + ["score"]], on=roles.KEY, how="outer", indicator=True, validate="1:1")
            if not joined._merge.eq("both").all():
                raise ValueError(f"Injury cohort mismatch {profile} {year}: {joined._merge.value_counts()}")
            rows.append(joined.assign(year=year, profile=profile))
    return pd.concat(rows, ignore_index=True)[["profile", "year", "week", "position", "forecast", "score", *FEATURES]]


def fit(train, cols):
    err = train.score - train.forecast
    center = err.sum() / (len(train) + 50)
    x = train[list(cols)]
    mean = x.mean().fillna(0)
    scale = x.std(ddof=0).replace(0, 1).fillna(1)
    z = ((x.fillna(mean) - mean) / scale).to_numpy()
    beta = np.linalg.solve(z.T @ z + 100 * np.eye(len(cols)), z.T @ (err - center).to_numpy())
    return {"intercept": float(center), "features": {k: [float(mean[k]), float(scale[k]), float(b)]
                                                      for k, b in zip(cols, beta)}}


def metrics(a, pred):
    e = a.score - pred
    return dict(n=len(a), bias=e.mean(), mae=e.abs().mean(), rmse=np.sqrt(e.pow(2).mean()))


def evaluate(frame):
    models, records = {}, []
    for (profile, pos), d in frame.dropna(subset=["score"]).groupby(["profile", "position"]):
        if set(d.year) != set(audit.YEARS):
            raise ValueError("Incomplete season coverage")
        models.setdefault(profile, {})[pos] = fit(d[d.year < 2026], FEATURES)
        for name, cols in VARIANTS.items():
            folds = []
            for year in range(2023, 2027):
                test = d[d.year == year].copy()
                test["pred"] = (test.forecast if cols is None else
                                roles.predict(test, fit(d[d.year < year], cols)))
                folds.append(test)
            for label, test in zip([2023, 2024, 2025, 2026, "pooled"], folds + [pd.concat(folds[:3])]):
                records.append(dict(profile=profile, position=pos, variant=name, year=label,
                                    **metrics(test, test.pred)))
    return models, pd.DataFrame(records)


def tables(scores):
    print("|League|Pos|Year|N|Current MAE|Position MAE|Roles MAE|Current RMSE|Position RMSE|Roles RMSE|Current bias|Roles bias|")
    print("|---|---|---|---:|" + "---:|" * 8)
    for (profile, pos, year), rows in scores.groupby(["profile","position","year"], sort=False):
        a = rows.set_index("variant")
        cells = [a.loc[k, metric] for metric in ("mae","rmse") for k in ("current","position","roles")]
        cells += [a.loc[k,"bias"] for k in ("current","roles")]
        print(f"|{profile}|{pos}|{year}|{a.n.iloc[0]}|" + "|".join(f"{c:.3f}" for c in cells) + "|")
    print("\n|League|Pos|" + "|".join(FEATURES) + "|")
    print("|---|---|" + "---:|" * len(FEATURES))
    for (profile, pos), rows in scores[scores.year == "pooled"].groupby(["profile","position"]):
        m = rows.set_index("variant").mae
        print(f"|{profile}|{pos}|" + "|".join(f"{m['no_'+k]-m.roles:+.3f}" for k in FEATURES) + "|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    frame = build(args.source).round(8) if args.source.is_dir() else pd.read_csv(args.source)
    models, scores = evaluate(frame)
    tables(scores)
    if args.save:
        frame.to_csv(args.save / "injury_cases.csv", index=False)
        scores.to_csv(args.save / "injury_scores.csv", index=False, float_format="%.7f")
        (args.save / "injury_roles.json").write_text(json.dumps(models, indent=2, sort_keys=True) + "\n")
