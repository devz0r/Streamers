"""Reconcile historical controls, forecast errors, fixed turns and entire drafts."""

import argparse
from pathlib import Path

import grade_rank_draft as old
import numpy as np
import pandas as pd
from market_anchor import MODELS, POLICIES, fd
from title_factors import KEYS, ROOT, expand

ID = ["profile", "season", "pid"]
TURN = [*KEYS, "round"]
SAMPLES = {"primary": [0], "seed1": [1], "seed2": [2], "additional": [1, 2], "combined": [0, 1, 2]}


def forecasts(d):
    out = []
    for model in MODELS:
        error = d[model] - d.points
        g = d.assign(
            model=model,
            absolute=error.abs(),
            signed=error,
            square=error**2,
            week_error=(d[model + "_weeks"] - d.weeks).abs(),
            rate_error=(d[model + "_ppg"] - d.ppg).abs(),
        )
        summary = (
            expand(g, "profile", "season", "position", "phase")
            .groupby(["profile", "season", "position", "phase", "model"], as_index=False)
            .agg(
                n=("pid", "size"),
                played=("ppg", "count"),
                bias=("signed", "mean"),
                mae=("absolute", "mean"),
                mse=("square", "mean"),
                weeks_mae=("week_error", "mean"),
                ppg_mae=("rate_error", "mean"),
            )
        )
        summary["rmse"] = np.sqrt(summary.pop("mse"))
        out.append(summary)
    return pd.concat(out, ignore_index=True)


def verify_inputs(summary):
    ref = pd.read_csv(ROOT / "player_title/forecasts.csv").rename(
        columns={"year": "season", "method": "model", "players": "n", "points_mae": "mae"}
    )
    index = ["profile", "season", "position", "model"]
    current = summary[
        (summary.profile != "all")
        & (summary.phase == "all")
        & summary.model.isin(["price", "player"])
    ].copy()
    current["season"] = current.season.astype(str)
    pd.testing.assert_frame_equal(
        current[ref.columns].set_index(index).sort_index(),
        ref.set_index(index).sort_index(),
        rtol=0,
        atol=1e-6,
    )


def validate_turns(turns, seats):
    if set(turns.policy) != set(POLICIES) or turns.duplicated(TURN + ["policy"]).any():
        raise ValueError("Incomplete or duplicate policies")
    adp = turns[turns.policy == "adp"]
    if not adp.pick.eq(adp.base).all():
        raise ValueError("Invalid ADP decisions")
    count = adp.groupby(KEYS)["round"].agg(["min", "max", "size"])
    pd.testing.assert_index_equal(
        count.index, seats[seats.policy == "adp"].set_index(KEYS).sort_index().index
    )
    if not (
        count["min"].eq(1)
        & count["max"].eq(count["size"])
        & count["size"].eq(count.index.get_level_values("profile").map({"espn": 14, "yahoo": 13}))
    ).all():
        raise ValueError("Missing draft turns")
    for _, g in turns.groupby("policy"):
        pd.testing.assert_series_equal(
            g.set_index(TURN).base.sort_index(), adp.set_index(TURN).base.sort_index()
        )
    pivot = turns.pivot(index=TURN, columns="policy", values="pick")
    if not (pivot.guarded.eq(pivot.adp) | pivot.guarded.eq(pivot.local_anchor)).all():
        raise ValueError("Guard substituted a different challenger")


def join_turns(turns, grades):
    d = turns.copy()
    for key in ["pick", "base"]:
        values = grades.set_index(ID).reindex(
            pd.MultiIndex.from_frame(d[["profile", "season", key]])
        )
        if not np.array_equal(values.position, d.position):
            raise ValueError("Unmapped or cross-position proposal")
        for col in ["adp", "points", *MODELS]:
            d[key + "_" + col] = values[col].to_numpy()
    d["reach"] = d.pick_adp - d.base_adp
    if not d.reach.between(0, d.profile.map({"espn": 10, "yahoo": 14})).all():
        raise ValueError("Outside one round")
    d["switched"] = d.pick != d.base
    d["actual"] = d.pick_points - d.base_points
    d["won"] = d.actual > 0
    d["edge"] = d.pick_anchor - d.base_anchor
    d["bias"] = d.pick_anchor - d.pick_points
    for policy in ["local_equal", "local_player"]:
        model = policy.removeprefix("local_")
        mask = d.policy == policy
        d.loc[mask, "edge"] = d.loc[mask, "pick_" + model] - d.loc[mask, "base_" + model]
        d.loc[mask, "bias"] = d.loc[mask, "pick_" + model] - d.loc[mask, "pick_points"]
    d["mae"] = d.bias.abs()
    d["optimism"] = d.edge - d.actual
    d["player_year"] = d.season.astype(str) + "/" + d.pick
    if (d.loc[d.switched, "edge"] <= 0).any():
        raise ValueError("Non-positive override")
    return d


def decisions(d):
    tables = []
    for sample, rows in [
        ("all", d),
        ("switch", d[d.switched]),
        (
            "distinct",
            d[d.switched].drop_duplicates(["profile", "season", "policy", "pick", "base"]),
        ),
    ]:
        dims = ["profile", "season", "policy"]
        # Distinct pairs can recur at different stages. Report them only across stages.
        if sample != "distinct":
            dims += ["phase", "position"]
        g = expand(rows, *[k for k in dims if k != "policy"])
        table = g.groupby(dims, as_index=False).agg(
            n=("round", "size"),
            selected=("player_year", "nunique"),
            switches=("switched", "sum"),
            reach=("reach", "mean"),
            bias=("bias", "mean"),
            mae=("mae", "mean"),
            predicted_edge=("edge", "mean"),
            actual_edge=("actual", "mean"),
            optimism=("optimism", "mean"),
            wins=("won", "sum"),
        )
        if sample == "distinct":
            table = table.assign(phase="all", position="all")
        tables.append(table.assign(sample=sample))
    return pd.concat(tables, ignore_index=True)


def seasons(seats):
    historic = old.combine(
        pd.read_csv(ROOT / "draft_rankings/seats.csv"), ROOT / "title_factors_additional"
    )
    old.reconcile(seats, historic)
    fd.summarize(seats, POLICIES)
    d = pd.concat([historic, seats[seats.policy != "adp"]], ignore_index=True)
    if (d.title > d.final).any() or (d.final > d.made).any() or (d.bye > d.made).any():
        raise ValueError("Invalid playoff result")
    policies = [*fd.POLICIES, *old.RULES, *map(old.name, old.ARMS), *POLICIES[1:]]
    summaries = []
    contrasts = []
    for label, reps in SAMPLES.items():
        subset = d[d.rep.isin(reps)]
        summaries.append(fd.summarize(subset, policies).assign(sample=label))
        contrasts.append(old.paired(subset, "guarded").assign(sample=label))
    return pd.concat(summaries), pd.concat(contrasts)


def report(folder, output):
    seats = pd.read_csv(folder / "seats.csv")
    grades = pd.read_parquet(folder / "grades.parquet").rename(columns={"year": "season"})
    weights = pd.read_parquet(folder / "weights.parquet")
    turns = pd.read_parquet(folder / "turns.parquet")
    forecast = forecasts(grades)
    verify_inputs(forecast)
    validate_turns(turns, seats)
    d = join_turns(turns, grades)
    picks = decisions(d)
    # Compare forecasts on the same players ADP selects, with repetition by turn.
    selected = (
        d[d.policy == "adp"][["profile", "season", "pick"]]
        .rename(columns={"pick": "pid"})
        .merge(grades, on=ID, validate="m:1")
    )
    adp = forecasts(selected)
    summary, paired = seasons(seats)
    output.mkdir()
    for key, table in dict(
        seats=seats,
        summary=summary,
        paired=paired,
        weights=weights,
        market=forecast,
        adp=adp,
        decisions=picks,
    ).items():
        table.to_csv(output / f"{key}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report(args.folder, args.output)
