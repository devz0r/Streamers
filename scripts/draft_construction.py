"""Study regular-season scoring associations in public twelve-team snake drafts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from public_drafts import load
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import lsmr

from streamer.roster.draft_opponents import POSITIONS

QB, RB, WR, TE, DST, K = map(POSITIONS.index, ("QB", "RB", "WR", "TE", "DST", "K"))
CONTRASTS = {
    "rb5": ("two", ["zero", "hero", "delayed", "robust"]),
    "qb": ("middle", ["early", "late"]),
    "te": ("middle", ["early", "late"]),
    "defense": ("final_two", ["earlier", "skip"]),
    "kicker": ("final_two", ["earlier", "skip"]),
    "stack": ("no", ["yes"]),
    "wr_stack": ("no", ["yes"]),
    "rb_pair": ("no", ["yes"]),
}


def week_one(path, year):
    d = pd.read_parquet(
        path / f"rosters_weekly_{year}.parquet",
        columns=["season", "game_type", "week", "sleeper_id", "team"],
    )
    d = d[d.season.eq(year) & d.game_type.eq("REG") & d.week.eq(1)].dropna().copy()
    d["sleeper_id"] = d.sleeper_id.astype(str)
    d = d[d.groupby("sleeper_id").team.transform("nunique") == 1]
    if d.team.nunique() != 32:
        raise ValueError(f"Need all Week 1 rosters for {year}")
    return dict(zip(d.sleeper_id, d.team))


def pair_status(pairs, clubs):
    if not pairs or any(clubs[a] is None or clubs[b] is None for a, b in pairs):
        return None
    return "yes" if any(clubs[a] == clubs[b] for a, b in pairs) else "no"


def build(picks, clubs):
    def at(pos):
        return np.flatnonzero(picks == pos).tolist()

    def timing(pos):
        matches = at(pos)
        if not matches:
            return None
        return "early" if matches[0] < 4 else "late" if matches[0] >= 8 else "middle"

    def unit(pos):
        matches = at(pos)
        if not matches:
            return "skip"
        return "final_two" if matches[0] >= len(picks) - 2 else "earlier"

    rbs = at(RB)
    qbs = at(QB)
    n = sum(i < 5 for i in rbs)
    rb5 = (
        "zero"
        if not n
        else ("hero" if rbs[0] < 2 else "delayed")
        if n == 1
        else "two"
        if n == 2
        else "robust"
    )
    rows = dict(rb5=rb5, qb=timing(QB), te=timing(TE), defense=unit(DST), kicker=unit(K))
    for name, partners in [("stack", at(WR) + at(TE)), ("wr_stack", at(WR))]:
        pairs = [(i, j) for i in qbs[:1] for j in partners]
        rows[name] = pair_status(pairs, clubs)
        rows[name + "_n"] = len(pairs)
    pairs = [(i, j) for i in rbs[:2] for j in rbs if j >= i + 3]
    rows.update(
        rb_pair=pair_status(pairs, clubs),
        rb_pair_n=len(pairs),
        qb_round=qbs[0] + 1 if qbs else None,
        rb_round=rbs[0] + 1 if rbs else None,
    )
    for rnd, (backs, wide) in enumerate(
        zip(np.cumsum(picks == RB)[:16], np.cumsum(picks == WR)), 1
    ):
        rows[f"r{rnd}"] = f"{backs}RB_{wide}WR"
    return rows


def panel(rooms, root):
    teams = {y: week_one(root, y) for y in sorted({r.year for r in rooms})}
    out = []
    for key, r in enumerate(rooms):
        order = np.arange(len(r.picks)).reshape(-1, 12)
        order[1::2] = order[1::2, ::-1].copy()
        roster = r.picks[order]
        for seat, index in enumerate(order.T):
            picks = r.picks[index]
            clubs = [teams[r.year].get(r.ids[i]) for i in index]
            row = build(picks, clubs)
            for name, pos in [("kicker", K), ("defense", DST)]:
                if (roster == pos).any(axis=0).sum() < 9:
                    row[name] = None
            for name, pos in [("qb", QB), ("te", TE), ("kicker", K), ("defense", DST)]:
                indices = np.flatnonzero(picks == pos)
                if row[name] and len(indices):
                    i = indices[0]
                    row[name + "_identity"] = f"{r.year}-{r.ids[index[i]]}"
                    row[name + "_timing"] = len(picks) - i if pos in (K, DST) else i + 1
            row.update(
                room=key,
                seat=seat + 1,
                season=r.year,
                reception=r.points,
                pass_td=r.pass_td,
                z=r.z[seat],
                top6=100 * r.top[seat],
                first=f"{r.year}-{r.ids[index[0]]}",
                second=f"{r.year}-{r.ids[index[1]]}",
                skill=sum(p < 4 for p in picks),
                matched=sum(p < 4 and c is not None for p, c in zip(picks, clubs)),
            )
            out.append(row)
    return pd.DataFrame(out)


def residuals(d, keys, values):
    # Project out additive categorical fixed effects, including each room.
    codes = []
    start = 0
    for key in keys:
        code, levels = pd.factorize(d[key])
        if code.min() < 0:
            raise ValueError("Missing control")
        codes.append(code + start)
        start += len(levels)
    cols = np.column_stack(codes).ravel()
    rows = np.repeat(np.arange(len(d)), len(keys))
    x = csr_matrix((np.ones(len(cols)), (rows, cols)), shape=(len(d), start))
    result = []
    for v in values.T:
        fit = lsmr(x, v, atol=1e-10, btol=1e-10, maxiter=3000)
        if fit[1] not in (0, 1, 2, 4, 5):
            raise ValueError("Fixed effects failed to converge")
        result.append(v - x @ fit[0])
    return np.column_stack(result)


def contrast(d, feature, arm, baseline, stars=False, same_player=False):
    """Only rooms with both strategies contribute. Cluster errors by room."""
    both = d[d[feature].isin([arm, baseline])]
    d = both[both.groupby("room")[feature].transform("nunique") == 2]
    n = d.room.nunique()
    a = d[feature].eq(arm).to_numpy()
    info = dict(
        rooms=n,
        arm_n=int(a.sum()),
        base_n=int((~a).sum()),
        sparse=bool(n < 20 or min(a.sum(), (~a).sum()) < 30),
    )
    if n < 2:
        return info
    keys = ["room", "seat"]
    if feature in ("stack", "wr_stack", "rb_pair"):
        keys.extend([feature + "_n", "rb_round" if feature == "rb_pair" else "qb_round"])
    if stars:
        keys.extend(["first", "second"])
    if same_player:
        keys.append(feature + "_identity")
    vals = np.column_stack((a, d.z, d.top6)).astype(float)
    res = residuals(d, keys, vals)
    treatment = res[:, 0]
    den = treatment @ treatment
    if den < 1e-7:
        return info
    groups = pd.factorize(d.room)[0]
    for j, name in enumerate(["z", "top6_pp"], 1):
        beta = (treatment @ res[:, j]) / den
        error = res[:, j] - beta * treatment
        scores = np.bincount(groups, weights=treatment * error)
        se = np.sqrt((scores @ scores) * n / (n - 1)) / den
        info[name] = beta
        if not info["sparse"]:
            info[name + "_low"] = beta - 1.96 * se
            info[name + "_high"] = beta + 1.96 * se
    return info


def comparisons(frame):
    groups = [("all", frame)] + [(str(y), d) for y, d in frame.groupby("season")]
    for i in range(1, 13, 4):
        groups.append((f"seat_{i}_{i + 3}", frame[frame.seat.between(i, i + 3)]))
    for col in ("reception", "pass_td"):
        groups.extend((f"{col}_{v:g}", g) for v, g in frame.groupby(col))
    results = []
    for feature, (base, arms) in CONTRASTS.items():
        for arm in arms:
            checks = [("player_adjusted", frame)]
            if feature in ("qb", "te", "kicker", "defense") and arm != "skip":
                checks.append(("same_player", frame))
            for group, d in groups + checks:
                info = contrast(
                    d, feature, arm, base, group == "player_adjusted", group == "same_player"
                )
                results.append(dict(feature=feature, arm=arm, baseline=base, group=group, **info))
    return pd.DataFrame(results)


def allocations(d, rnd):
    key = f"r{rnd}"
    rows = d.dropna(subset=[key]).copy()
    rows["adjusted"] = rows.z - rows.groupby(["season", "seat"]).z.transform("mean")
    return (
        rows.groupby(key)
        .agg(
            teams=("seat", "size"),
            rooms=("room", "nunique"),
            adjusted_z=("adjusted", "mean"),
            top6_pct=("top6", "mean"),
        )
        .rename_axis("allocation")
        .reset_index()
    )


def choose(d, rnd, year):
    earlier = allocations(d[d.season < year], rnd)
    eligible = earlier[(earlier.teams >= 150) & (earlier.rooms >= 50)].copy()
    if eligible.empty:
        return None
    eligible[["rb", "wr"]] = eligible.allocation.str.extract(r"(\d+)RB_(\d+)WR").astype(int)
    return eligible.sort_values(["adjusted_z", "rb", "wr"], ascending=[False, True, True]).iloc[0]


def forward(d):
    out = []
    for year in range(2022, 2026):
        for rnd in range(1, 13):
            pick = choose(d, rnd, year)
            if pick is None:
                raise ValueError("No supported allocation")
            held = d[d.season == year].copy()
            held["chosen"] = held[f"r{rnd}"].eq(pick.allocation)
            out.append(
                dict(
                    year=year,
                    round=rnd,
                    allocation=pick.allocation,
                    train_n=pick.teams,
                    train_z=pick.adjusted_z,
                    **contrast(held, "chosen", True, False),
                )
            )
    return pd.DataFrame(out)


def timing(d):
    """Exploratory exact-round curve relative to one prespecified reference round."""
    results = []
    for feature in ("qb", "te", "defense", "kicker"):
        key = feature + "_timing"
        # Units count backward from the final pick. Skip is a separate contrast.
        base = 1 if feature in ("defense", "kicker") else 7
        for rnd in sorted(d[key].dropna().unique()):
            if rnd == base:
                continue
            r = contrast(d, key, rnd, base)
            results.append(dict(feature=feature, round=int(rnd), baseline=base, **r))
    return pd.DataFrame(results)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("rosters", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    rooms, _ = load(args.source)
    d = panel(rooms, args.rosters)
    coverage = (
        d.groupby("season")
        .agg(
            teams=("seat", "size"),
            skill=("skill", "sum"),
            matched=("matched", "sum"),
            stacks=("stack", "count"),
            wr_stacks=("wr_stack", "count"),
            rb_pairs=("rb_pair", "count"),
            defense=("defense", "count"),
            kicker=("kicker", "count"),
        )
        .reset_index()
    )
    cells = pd.concat([allocations(d, r).assign(round=r) for r in range(1, 17)])
    reports = dict(
        coverage=coverage,
        timing=timing(d),
        contrasts=comparisons(d),
        allocations=cells[cells.teams >= 30],
        forward=forward(d),
    )
    args.output.mkdir(parents=True, exist_ok=False)
    for name, report in reports.items():
        report.to_csv(args.output / f"construction_{name}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
