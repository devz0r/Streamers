"""Summarize completed paired drafts from grade_wait.py, rejecting incomplete batches."""
import argparse
from pathlib import Path

import pandas as pd

METRICS = ["week_win", "wins", "points", "playoffs", "titles"]
YEARS = range(2022, 2026)


def read(root, profile, n):
    groups = []
    for year in YEARS:
        g = pd.read_csv(root / f"wait-{profile}-{year}.csv")
        expected = [year * 1000 + i for i in range(101, 101 + n)]
        if list(g.seed) != expected or not g.season.eq(year).all() or g.eligible.isna().any():
            raise ValueError(f"Incomplete or inconsistent batch for {profile} {year}")
        groups.append(g)
    data = pd.concat(groups, ignore_index=True)
    active = data.loc[data.eligible]
    required = [arm + "_" + m for arm in ("now", "hold", "wait") for m in METRICS]
    required += ["taken", "wait_status", "now_status", "defer", "safe_defer", "anyone", "ahead", "expected_late"]
    if active[required].isna().any().any() or data[["now_" + m for m in METRICS]].isna().any().any():
        raise ValueError("Missing paired result")
    for policy in ("now", "wait"):
        unchanged = active.loc[active[policy + "_status"] != "won"]
        for metric in METRICS:
            if not unchanged[policy + "_" + metric].eq(unchanged["hold_" + metric]).all():
                raise ValueError("A missed or declined move changed outcomes")
    return data


def policies(g):
    now = g[["now_" + m for m in METRICS]].set_axis(METRICS, axis=1)
    yield "Now", now, g.eligible & False
    for name, key, source in [("Hold", "eligible", "hold"), ("Review", "eligible", "wait"),
                              ("Assured", "safe_defer", "wait"), ("Skip", "defer", "hold"),
                              ("Proposal", "defer", "wait")]:
        selected = g.eligible & g[key].eq(True)
        scores = now.copy()
        scores.loc[selected] = g.loc[selected, [source + "_" + m for m in METRICS]].to_numpy()
        yield name, scores, selected


def report(frame, profile):
    print(f"\n### {profile.upper()}\n")
    groups = [*frame.groupby("season"), ("All", frame)]
    print("Year | Drafts | Claims | Tagged cuts | Immediate won | Taken if passed | Reached review | Later won | "
          "Forecast immediate / taken / later")
    print("---|" * 8 + "---")
    for year, g in groups:
        a = g.loc[g.eligible]
        reached = a.wait_status.isin(["won", "lost", "declined"])
        rates = [1 - a.ahead.mean(), a.anyone.mean(), a.expected_late.mean()]
        print(year, len(g), len(a), a.tagged_drop.sum(), a.now_status.eq("won").sum(), a.taken.sum(),
              reached.sum(), a.wait_status.eq("won").sum(),
              " / ".join(f"{v:.1%}" for v in rates) if len(a) else "—", sep=" | ")
    print("\nYear | Policy | Changed | Weekly wins | Regular wins | Points | Playoffs | Titles | Titles gained / lost")
    print("---|" * 8 + "---")
    for year, g in groups:
        for name, scores, changed in policies(g):
            flips = scores.titles - g.now_titles
            print(year, name, changed.sum(), f"{scores.week_win.sum():g}", f"{scores.wins.sum():g}",
                  f"{scores.points.sum():.2f}", int(scores.playoffs.sum()), int(scores.titles.sum()),
                  f"{(flips > 0).sum()} / {(flips < 0).sum()}", sep=" | ")
    print("\nScope | Cases | Taken on pass | Won later | Declined | Rival by review | Lost request | "
          "Coverage add | Missing | Illegal")
    print("---|" * 9 + "---")
    for key, m in [("All claims", frame.eligible), ("Proposed deferrals", frame.defer.eq(True)),
                   ("Different from assured", frame.safe_defer.eq(True) != frame.defer.eq(True))]:
        a = frame.loc[m]
        status = ["won", "declined", "rival", "lost", "filled", "missing", "illegal"]
        if not a.wait_status.isin(status).all():
            raise ValueError("Unexpected second-window decision")
        print(key, len(a), int(a.taken.sum()), *(a.wait_status.eq(s).sum() for s in status), sep=" | ")
    print("\nGroup | Confirmed | Deferred | Now / proposal titles | Now / proposal regular wins")
    print("---|" * 4 + "---")
    for attr in ("objective", "tagged_drop", "week"):
        for label, rows in frame.loc[frame.eligible].groupby(attr):
            proposal = list(policies(rows))[-1][1]
            group = {"objective": "Objective", "tagged_drop": "Tagged cut", "week": "Week"}[attr]
            print(f"{group} {label}", len(rows), rows.defer.sum(),
                  f"{rows.now_titles.sum()} / {int(proposal.titles.sum())}",
                  f"{rows.now_wins.sum():g} / {proposal.wins.sum():g}", sep=" | ")
    print("\nComparison with proposal | Different requests | More / fewer titles | Seasons better / worse | Win difference")
    print("---|" * 4 + "---")
    arms = {name: (scores, changed) for name, scores, changed in policies(frame)}
    proposal, selected = arms["Proposal"]
    for name, (other, changed) in arms.items():
        if name == "Proposal":
            continue
        diff = proposal.titles - other.titles
        years = diff.groupby(frame.season).sum()
        # A contested but lost request still counts as a different submission.
        if name in ("Hold", "Skip"):
            changes = (~selected & frame.eligible).sum() if name == "Hold" else 0
            changes += (selected & frame.wait_status.isin(["won", "lost"])).sum()
        else:
            changes = (selected != changed).sum()
        print(name, changes, f"{(diff > 0).sum()} / {(diff < 0).sum()}",
              f"{(years > 0).sum()} / {(years < 0).sum()}", f"{(proposal.wins - other.wins).sum():+g}", sep=" | ")


def sensitivity(frame, root, profile):
    print(f"\n**{profile.upper()}**\n")
    print("Season | Deferrals | Changed request outcomes | Successful deferred claims | Regular wins | Titles")
    print("---|" * 5 + "---")
    pieces = []
    for year in YEARS:
        g = pd.read_csv(root / f"priority-{profile}-{year}.csv")
        expected = frame.loc[frame.season.eq(year) & frame.defer.eq(True), "seed"]
        if list(g.seed) != list(expected):
            raise ValueError("Missing deferrals in priority check")
        if not g.empty:
            pieces.append(g)
    if not pieces:
        print("All | 0 | 0 | — | — | —")
        return
    changed = pd.concat(pieces, ignore_index=True)
    for key in [*YEARS, "All"]:
        cases = frame if key == "All" else frame.loc[frame.season.eq(key)]
        d = changed.loc[changed.seed.isin(cases.seed)]
        counts = [d.original_status.eq("won").sum(), d.wait_status.eq("won").sum()]
        lines = []
        for metric in ("wins", "titles"):
            fixed = cases.loc[~cases.defer.eq(True), "now_" + metric].sum()
            lines.append(f"{fixed + d['original_' + metric].sum():g} / {fixed + d['wait_' + metric].sum():g}")
        print(key, len(d), d.wait_status.ne(d.original_status).sum(),
              f"{counts[0]} / {counts[1]}", *lines, sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--leagues", type=int, default=24)
    parser.add_argument("--sensitivity", action="store_true")
    args = parser.parse_args()
    for profile in ("espn", "yahoo"):
        frame = read(args.directory, profile, args.leagues)
        if args.sensitivity:
            sensitivity(frame, args.directory, profile)
        else:
            report(frame, profile)
