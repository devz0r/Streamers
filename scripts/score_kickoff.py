"""Print a paired kickoff policy comparison from grade_kickoff CSVs for one format."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ARMS = ("static", "refresh", "coverage", "dynamic")


def summarize(group):
    values = {}
    for arm in ARMS:
        # Avoid breaking fantasy ties on floating point addition order.
        diff = (group[arm] - group.against).round(5)
        values[arm] = np.sign(diff) * 0.5 + 0.5
    wins = " | ".join(f"{values[arm].sum():g}" for arm in ARMS)
    points = " | ".join(f"{group[arm].sum():.2f}" for arm in ARMS)
    net = values["dynamic"] - values["refresh"]
    changes = [group.refresh_changed.sum(), group.dynamic_vs_refresh.sum(), group["pivot"].sum()]
    return (f"{len(group)} | {group.scratch.sum()} | {wins} | {points} | "
            f"{changes[0]} | {changes[1]} | {changes[2]} | {net.clip(lower=0).sum():g} | "
            f"{net.clip(upper=0).abs().sum():g}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    data = pd.concat([pd.read_csv(file) for file in args.files], ignore_index=True)
    if data.duplicated(["season", "league", "week"]).any() or data.isna().any().any():
        raise ValueError("Check duplicate or incomplete matchup results")
    if not data.groupby(["season", "league"]).week.apply(lambda w: set(w) == set(range(1, 15))).all():
        raise ValueError("Each league needs all 14 regular season weeks")
    print("| Season | Weeks | Scratches | Plan W | Refresh W | Cover W | Dynamic W | Plan pts | "
          "Refresh pts | Cover pts | Dynamic pts | Refresh changes | Dynamic changes | Pivots | Gained | Lost |")
    print("|" + "---:|" * 16)
    for season, group in data.groupby("season"):
        print(f"| {season} | {summarize(group)} |")
    print(f"| Overall | {summarize(data)} |")


if __name__ == "__main__":
    main()
