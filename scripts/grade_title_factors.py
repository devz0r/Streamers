"""Reconcile factorial drafts and grade paired effects using synthetic seats."""

import argparse
from pathlib import Path

import pandas as pd
from title_factors import ARMS, FACTORS, KEYS, ROOT, expand, name, td


def check(seats, choices, reference):
    policies = {name(a) for a in ARMS}
    if set(seats.policy) != policies | {"adp"} or set(choices.policy) != policies:
        raise ValueError("Missing factor arm")
    if (
        seats.duplicated(KEYS + ["policy"]).any()
        or choices.duplicated(KEYS + ["policy", "round"]).any()
    ):
        raise ValueError("Duplicate scenario")
    if (
        (seats.title > seats.final).any()
        or (seats.final > seats.made).any()
        or (seats.bye > seats.made).any()
    ):
        raise ValueError("Impossible bracket")

    def indexed(d):
        return d.set_index(KEYS + ["policy"]).sort_index()

    pd.testing.assert_frame_equal(
        indexed(seats[seats.policy.isin(["adp", "original"])]),
        indexed(reference.replace({"policy": {"title": "original"}})),
        check_exact=True,
    )
    expected = seats[seats.policy != "adp"].set_index(KEYS + ["policy"]).sort_index()
    rounds = choices.groupby(KEYS + ["policy"])["round"].agg(["min", "max", "size"])
    pd.testing.assert_index_equal(rounds.index, expected.index)
    if not (
        rounds["min"].eq(1)
        & rounds["max"].eq(rounds["size"])
        & rounds["size"].eq(rounds.index.get_level_values("profile").map({"espn": 16, "yahoo": 15}))
    ).all():
        raise ValueError("Incomplete turns")
    single = choices[~choices.policy.str.contains("confirm")]
    if (choices.switched > choices.proposed).any() or not single.switched.equals(single.proposed):
        raise ValueError("Inconsistent confirmation")


def contrasts(seats):
    """Hold each matched setting fixed, then average four contrasts per seat."""
    frames = []
    for i, factor in enumerate(FACTORS):
        for arm in ARMS:
            if arm[i]:
                continue
            on = name((*arm[:i], True, *arm[i + 1 :]))
            off = name(arm)
            base = seats[seats.policy == off].set_index(KEYS).sort_index()
            alt = seats[seats.policy == on].set_index(KEYS).sort_index()
            pd.testing.assert_index_equal(base.index, alt.index)
            if base.empty or not base.index.is_unique:
                raise ValueError("Missing or repeated factor scenario")
            fields = ["title", "made", "points", "switches"]
            delta = alt[fields] - base[fields]
            frames.append(
                delta.assign(
                    factor=factor,
                    baseline=off,
                    enabled=on,
                    gains=delta.title.gt(0).astype(int),
                    losses=delta.title.lt(0).astype(int),
                ).reset_index()
            )
    d = pd.concat(frames, ignore_index=True)
    avg = d.groupby(KEYS + ["factor"], as_index=False).mean(numeric_only=True)
    combined = expand(pd.concat([d, avg.assign(baseline="mean", enabled="mean")]), "season")
    return combined.groupby(
        ["profile", "season", "factor", "baseline", "enabled"], as_index=False
    ).agg(
        n=("seat", "size"),
        gains=("gains", "sum"),
        losses=("losses", "sum"),
        titles=("title", "sum"),
        playoffs=("made", "sum"),
        points=("points", "mean"),
        switches=("switches", "sum"),
    )


def read(folder, additional=False):
    seats = []
    choices = []
    for i in range(
        len(ARMS) * len(td.fd.YEARS) * len(td.fd.dr.lr.FORMATS) * (2 if additional else 1)
    ):
        d = pd.read_csv(folder / f"seats{i}.csv")
        c = pd.read_csv(folder / f"choices{i}.csv")
        arm = name(ARMS[i % len(ARMS)])
        if set(d.policy) != {"adp", arm} or set(c.policy) != {arm}:
            raise ValueError("Unexpected arm")
        if i % len(ARMS) == 0:
            control = d[d.policy == "adp"]
            seats.append(control)
        else:
            pd.testing.assert_frame_equal(d[d.policy == "adp"], control, check_exact=True)
        seats.append(d[d.policy == arm])
        choices.append(c)
    return pd.concat(seats, ignore_index=True), pd.concat(choices, ignore_index=True)


def report(folder, output, additional=False):
    seats, choices = read(folder, additional)
    archive = ROOT / "title_draft" / ("additional" if additional else "primary")
    reference = pd.read_csv(archive / "title_draft_seats.csv")
    check(seats, choices, reference)
    keys = ["profile", "season", "weight", "round"]
    turns = (
        choices[choices.policy == "original"]
        .groupby(keys, as_index=False)
        .agg(
            picks=("seat", "size"),
            candidates=("candidates", "sum"),
            switched=("switched", "sum"),
            adp=("adp", "mean"),
            chosen=("chosen", "mean"),
            gain=("gain", "mean"),
        )
    )
    archived = pd.read_csv(archive / "title_draft_choices.csv")
    pd.testing.assert_frame_equal(turns, archived, atol=1.01e-6, rtol=0)
    if additional:
        summary = td.fd.summarize(seats, ["adp", *map(name, ARMS)])
    else:
        old = pd.read_csv(ROOT / "player_title/seats.csv")
        pd.testing.assert_frame_equal(
            old[old.policy == "adp"].reset_index(drop=True),
            reference[reference.policy == "adp"].reset_index(drop=True),
            check_exact=True,
        )
        prior = old[old.policy == "confirmed"].assign(policy="previous")
        summary = td.fd.summarize(pd.concat([seats, prior]), ["adp", "previous", *map(name, ARMS)])
    totals = choices.groupby(KEYS + ["policy"], as_index=False).agg(
        switches=("switched", "sum"), proposals=("proposed", "sum"), turns=("round", "size")
    )
    d = seats.merge(totals, on=KEYS + ["policy"], how="left", validate="1:1")
    counts = (
        expand(totals, "season")
        .groupby(["profile", "season", "policy"], as_index=False)[
            ["switches", "proposals", "turns"]
        ]
        .sum()
    )
    effects = contrasts(d)
    margins = pd.read_csv(folder / "margins.csv")
    output.mkdir()
    for key, table in dict(
        seats=d, summary=summary, effects=effects, choices=counts, margins=margins
    ).items():
        table.to_csv(output / f"{key}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--additional", action="store_true")
    args = parser.parse_args()
    report(args.folder, args.output, args.additional)
