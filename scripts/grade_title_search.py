"""Validate paired inputs and publish only aggregate title-search diagnostics."""

import argparse
from pathlib import Path

import pandas as pd
from audit_title_search import POLICIES, fd

KEYS = ["profile", "season", "weight", "rep", "seat"]
PRIMARY = Path(__file__).resolve().parents[1] / "reports" / "title_draft" / "primary"


def check(seats, choices, rooms):
    def sorted_rows(d):
        return d.sort_values(KEYS + ["policy"]).reset_index(drop=True)

    prior = pd.read_csv(PRIMARY / "title_draft_seats.csv")
    pd.testing.assert_frame_equal(
        sorted_rows(seats[seats.policy != "triple"]), sorted_rows(prior), check_exact=True
    )
    if (
        seats.duplicated(KEYS + ["policy"]).any()
        or not seats.groupby(KEYS).policy.apply(lambda s: set(s) == set(POLICIES)).all()
    ):
        raise ValueError("Incomplete policy pairs")
    for model in ("prior", "hindsight"):
        g = rooms[rooms.model == model].rename(columns={"won": "title"})
        cols = KEYS + ["policy", "title"]
        pd.testing.assert_frame_equal(sorted_rows(g[cols]), sorted_rows(seats[cols]))
    if len(rooms) != 2 * len(seats) or choices.duplicated(KEYS + ["round"]).any():
        raise ValueError("Duplicate or extra cases")
    keys = ["profile", "season", "weight", "round"]
    old = pd.read_csv(PRIMARY / "title_draft_choices.csv")
    counts = choices.groupby(keys, as_index=False).agg(
        picks=("switch", "size"), switched=("switch", "sum"), gain=("in_sample", "mean")
    )
    cols = keys + ["picks", "switched", "gain"]
    pd.testing.assert_frame_equal(counts[cols], old[cols], atol=1e-6)
    if (
        (seats.title > seats.final).any()
        or (seats.final > seats.made).any()
        or (seats.bye > seats.made).any()
    ):
        raise ValueError("Impossible playoff result")


def expand(d):
    d = pd.concat([d, d.assign(season="all")])
    return pd.concat([d, d.assign(profile="all")])


def stability(d, extra=()):
    d = d.assign(learned=d.in_sample.where(d.switch == 1), held=d.independent.where(d.switch == 1))
    return d.groupby(["profile", "season", *extra], as_index=False).agg(
        picks=("switch", "size"),
        switches=("switch", "sum"),
        agreement=("agreement", "mean"),
        unanimous=("unanimous", "mean"),
        retained=("retained", "mean"),
        both_repeat=("both_repeat", "sum"),
        availability_only=("availability", "mean"),
        completion_only=("completion", "mean"),
        selected_edge=("learned", "mean"),
        independent_edge=("held", "mean"),
        same_position=("expected_gap", "count"),
        expected_gap=("expected_gap", "mean"),
        realized_gap=("realized_gap", "mean"),
    )


def compare_budget(seats):
    d = seats[seats.policy == "triple"].merge(
        seats[seats.policy == "title"], on=KEYS, suffixes=("", "_base"), validate="1:1"
    )
    for key in ["title", "made", "wins", "points", "bye"]:
        d["delta_" + key] = d[key] - d[key + "_base"]
    d["gain"] = d.delta_title.gt(0)
    d["loss"] = d.delta_title.lt(0)
    return (
        expand(d)
        .groupby(["profile", "season"], as_index=False)
        .agg(
            n=("seat", "size"),
            gains=("gain", "sum"),
            losses=("loss", "sum"),
            delta_titles=("delta_title", "sum"),
            delta_playoffs=("delta_made", "sum"),
            delta_byes=("delta_bye", "sum"),
            delta_wins=("delta_wins", "mean"),
            delta_points=("delta_points", "mean"),
        )
    )


def report(folder, output):
    def read(name):
        return pd.concat(
            [
                pd.read_csv(folder / f"{name}-{profile}-{y}.csv")
                for profile in fd.dr.lr.FORMATS
                for y in fd.YEARS
            ],
            ignore_index=True,
        )

    seats, choices, rooms, players = map(read, ["seats", "choices", "rooms", "players"])
    check(seats, choices, rooms)
    sensitivity = pd.read_csv(folder / "sensitivity.csv")
    keys = ["profile", "season", "weight", "seat", "model"]
    cols = ["brier", "flat", "winner_rank", "random_rank", "correlation", "top_odds", "top_won"]
    control = rooms[rooms.policy == "adp"][keys + cols].sort_values(keys).reset_index(drop=True)
    old = sensitivity[sensitivity.model.isin(["prior", "hindsight"])]
    pd.testing.assert_frame_equal(
        control, old[keys + cols].sort_values(keys).reset_index(drop=True)
    )
    if (
        sensitivity.duplicated(keys).any()
        or not sensitivity.groupby(keys[:-1])
        .model.apply(lambda s: set(s) == {"prior", "rate_only", "weeks_only", "hindsight"})
        .all()
    ):
        raise ValueError("Missing sensitivity arm")
    values = expand(players)
    values = pd.concat([values, values.assign(pos="all")])
    values = pd.concat([values, values.assign(early="all")])
    valuation = values.groupby(["profile", "season", "pos", "early"], as_index=False).agg(
        players=("actual", "size"),
        missing=("missing", "sum"),
        predicted=("forecast", "mean"),
        actual=("actual", "mean"),
        mae=("absolute", "mean"),
        week_mae=("weeks_error", "mean"),
    )
    g = expand(rooms)
    g = pd.concat([g, g.assign(policy="all")])
    board = g.groupby(["profile", "season", "policy", "model"], as_index=False).agg(
        boards=("seat", "size"),
        brier=("brier", "mean"),
        flat=("flat", "mean"),
        winner_rank=("winner_rank", "mean"),
        random_rank=("random_rank", "mean"),
        correlation=("correlation", "mean"),
        top_odds=("top_odds", "mean"),
        top_won=("top_won", "mean"),
        focal_odds=("mine", "mean"),
        focal_won=("won", "mean"),
    )
    grouped = expand(choices)
    result = {
        "adp_sensitivity": expand(sensitivity)
        .groupby(["profile", "season", "model"], as_index=False)[cols]
        .mean(),
        "stability": stability(grouped),
        "rounds": stability(grouped[grouped.season == "all"], ["round"]),
        "values": valuation,
        "rosters": board,
        "budget": fd.summarize(seats, POLICIES),
        "budget_vs_title": compare_budget(seats),
    }
    output.mkdir()
    for name, table in result.items():
        table.to_csv(output / (name + ".csv"), index=False, float_format="%.6f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report(args.folder, args.output)
