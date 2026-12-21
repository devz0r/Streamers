"""Compare matched ranking policies with published primary and replication controls."""

import argparse
from pathlib import Path

import pandas as pd
from rank_draft import RULES, fd
from title_factors import ARMS, KEYS, ROOT, expand, name


def reconcile(data, reference, policy="adp"):
    def select(d):
        result = d[d.policy == policy].set_index(KEYS).sort_index()
        if result.empty or not result.index.is_unique:
            raise ValueError("Empty or duplicate controls")
        return result

    pd.testing.assert_frame_equal(select(data), select(reference), check_exact=True)


def combine(raw, additional):
    previous = pd.read_csv(ROOT / "full_draft_seats.csv")
    reconcile(raw, previous)
    fd.summarize(raw, ["adp", *RULES])
    arms = pd.concat(
        [
            pd.read_csv(folder / "seats.csv")[list(raw)]
            for folder in (ROOT / "title_factors", additional)
        ],
        ignore_index=True,
    )
    reconcile(raw, arms)
    title = pd.concat(
        [
            pd.read_csv(ROOT / "title_draft" / phase / "title_draft_seats.csv")
            for phase in ("primary", "additional")
        ],
        ignore_index=True,
    )
    reconcile(arms, title.replace({"policy": {"title": "original"}}), "original")
    combined = pd.concat(
        [raw, previous[previous.policy != "adp"], arms[arms.policy != "adp"]], ignore_index=True
    )
    if (
        (combined.title > combined.final).any()
        or (combined.final > combined.made).any()
        or (combined.bye > combined.made).any()
    ):
        raise ValueError("Inconsistent playoffs")
    return combined


def paired(data, candidate="pair"):
    """All differences are candidate minus the named comparator."""
    d = data[data.policy != candidate].merge(
        data[data.policy == candidate], on=KEYS, suffixes=("", "_new"), validate="m:1"
    )
    for field in ["points", "wins", "made", "bye", "title"]:
        d["diff_" + field] = d[field + "_new"] - d[field]
    d["gained"] = d.diff_title.gt(0)
    d["lost"] = d.diff_title.lt(0)
    return (
        expand(d, "profile", "season")
        .groupby(["profile", "season", "policy"], as_index=False)
        .agg(
            n=("seat", "size"),
            baseline=("title", "sum"),
            pair=("title_new", "sum"),
            gained=("gained", "sum"),
            lost=("lost", "sum"),
            titles=("diff_title", "sum"),
            playoffs=("diff_made", "sum"),
            byes=("diff_bye", "sum"),
            wins=("diff_wins", "mean"),
            points=("diff_points", "mean"),
        )
        .rename(columns={"pair": candidate})
    )


def report(raw, additional, output):
    policies = [*fd.POLICIES, *RULES, *map(name, ARMS)]
    data = combine(raw, additional)
    tables = []
    pairs = []
    for label, reps in [
        ("primary", [0]),
        ("seed1", [1]),
        ("seed2", [2]),
        ("additional", [1, 2]),
        ("combined", [0, 1, 2]),
    ]:
        sample = data[data.rep.isin(reps)]
        tables.append(fd.summarize(sample, policies).assign(sample=label))
        pairs.append(paired(sample).assign(sample=label))
    output.mkdir()
    for k, frame in [("seats", raw), ("summary", pd.concat(tables)), ("paired", pd.concat(pairs))]:
        frame.to_csv(output / f"{k}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for k in ("seats", "additional", "output"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    report(pd.read_csv(args.seats), args.additional, args.output)
