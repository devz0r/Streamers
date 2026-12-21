"""Reconcile completed searches to the earlier ADP control before aggregating."""

import argparse
from pathlib import Path

import pandas as pd
from title_draft import POLICIES, fd


def reconcile(results, control):
    keys = ["profile", "season", "weight", "rep", "seat"]

    def baseline(d):
        return d[d.policy == "adp"].sort_values(keys).reset_index(drop=True)

    pd.testing.assert_frame_equal(baseline(results), baseline(control), check_exact=True)
    if (
        (results.title > results.final).any()
        or (results.final > results.made).any()
        or (results.bye > results.made).any()
    ):
        raise ValueError("Impossible playoff results")
    return fd.summarize(results, POLICIES)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("primary", "additional", "output"):
        ap.add_argument(arg, type=Path)
    args = ap.parse_args()
    source = Path(__file__).resolve().parents[1] / "reports" / "full_draft_seats.csv"
    control = pd.read_csv(source)
    batches = []
    for directory, reps in [(args.primary, {0}), (args.additional, {1, 2})]:
        batch = pd.read_csv(directory / "title_draft_seats.csv")
        if set(batch.rep) != reps:
            raise ValueError("Unexpected seeds")
        summary = reconcile(batch, control[control.rep.isin(reps)])
        pd.testing.assert_frame_equal(
            summary.astype({"weight": str, "season": str}),
            pd.read_csv(directory / "title_draft_summary.csv"),
            atol=1e-6,
        )
        batches.append(batch)
    combined = reconcile(pd.concat(batches, ignore_index=True), control)
    combined.to_csv(args.output, index=False, float_format="%.6f", mode="x")


if __name__ == "__main__":
    main()
