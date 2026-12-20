"""Historical availability and opportunity study. All exported results are aggregate."""

import argparse
import hashlib
from pathlib import Path

import draft_pick_replay as sim
import numpy as np
import pandas as pd
import preseason as pre
from public_drafts import load

ALIASES = dict(
    GBP="GB",
    KCC="KC",
    LAR="LA",
    RAM="LA",
    STL="LA",
    LVR="LV",
    OAK="LV",
    NEP="NE",
    NOS="NO",
    SFO="SF",
    TBB="TB",
    SDC="LAC",
    JAC="JAX",
    WSH="WAS",
)
OLD = pre.BASE + sum(pre.GROUPS.values(), [])
GROUPS = {
    "listing": ["free", "free_prior", "changed", "changed_prior"],
    "competition": ["other_volume", "new_capital", "vacancy"],
    "role": ["ahead", "lead", "trend"],
    "health": ["late_out", "late_reserve"],
    "suspension": ["suspended"],
}
NEW = OLD + sum(GROUPS.values(), [])
ENDPOINTS = ["target", "volume", "weeks", "plays"]


def listing(d, snapshot):
    links = []
    for key, values in [("gsis_id", d.index), ("sleeper_id", d.sleeper_id)]:
        known = snapshot.dropna(subset=[key])
        known = known[~known[key].duplicated(False)].set_index(key)
        links.append(pd.Series(known.team.reindex(values).values, index=d.index))
    a, b = links
    club = a.fillna(b).mask(a.notna() & b.notna() & a.ne(b))
    return club.replace(ALIASES)


def competition(d):
    team = d.club.where(~d.club.isin(["FA", "FA*"]))
    known = team.notna()
    departed = d.club.notna() & d.previous.notna() & d.club.ne(d.previous)
    d["free"] = d.club.eq("FA").astype(int)
    d["changed"] = (known & departed).astype(int)
    volume = d.carries + d.targets
    group = [team, d.position]
    d["other_volume"] = (volume.groupby(group).transform("sum") - volume).fillna(0)
    d["new_capital"] = (d.capital.groupby(group).transform("sum") - d.capital).fillna(0)
    vacancies = volume[departed].groupby([d.previous, d.position]).sum()
    d["vacancy"] = [vacancies.get(k, 0) for k in zip(team, d.position)]
    d["ahead"] = (volume.groupby(group).rank(method="min", ascending=False) - 1).fillna(0)
    d["lead"] = (known & d.ahead.eq(0) & volume.gt(0)).astype(int)
    d["trend"] = d.late / 5 - (volume - d.late) / 12
    return d


def labels(root, y, d, prior, draft):
    # PFR links are used for labels only.
    pfr = prior.pfr_id.combine_first(draft.set_index("gsis_id").pfr_player_id)
    links = pfr.reindex(d.index)
    if links.isna().any() or links.duplicated().any():
        raise ValueError(f"Unresolved snap ID in {y}: {links.isna().sum()}")
    snaps = pd.read_parquet(root / f"snap_counts_{y}.parquet")
    snaps = snaps[(snaps.season == y) & snaps.game_type.eq("REG") & snaps.week.between(1, 17)]
    if len(snaps[["game_id", "team"]].drop_duplicates()) != 2 * (255 if y == 2022 else 256):
        raise ValueError("Missing snap coverage")
    counts = snaps[snaps.offense_snaps.gt(0)].groupby("pfr_player_id").week.nunique()
    d["weeks"] = links.map(counts).fillna(0)
    d["plays"] = d.weeks.gt(0).astype(int)
    stats = pd.read_parquet(root / f"player_stats_{y}.parquet")
    stats = stats[(stats.season == y) & stats.season_type.eq("REG") & stats.week.between(1, 17)]
    workload = (stats.carries + stats.targets).groupby(stats.player_id).sum()
    d["volume"] = workload.reindex(d.index, fill_value=0)
    return d


def enrich(root, status, y, d, draft):
    r = pd.read_parquet(root / f"rosters_weekly_{y - 1}.parquet")
    r = r[(r.season == y - 1) & r.game_type.eq("REG") & r.week.between(1, 17)]
    last = r.sort_values("week").drop_duplicates("gsis_id", keep="last").set_index("gsis_id")
    d["previous"] = last.team.replace(ALIASES)
    d["club"] = None
    if y >= 2020:
        snap = pd.read_csv(
            status / f"{y}.csv", usecols=["team", "sleeper_id", "gsis_id"], dtype=str
        )
        d["club"] = listing(d, snap)
    d.loc[d.club.eq("FA*"), "club"] = None
    inj = pd.read_parquet(root / f"injuries_{y - 1}.parquet")
    late = inj[
        (inj.season == y - 1)
        & inj.game_type.eq("REG")
        & inj.week.between(14, 17)
        & inj.report_status.eq("Out")
    ]
    for k, rows in [
        ("late_out", late),
        ("late_reserve", r[r.week.ge(14) & r.status.isin(["PUP", "RES"])]),
        ("suspended", r[r.status.str.startswith("SUS", na=False)]),
    ]:
        d[k] = rows.groupby("gsis_id").week.nunique().reindex(d.index, fill_value=0)
    d["covered"] = d.club.notna()
    return labels(root, y, competition(d), last, draft[draft.season == y]).drop(
        columns=["club", "previous"]
    )


def forecast(panel, y, features, endpoint):
    fit = pre.predict(panel.assign(target=panel[endpoint]), y, features)
    return fit.clip(upper={"weeks": 16, "plays": 1}.get(endpoint))


def panel_for(frames, data, rate):
    d = pre.season_panel(frames, data, rate)
    for key in ("changed", "free"):
        d[key + "_prior"] = d[key] * d.prior
    return d


def evaluate(d):
    out = d[d.year.ge(2022)].copy()
    for endpoint in ENDPOINTS:
        for k, features in [
            ("old", OLD),
            ("new", NEW),
            *[
                ("without_" + name, [c for c in NEW if c not in cols])
                for name, cols in GROUPS.items()
            ],
        ]:
            pred = pd.concat([forecast(d, y, features, endpoint) for y in range(2022, 2026)])
            out[endpoint + "_" + k] = pred
    return out


def metrics(d):
    rows = []
    for year, g in [*d.groupby("year"), ("all", d)]:
        groups = {
            "all": g,
            "top36": g[g.top],
            "free": g[g.free == 1],
            "changed": g[g.changed == 1],
            "nontrade": g[(g.changed == 1) & (g.moved == 0)],
            "unmatched": g[~g.covered],
            "health": g[g.late_out + g.late_reserve > 0],
            "suspended": g[g.suspended > 0],
            "incoming": g[g.new_capital > 0],
            "rookie": g[g.rookie == 1],
            "lead": g[g.lead == 1],
        }
        for key, s in groups.items():
            for endpoint in ENDPOINTS:
                row = dict(
                    year=year,
                    group=key,
                    outcome=endpoint,
                    n=len(s),
                    actual=s[endpoint].mean(),
                    predicted=s[endpoint + "_new"].mean(),
                )
                for model in ["old", "new", *["without_" + k for k in GROUPS]]:
                    err = s[endpoint + "_" + model] - s[endpoint]
                    row[model] = (err**2 if endpoint == "plays" else err.abs()).mean()
                rows.append(row)
    return pd.DataFrame(rows)


def make_boards(d, rate, cols):
    result = {}
    for y in range(2021, 2026):
        part = d[d.year == y].assign(value=forecast(d, y, cols, "target"))
        result[y, rate] = {
            sim.op.POSITIONS.index(pos): list(zip(g.sleeper_id, g.gid, g.value))
            for pos, g in part.sort_values(
                ["value", "sleeper_id"], ascending=[False, True]
            ).groupby("position")
        }
    return result


def depth(d, root):
    chart = pd.read_parquet(root / "depth2025.parquet")
    chart = chart[chart.dt.str.startswith("2025-08-25") & chart.pos_abb.isin(["RB", "WR"])]
    if chart.dt.nunique() != 1 or chart.team.nunique() != 32:
        raise ValueError("Invalid snapshot")
    rank = chart.groupby(["gsis_id", "pos_abb"]).pos_rank.min()
    part = d[d.year == 2025].copy()
    part["rank"] = [rank.get(k, np.nan) for k in zip(part.gid, part.position)]
    part["band"] = np.select(
        [part["rank"].isna(), part["rank"] <= 1, part["rank"] <= 3],
        ["unknown", "1", "2-3"],
        default="4+",
    )
    return part.groupby(["position", "band"], as_index=False).agg(
        n=("gid", "size"),
        volume=("volume", "mean"),
        predicted=("volume_new", "mean"),
        weeks=("weeks", "mean"),
        points=("target", "mean"),
    )


def main():
    ap = argparse.ArgumentParser()
    for key in ("public", "root", "status", "output"):
        ap.add_argument(key, type=Path)
    a = ap.parse_args()
    root = a.root
    data, frames = study_inputs(root, a.status)
    a.output.mkdir(exist_ok=False)

    def save(df, key):
        df.to_csv(a.output / f"role_{key}.csv", index=False, float_format="%.6f")

    grades = evaluate(panel_for(frames, data, 1))
    save(metrics(grades), "scores")
    save(depth(grades, a.status), "depth")
    rooms, _ = load(a.public)
    results = []
    for cols in (NEW, OLD):
        boards = {}
        for rate in sorted({r.points for r in rooms}):
            boards.update(make_boards(panel_for(frames, data, rate), rate, cols))
        runs = sim.replay(rooms, data, root, boards, track=True)
        results.append(runs)
        if cols == NEW:
            save(sim.summarize(runs), "replay")
    new, old = results
    save(pre.paired(old, new), "paired")
    rows = []
    for year, block in new.groupby("year"):
        freq = block.first_id.value_counts()
        keep = block.index[block.first_id != freq.index[0]]
        delta = new.loc[keep, "greedy"] - old.loc[keep, "greedy"]
        rows.append(
            dict(
                year=year,
                unique=len(freq),
                turns=len(block),
                most_common=freq.iloc[0],
                remaining=len(keep),
                delta=delta.groupby(new.loc[keep, "room"]).mean().mean(),
            )
        )
    save(pd.DataFrame(rows), "concentration")


def study_inputs(root, status):
    for line in (
        (Path(__file__).resolve().parents[1] / "reports/role_sources.sha256")
        .read_text()
        .splitlines()
    ):
        digest, name = line.split()
        if hashlib.sha256((status / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected archive")
    pre.verify_games(root)
    data = {y: sim.inputs(root, y) for y in range(2018, 2026)}
    draft = pd.read_parquet(
        root / "draft_picks.parquet",
        columns=["season", "position", "team", "gsis_id", "age", "pick", "pfr_player_id"],
    )
    trades = pd.read_parquet(root / "trades.parquet")
    cross = (
        pd.read_csv(root / "ids.csv", usecols=["gsis_id", "sleeper_id"], dtype=str)
        .dropna()
        .drop_duplicates()
    )
    ids = cross[~cross.gsis_id.duplicated(False)].set_index("gsis_id").sleeper_id
    frames = {
        y: enrich(root, status, y, pre.features(root, y, data[y - 1], draft, trades, ids), draft)
        for y in range(2019, 2026)
    }
    return data, frames


if __name__ == "__main__":
    main()
