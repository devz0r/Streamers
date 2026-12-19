"""Validate the frozen panel and reproduce all tables from aggregate draft rows."""

from __future__ import annotations

import argparse
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from grade_championship import DRAFTS, YEARS, cr, lr

KEY = ["profile", "season", "seed", "seat"]
MEASURES = ["title", "final", "bye", "made", "wins", "points"]
PAIRS = [("combined", "rule"), ("combined", "matchup"), ("combined", "coverage"),
         ("matchup", "rule"), ("trade", "combined"), ("trade", "rule")]


def validate(frame):
    expected = {(p, y, y * 1000 + i, i % lr.FORMATS[p].n_teams, arm)
                for p, y, i, arm in product(lr.FORMATS, YEARS, DRAFTS, cr.ARMS)}
    if len(frame) != len(expected) or set(frame[KEY + ["arm"]].itertuples(index=False, name=None)) != expected:
        raise ValueError("Incomplete, duplicate or unpaired draft")
    if not np.isfinite(frame[["points", "wins", *cr.COUNTS]]).all().all():
        raise ValueError("Missing result")
    counts = frame[list(cr.COUNTS)]
    if (counts < 0).any().any() or (counts % 1 != 0).any().any() or ((2 * frame.wins) % 1 != 0).any():
        raise ValueError("Invalid event counts")
    if not (frame.wins.between(0, 14) & frame.title.between(0, frame.final)
            & frame.final.between(0, frame.made) & frame.bye.between(0, frame.made)
            & frame.made.isin([0, 1]) & frame.accepted.between(0, frame.offered)
            & frame.offered.isin([0, 1])).all():
        raise ValueError("Impossible outcome")
    strategy = frame[frame.arm.isin(["combined", "trade"])]
    if not (strategy.title_windows.between(13, 16) & strategy.wins_on_wire.le(strategy.requests)
            & strategy.partial.le(strategy.plans)).all():
        raise ValueError("Inconsistent claim totals")
    # If an offer did not clear, every other outcome must match exactly.
    ref = frame[frame.arm == "combined"].set_index(KEY)
    declined = frame[(frame.arm == "trade") & (frame.accepted == 0)].set_index(KEY)
    fields = [c for c in frame if c not in KEY + ["arm", "offered"]]
    if not declined[fields].equals(ref.loc[declined.index, fields]):
        raise ValueError("Trade effect without a trade")


def collect(folder):
    paths = sorted(folder.glob("draft-*.csv"))
    if not paths:
        raise ValueError("No completed drafts")
    frame = pd.concat([pd.read_csv(path) for path in paths], ignore_index=True)
    validate(frame)
    return frame.sort_values(KEY + ["arm"]).reset_index(drop=True)


def comparisons(frame):
    """One paired difference per draft and comparator. Positive favors the first."""
    by = {a: g.set_index(KEY)[MEASURES] for a, g in frame.groupby("arm")}
    for a, b in PAIRS:
        yield a, b, by[a] - by[b]


def chunks(frame):
    for p in lr.FORMATS:
        group = frame[frame.profile == p]
        for year in YEARS:
            yield p, str(year), group[group.season == year]
        yield p, "All", group
    yield "Both", "All", frame


def markdown(frame):
    validate(frame)
    lines = ["### Realized outcomes", "",
             "Each row counts the managed team once per draft. Wins and points are regular-season "
             "averages. The last four columns are counts of drafts.", "",
             "| Profile | Season | Strategy | N | Wins | Points | Playoffs | Byes | Finals | Titles |",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for profile, season, data in chunks(frame):
        for arm in cr.ARMS:
            r = data[data.arm == arm]
            lines.append(f"| {profile} | {season} | {arm} | {len(r)} | {r.wins.mean():.3f} | "
                         f"{r.points.mean():.2f} | {r.made.sum()} | {r.bye.sum()} | {r.final.sum()} | {r.title.sum()} |")
    lines += ["", "### Paired changes", "",
              "Positive favors the first strategy. Gained and lost count title flips in matched drafts. "
              "Title rate changes are percentage points. Playoffs and finals are net counts. "
              "Wins and points are differences per draft.", "",
              "| Profile | Season | Comparison | N | Gained | Lost | Δ title rate | Δ playoffs | Δ finals | Δ wins | Δ points |",
              "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p, s, data in chunks(frame):
        for a, b, d in comparisons(data):
            lines.append(f"| {p} | {s} | {a} vs {b} | {len(d)} | {(d.title > 0).sum()} | {(d.title < 0).sum()} | "
                         f"{100*d.title.mean():+.2f} | {d.made.sum():+} | {d.final.sum():+} | "
                         f"{d.wins.mean():+.3f} | {d.points.mean():+.2f} |")
    lines += ["", "### Season sensitivity", "",
              "Each omission column shows the title rate difference in percentage points on the other "
              "three seasons. Flat years include unchanged championships and offsetting flips.", "",
              "| Profile | Comparison | Better / flat / worse | Omit 2022 | Omit 2023 | Omit 2024 | Omit 2025 |",
              "|---|---|---|---:|---:|---:|---:|"]
    for p, s, data in chunks(frame):
        if s != "All":
            continue
        for a, b, d in comparisons(data):
            annual = d.title.groupby(level="season").mean()
            changes = " / ".join(str(x.sum()) for x in (annual > 0, annual == 0, annual < 0))
            omit = " | ".join(f"{100*annual.drop(y).mean():+.2f}" for y in YEARS)
            lines.append(f"| {p} | {a} vs {b} | {changes} | {omit} |")
    lines += ["", "### Decisions exercised", "",
              "Counts across all years. Fills are mandatory acquisitions. Requests count individual "
              "title-engine claims. Wins on the wire include rule upgrades for rule and matchup. "
              "Partial means some but not all requests cleared. Short means the projected starters "
              "were used because either side lacked a full lineup.", "",
              "| Profile | Arm | Fills | Title windows | Requests | Wins on wire | Plans | Partial | "
              "Lineup changes | Unit switches | Short | Offers | Accepted |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for (p, arm), data in frame.groupby(["profile", "arm"]):
        fields = ["fills", "title_windows", "requests", "wins_on_wire", "plans", "partial",
                  "lineup_changes", "streams", "short", "offered", "accepted"]
        lines.append(f"| {p} | {arm} | " + " | ".join(str(int(data[k].sum())) for k in fields) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Draft directory or collected CSV")
    parser.add_argument("--csv", type=Path, help="Save the verified draft-level results")
    args = parser.parse_args()
    rows = collect(args.source) if args.source.is_dir() else pd.read_csv(args.source)
    tables = markdown(rows)
    if args.csv:
        rows.to_csv(args.csv, index=False)
    print(tables, end="")
