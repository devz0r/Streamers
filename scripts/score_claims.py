"""Summarize complete paired grade_claims runs for one league format."""

import argparse

import pandas as pd

ARMS = ("incumbent", "single", "candidate", "chosen")
SEASONS = range(2022, 2026)


def validate(rows, leagues):
    seeds = {(year, year * 1000 + i) for year in SEASONS for i in range(1, leagues + 1)}
    if len(rows) != len(seeds) or set(zip(rows.season, rows.seed)) != seeds:
        raise ValueError("Missing, duplicate or unexpected draft")
    if not rows.week.eq(3 + 3 * (rows.seed % 4)).all():
        raise ValueError("Unexpected decision week")
    for arm in ARMS:
        a = rows.filter(regex=f"^{arm}_").rename(columns=lambda s: s[len(arm) + 1:])
        required = ["wins", "points", "titles", "playoffs", "changed", "requests",
                    "landed", "backups", "fallback", "miss"]
        if a[required].isna().any().any():
            raise ValueError(f"Missing outcome for {arm}")
        if (a.landed > a.requests - a.backups).any() or (a.fallback > a.backups).any():
            raise ValueError(f"Impossible claim outcome for {arm}")
        for metric in ("wins", "points", "playoffs", "titles", "landed"):
            if (a.changed.eq(0) & a[metric].ne(rows["incumbent_" + metric])).any():
                raise ValueError(f"Unchanged queue yielded a different {metric}")
        if rows.supported.any():
            supported = a.loc[rows.supported]
            if not supported["any"].between(0, 1 + 1e-10).all() or supported.value.isna().any():
                raise ValueError(f"Missing or invalid price for {arm}")


def report(rows):
    def output(*cols):
        print("|", " | ".join(map(str, cols)), "|")

    output("Season", "Policy", "Drafts", "Changed", "Wins", "Points", "Playoffs", "Titles",
           "Titles gained", "Titles lost")
    print("|---|---|" + "---:|" * 8)
    for year, group in [*rows.groupby("season"), ("Total", rows)]:
        for arm in ARMS:
            a = group.filter(regex=f"^{arm}_").rename(columns=lambda s: s[len(arm) + 1:])
            diff = a.titles - group.incumbent_titles
            output(year, arm, len(a), a.changed.sum(), f"{a.wins.sum():g}", f"{a.points.sum():.2f}",
                   a.playoffs.sum(), a.titles.sum(), diff.gt(0).sum(), diff.lt(0).sum())

    print()
    output("Policy", "Lists", "Requests", "First missed", "Landed", "Backups", "Backup landed",
           "Priced lists", "Expected any", "Actual any")
    print("|---|" + "---:|" * 9)
    for arm in ARMS:
        a = rows.filter(regex=f"^{arm}_").rename(columns=lambda s: s[len(arm) + 1:])
        sent = a.requests.gt(0)
        priced = a.loc[rows.supported & sent]
        output(arm, sent.sum(), a.requests.sum(), a.miss.sum(), a.landed.sum(), a.backups.sum(),
               a.fallback.sum(), len(priced), f"{priced['any'].mean():.1%}" if len(priced) else "N/A",
               f"{priced.landed.gt(0).mean():.1%}" if len(priced) else "N/A")
    print()
    print("Supported per year", rows.groupby("season").supported.sum().tolist())
    if rows.supported.any():
        print("Objectives", rows.objective.value_counts().to_dict())
        changed = rows.loc[rows.candidate_changed.eq(1) & rows.objective.eq("title")]
        print("Changed title lists", len(changed))
        print("Mean fresh title edge in percentage points",
              (changed.candidate_value - changed.incumbent_value).mean() * 100)
        print("Negative shared-interest edges", changed.shared_edge.lt(0).sum())
        print("Positive independent edges turning negative",
              (changed.shared_edge.lt(0) & changed.candidate_value.gt(changed.incumbent_value)).sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--leagues", type=int, default=16)
    args = parser.parse_args()
    rows = pd.concat([pd.read_csv(path) for path in args.files], ignore_index=True)
    validate(rows, args.leagues)
    report(rows.sort_values("seed"))
