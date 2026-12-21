"""Grade frozen selections. Export only aggregate forecast and disagreement diagnostics."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from trace_draft_errors import RULES, TURN, WIDTHS

ROOT = Path(__file__).resolve().parents[1] / "reports"
KEY = ["profile", "year", "pid"]
PAIR = [*KEY, "base"]
PHASES = ["1-5", "6-10", "11+"]
FIELDS = [
    "price",
    "projected",
    "points",
    "bias",
    "mae",
    "squared",
    "week_cost",
    "rate_cost",
    "forecast_weeks",
    "over16",
    "weeks",
    "forecast_rate",
    "ppg",
    "short",
    "elite",
    "rookie",
    "adjusted",
    "free",
    "no_history",
]


def scores(errors):
    d = errors[errors.method == "player"].copy()
    if (
        d.duplicated(KEY).any()
        or d[["points", "projected", "weeks", "prob", "mean", "price"]].isna().any().any()
    ):
        raise ValueError("Missing or duplicate forecast")
    if not (d.prob.between(0, 1) & d.weeks.between(0, 17)).all():
        raise ValueError("Invalid availability")
    d["forecast_rate"] = d["mean"]
    d["forecast_weeks"] = 17 * d.prob
    d["over16"] = d.forecast_weeks.gt(16)
    d["bias"] = d.projected - d.points
    d["mae"] = d.bias.abs()
    d["squared"] = d.bias**2
    d["week_cost"] = (d.forecast_weeks - d.weeks) * d.forecast_rate
    d["rate_cost"] = d.forecast_rate * d.weeks - d.points
    np.testing.assert_allclose(d.week_cost + d.rate_cost, d.bias, atol=1e-9)
    d["short"] = d.weeks.le(8)
    d["no_history"] = d.games.eq(0)
    cohort = ["profile", "year", "position"]
    rank = d.groupby(cohort).points.rank(ascending=False)
    d["elite"] = rank.le(d.position.map(dict(QB=6, RB=12, WR=12, TE=6)))
    d["band"] = np.ceil(d.price / 24).astype(int)
    d["adjusted"] = d.bias - d.groupby(cohort + ["band"]).bias.transform("mean")
    d["unit"] = d.year.astype(str) + "/" + d.pid
    return d


def reconcile(grades, picks, choices):
    archived = pd.read_csv(ROOT / "player_title/forecasts.csv")
    ref = archived[
        (archived.method == "player") & (archived.position != "all") & (archived.year != "all")
    ].copy()
    ref["year"] = ref.year.astype(int)
    keys = ["profile", "year", "position"]
    actual = grades.groupby(keys).agg(
        players=("pid", "size"),
        played=("ppg", "count"),
        ppg_mae=("rate_error", "mean"),
        weeks_mae=("week_error", "mean"),
        points_mae=("mae", "mean"),
    )
    pd.testing.assert_frame_equal(
        actual, ref.set_index(keys)[actual.columns].sort_index(), atol=1e-6, rtol=0
    )
    check_boards(picks, choices)
    original = pd.read_csv(ROOT / "draft_rankings/seats.csv")
    scenario = TURN[:-1] + ["policy"]
    count = picks.groupby(scenario).size()
    expected = original.rename(columns={"season": "year"}).set_index(scenario).sort_index()
    pd.testing.assert_index_equal(count.index, expected.index)
    if not count.eq(count.index.get_level_values("profile").map({"espn": 14, "yahoo": 13})).all():
        raise ValueError("Incorrect number of turns")
    ref = pd.read_csv(ROOT / "draft_rankings/timing.csv")
    ref = (
        ref[(ref["sample"] == "combined") & (ref.season != "all") & (ref["round"] != "all")]
        .rename(columns={"season": "year"})
        .astype({"year": int, "round": int})
    )
    by = ["profile", "year", "round", "policy"]
    switches = picks[picks.policy != "adp"].copy()
    switches = switches[switches["round"] < switches.profile.map({"espn": 14, "yahoo": 13})]
    actual = switches.assign(switched=switches.pid != switches.base).groupby(by).switched.sum()
    pd.testing.assert_series_equal(
        actual, ref.set_index(by).switches.sort_index(), check_names=False
    )


def check_boards(picks, choices):
    if picks.duplicated(TURN + ["policy"]).any() or choices.duplicated(TURN + ["width"]).any():
        raise ValueError("Duplicate turn")
    base = picks[picks.policy == "adp"].set_index(TURN).pid.sort_index()
    for d, col, keys in [
        (picks, "policy", ("adp", *RULES)),
        (choices, "width", tuple(map(str, WIDTHS))),
    ]:
        if set(d[col]) != set(keys):
            raise ValueError("Missing method")
        for label, rows in d.groupby(col):
            index = rows.set_index(TURN).sort_index()
            pd.testing.assert_index_equal(base.index, index.index)
            if col == "width":
                pd.testing.assert_series_equal(base, index.base, check_names=False)
                if label == "1":
                    pd.testing.assert_series_equal(base, index.pid)


def attach(turns, grades):
    d = turns.merge(
        grades[KEY + ["unit", "position", "band", *FIELDS]], on=KEY, how="left", validate="m:1"
    )
    base = grades[KEY + ["position", *FIELDS]].rename(
        columns={"pid": "base", **{c: "base_" + c for c in ["position", *FIELDS]}}
    )
    d = d.merge(base, on=["profile", "year", "base"], how="left", validate="m:1")
    if d[["points", "base_points"]].isna().any().any():
        raise ValueError("Unmatched pick")
    d["phase"] = pd.cut(d["round"], [0, 5, 10, 99], labels=PHASES).astype(str)
    d["switch"] = d.pid != d.base
    d["edge"] = d.projected - d.base_projected
    d["realized"] = d.points - d.base_points
    d["optimism"] = d.edge - d.realized
    d["reach"] = d.price - d.base_price
    return d


def groups(d, columns):
    yield "overall", "all", d
    for col in columns:
        for label, g in d.groupby(col, observed=True):
            yield col, str(label), g


def summarize_players(d, by, columns):
    rows = []
    for label, g in d.groupby(by):
        for split, level, t in groups(g, columns):
            row = dict(
                method=label, split=split, level=level, n=len(t), player_seasons=t.unit.nunique()
            )
            row.update(t[FIELDS].mean().to_dict())
            row["rmse"] = np.sqrt(row.pop("squared"))
            for c in (
                "switch",
                "edge",
                "realized",
                "optimism",
                "reach",
                "pool_bias",
                "excess",
                "adjusted_excess",
            ):
                if c in t:
                    row[c] = t[c].mean()
            if "base_position" in t:
                row["same_position"] = t.position.eq(t.base_position).mean()
            rows.append(row)
    return pd.DataFrame(rows)


def pool_costs(choices, grades):
    # Each pool gets one vote, independent of its size.
    members = choices[["profile", "year", "pool"]].explode("pool").rename(columns={"pool": "pid"})
    lookup = grades.set_index(KEY)[["bias", "adjusted"]]
    costs = lookup.reindex(pd.MultiIndex.from_frame(members))
    if costs.isna().any().any():
        raise ValueError("Unmatched candidate")
    costs.index = members.index
    means = costs.groupby(level=0).mean()
    choices["pool_bias"] = means.bias
    choices["excess"] = choices.bias - means.bias
    choices["adjusted_excess"] = choices.adjusted - means.adjusted
    return choices


def disagreements(choices):
    full = choices[choices.width == "all"]
    if not full.position.eq(full.base_position).all() or (full.edge < -1e-8).any():
        raise ValueError("Invalid same-position comparison")
    d = full[full.edge > 0].copy()
    d["advantage"] = pd.cut(d.edge, [0, 10, 25, np.inf], labels=["0-10", "10-25", "25+"])
    d["distance"] = pd.cut(
        d.reach, [-np.inf, 6, 12, 24, np.inf], labels=["<=6", "6-12", "12-24", "24+"]
    )
    d["rookies"] = np.select(
        [d.rookie & d.base_rookie, d.rookie, d.base_rookie],
        ["both", "forecast", "adp"],
        default="neither",
    )
    d["week_gap"] = d.week_cost - d.base_week_cost
    d["rate_gap"] = d.rate_cost - d.base_rate_cost
    d["win"] = d.realized.gt(0)
    d["tie"] = d.realized.eq(0)
    return d


def pair_reports(d):
    rows = []
    for split, label, g in groups(
        d,
        [
            "phase",
            "year",
            "profile",
            "position",
            "rookies",
            "advantage",
            "distance",
            "over16",
            "no_history",
            "free",
        ],
    ):
        # Filter before deduplicating. The same pair can arise in two phases.
        unique = g.drop_duplicates(PAIR)
        for sample, t in [("turn", g), ("pair", unique)]:
            cols = [
                "edge",
                "realized",
                "win",
                "tie",
                "optimism",
                "reach",
                *FIELDS,
                *["base_" + c for c in FIELDS],
            ]
            row = dict(
                split=split,
                level=label,
                sample=sample,
                n=len(t),
                pairs=len(unique),
                selected=t.unit.nunique(),
            )
            row.update(t[cols].mean().to_dict())
            for k in ("", "base_"):
                row[k + "rmse"] = np.sqrt(row.pop(k + "squared"))
            row["week_gap"] = row["week_cost"] - row["base_week_cost"]
            row["rate_gap"] = row["rate_cost"] - row["base_rate_cost"]
            rows.append(row)
    return pd.DataFrame(rows)


def sensitivity(d):
    rows = []
    for phase, sub in [("all", d), *d.groupby("phase")]:
        g = sub.drop_duplicates(PAIR)
        for year in sorted(g.year.unique()):
            t = g[g.year != year]
            rows.append(
                dict(
                    phase=phase,
                    omit=str(year),
                    n=len(t),
                    realized=t.realized.mean(),
                    optimism=t.optimism.mean(),
                )
            )
        # Remove a player from both sides, including repeated seasons and both formats.
        influence = (
            pd.concat(
                [
                    g.groupby(c)[["realized", "optimism"]].agg(["size", "sum"])
                    for c in ("pid", "base")
                ]
            )
            .groupby(level=0)
            .sum()
        )
        n = len(g) - influence[("realized", "size")]
        effect = (g.realized.sum() - influence[("realized", "sum")]) / n.replace(0, np.nan)
        if not effect.notna().any():
            continue
        for label, key in [("min", effect.idxmin()), ("max", effect.idxmax())]:
            rows.append(
                dict(
                    phase=phase,
                    omit="single_player_" + label,
                    n=n[key],
                    realized=effect[key],
                    optimism=(g.optimism.sum() - influence.loc[key, ("optimism", "sum")]) / n[key],
                )
            )
    return pd.DataFrame(rows)


def concentration(d):
    """Sensitivity to prolific picks appearing across many pairs or both profiles."""
    rows = []
    for split, label, g in groups(d, ["phase", "position", "year"]):
        u = g.drop_duplicates(PAIR)
        for method, keys in [
            ("pairs", PAIR),
            ("pair_across_formats", ["year", "pid", "base"]),
            ("selected_in_format", KEY),
            ("selected_across_formats", ["year", "pid"]),
            ("adp_across_formats", ["year", "base"]),
        ]:
            by = u.groupby(keys)
            averages = by[["edge", "realized", "optimism", "week_gap", "rate_gap"]].mean()
            rows.append(
                dict(
                    split=split,
                    level=label,
                    weighting=method,
                    groups=len(averages),
                    largest=by.size().max(),
                    **averages.mean().to_dict(),
                )
            )
    return pd.DataFrame(rows)


def report(folder, output):
    errors, picks, choices = [
        pd.read_parquet(folder / f"{key}.parquet") for key in ("grades", "picks", "choices")
    ]
    grades = scores(errors)
    reconcile(grades, picks, choices)
    paths = attach(picks, grades)
    search = pool_costs(attach(choices, grades), grades)
    pairs = disagreements(search)
    phase_year = pd.concat(
        [
            pair_reports(g).query("sample == 'pair' and split == 'year'").assign(phase=p)
            for p, g in pairs.groupby("phase")
        ]
    )
    splits = ["profile", "year", "position", "rookie", "no_history", "free", "band"]
    tables = dict(
        market=summarize_players(grades, "method", splits),
        paths=summarize_players(paths, "policy", splits + ["phase", "round"]),
        search=summarize_players(search, "width", splits + ["phase"]),
        pairs=pair_reports(pairs),
        phase_year=phase_year,
        sensitivity=sensitivity(pairs),
        concentration=concentration(pairs),
    )
    output.mkdir()
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report(args.folder, args.output)
