"""Retrospective market experiment. Export only aggregates."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import preseason_roles as roles
from draft_pick_replay import turns
from public_drafts import load

POS = ("RB", "WR")
MODELS = ("role", "market", "blend", "lower")
COLS = roles.NEW + ["adp", "log_pick", "frequency", "platform"]


def prices(rooms, year, ids):
    refs = [r for r in rooms if r.year == year and r.reference]
    if not refs:
        raise ValueError("No independent reference rooms")
    all_ids = sorted(set(ids).union(*(r.ids for r in refs)))
    picks = np.array(
        [
            pd.Series(range(1, len(r.ids) + 1), index=r.ids)
            .reindex(all_ids, fill_value=181)
            .clip(upper=181)
            .values
            for r in refs
        ]
    )
    return pd.DataFrame(picks.T, index=all_ids)


def ranks(path):
    d = pd.read_csv(path, dtype={"sleeper_id": str})
    if (
        d.empty
        or d[["year", "as_of", "sleeper_id", "rank"]].isna().any().any()
        or d.duplicated(["year", "sleeper_id"]).any()
    ):
        raise ValueError("Incomplete or ambiguous ranks")
    for y, g in d.groupby("year"):
        ts = pd.Timestamp(g.as_of.iloc[0])
        if (
            g.as_of.nunique() != 1
            or ts.tz is None
            or not pd.Timestamp(f"{y}-01-01", tz="America/New_York")
            <= ts
            < pd.Timestamp(f"{y}-08-01", tz="America/New_York")
            or not np.isfinite(g["rank"]).all()
            or (g["rank"] <= 0).any()
        ):
            raise ValueError("Invalid preseason rank snapshot")
    return d.set_index(["year", "sleeper_id"])["rank"].to_dict()


def intervals(previous, current):
    result = current.copy()
    for early, g in current.groupby(current.adp <= 60):
        sample = previous[(previous.adp <= 60) == early]
        if len(sample) < 30:
            sample = previous
        lo, hi = np.quantile(sample.target - sample.blend, [0.1, 0.9])
        result.loc[g.index, "lower"] = np.maximum(0, g.blend + lo)
        result.loc[g.index, "upper"] = np.maximum(0, g.blend + hi)
    return result


def boards(panel, markets, archived):
    parts = []
    for y, g in panel.groupby("year"):
        m = markets[y]
        adp = m.mean(axis=1)
        g = g.copy()
        g["adp"] = g.sleeper_id.map(adp)
        g["log_pick"] = np.log(g.adp)
        g["frequency"] = g.sleeper_id.map((m < 181).mean(axis=1))
        order = adp.rank(method="average").clip(upper=181)
        g["archived"] = [archived.get((y, s), np.nan) for s in g.sleeper_id]
        g["platform"] = g.archived.fillna(g.sleeper_id.map(order)).clip(upper=181)
        parts.append(g)
    d = pd.concat(parts)
    outputs = {}
    for y in range(2021, 2026):
        mask = d.year == y
        for key, cols in [("role", roles.NEW), ("blend", COLS)]:
            d.loc[mask, key] = roles.forecast(d, y, cols, "target")
        if y >= 2022:
            b = intervals(d[(d.year >= 2021) & (d.year < y)], d[mask])
            b["market"] = -b.adp
            outputs[y] = b.set_index("sleeper_id")
    return outputs


def survival(table, board, i, stop):
    """Condition on being passed at this pick, including undrafted cases."""
    if stop == i + 1:
        return dict.fromkeys(board.index, (1.0, 1.0))
    m = table.loc[board.index].to_numpy()
    risk = (m > i + 1).sum(axis=1)
    live = (m > stop).sum(axis=1)
    result = {}
    for pos in POS:
        ix = np.flatnonzero(board.position.values == pos)
        group = ix[np.argsort(board.adp.values[ix])]
        # Pool by position and market price tier for the given snake gap.
        for tier in np.split(group, [12, 24, 36, 60]):
            if not len(tier):
                continue
            base = live[tier].sum() / max(1, risk[tier].sum())
            for k in tier:
                result[board.index[k]] = (base, (live[k] + 5 * base) / (risk[k] + 5))
    return result


def cost(points, probs):
    left = 1.0
    expected = 0.0
    for value, p in zip(points[:-1], probs[:-1]):
        expected += value * left * p
        left *= 1 - p
    return points[0] - expected - left * points[-1]


def propose(order, values, prob, prefix):
    gone = set(prefix)
    plans = {}
    for model in MODELS:
        picks = [[sid for sid in order[model][p] if sid not in gone][:4] for p in POS]
        if any(len(a) < 4 for a in picks):
            raise ValueError("Insufficient candidates")
        side = int(np.argmax([values[model][a[0]] for a in picks]))
        plans[model] = (picks, side)
    picks = plans["blend"][0]
    drop = [cost([values["blend"][s] for s in a], [prob[s][1] for s in a]) for a in picks]
    plans["wait"] = (picks, int(np.argmax(drop)))
    return plans


def logged(plans, own, gap, points):
    if any(own in a for lists, _ in plans.values() for a in lists):
        return "own", {}
    out = {}
    for key, (lists, side) in plans.items():
        first = lists[side][0]
        second = next((sid for sid in lists[1 - side] if sid not in gap), None)
        if second is None:
            return "empty", {}
        out[key] = points[first] + points[second]
        out[key + "_ids"] = (first, second)
    return "ok", out


def replay(rooms, markets, by_rate):
    errors, rows = [], []
    for (y, rate), board in by_rate.items():
        values = board[list(MODELS)].to_dict()
        order = {
            key: {
                p: sorted(g.index, key=lambda s: (-values[key][s], s))
                for p, g in board.groupby("position")
            }
            for key in MODELS
        }
        probs = {i: survival(markets[y], board, i, 95 - i) for i in range(36, 48)}
        points = board.target.to_dict()
        adp = board.adp.to_dict()
        for room, r in enumerate(rooms):
            if r.year != y or r.reference or r.points != rate:
                continue
            for i, stop in turns(r.picks):
                plans = propose(order, values, probs[i], r.ids[:i])
                gap = set(r.ids[i + 1 : stop])
                own = r.ids[i]
                for pos, candidates in zip(POS, plans["blend"][0]):
                    for s in candidates:
                        if s == own:
                            continue
                        base, p = probs[i][s]
                        alive = float(s not in gap)
                        errors.append(
                            dict(
                                year=y,
                                room=room,
                                pos=pos,
                                sid=s,
                                alive=alive,
                                forecast=p,
                                pooled=(base - alive) ** 2,
                                cutoff=(float(adp[s] > stop) - alive) ** 2,
                                brier=(p - alive) ** 2,
                            )
                        )
                reason, grades = logged(plans, own, gap, points)
                rows.append(dict(year=y, room=room, reason=reason, **grades))
    return pd.DataFrame(rows), pd.DataFrame(errors)


def dependence(d, key, baseline):
    delta = d[key] - d[baseline]
    involved = pd.concat([d[k + "_ids"].explode() for k in [key, baseline]])
    links = pd.DataFrame(dict(idx=involved.index, player=involved.values)).drop_duplicates()
    means = delta.groupby(d.room).mean()
    # Remove every paired decision involving a player on either path.
    links["room"] = d.room.loc[links.idx].values
    links["delta"] = delta.loc[links.idx].values
    removed = links.groupby(["player", "room"]).delta.agg(["sum", "size"]).reset_index()
    totals = delta.groupby(d.room).agg(["sum", "size"])
    full = totals.loc[removed.room].reset_index(drop=True)
    remain = (full["sum"] - removed["sum"]) / (full["size"] - removed["size"])
    diff = remain.fillna(0) - means.loc[removed.room].values
    sensitivity = (means.sum() + diff.groupby(removed.player).sum()) / (
        len(means) - remain.isna().groupby(removed.player).sum()
    )
    first = d[key + "_ids"].str[0].value_counts(normalize=True)
    return dict(
        unique_first=len(first),
        largest_share=first.max(),
        effective_first=1 / (first**2).sum(),
        players=len(sensitivity),
        loo_min=sensitivity.min(),
        loo_max=sensitivity.max(),
    )


def summarize(rows, errors, boards, markets):
    outcomes, quality, availability = [], [], []
    allboards = pd.concat([b for (y, r), b in boards.items() if r == 1])
    for y in [2022, 2023, 2024, 2025, "all"]:

        def select(d, y=y):
            return d if y == "all" else d[d.year == y]

        b = select(allboards)
        for label, g in [("all", b), ("top60", b[b.adp <= 60])]:
            quality.append(
                dict(
                    year=y,
                    group=label,
                    n=len(g),
                    archived=g.archived.count(),
                    role_mae=(g.role - g.target).abs().mean(),
                    blend_mae=(g.blend - g.target).abs().mean(),
                    coverage=g.target.between(g.lower, g.upper).mean(),
                    width=(g.upper - g.lower).mean(),
                )
            )
        for pos, g in select(errors).groupby("pos"):
            means = (
                g.groupby("room")[["pooled", "cutoff", "brier", "alive", "forecast"]].mean().mean()
            )
            balanced = g.groupby("sid")[["pooled", "brier"]].mean().mean()
            availability.append(
                dict(
                    year=y,
                    pos=pos,
                    cases=len(g),
                    players=g.sid.nunique(),
                    player_pooled=balanced.pooled,
                    player_brier=balanced.brier,
                    rooms=g.room.nunique(),
                    **means,
                )
            )
        part = select(rows)
        d = part[part.reason == "ok"]
        for key in (*MODELS, "wait"):
            baseline = "role" if key in ("market", "blend", "role") else "blend"
            avg = d.groupby("room")[[*MODELS, "wait"]].mean().mean()
            outcomes.append(
                dict(
                    year=y,
                    model=key,
                    baseline=baseline,
                    reference_rooms=sum(
                        v.shape[1] for k, v in markets.items() if k >= 2022 and y in ("all", k)
                    ),
                    eligible=len(part),
                    own=(part.reason == "own").sum(),
                    empty=(part.reason == "empty").sum(),
                    turns=len(d),
                    rooms=d.room.nunique(),
                    points=avg[key],
                    delta=avg[key] - avg[baseline],
                    vs_market=avg[key] - avg.market,
                    **dependence(d, key, baseline),
                )
            )
    return dict(pairs=outcomes, projections=quality, survival=availability)


def main():
    ap = argparse.ArgumentParser()
    for key in ("public", "root", "status", "output"):
        ap.add_argument(key, type=Path)
    ap.add_argument("--ranks", type=Path)
    args = ap.parse_args()
    archived = ranks(args.ranks) if args.ranks else {}
    data, frames = roles.study_inputs(args.root, args.status)
    rooms, _ = load(args.public)
    markets = {y: prices(rooms, y, f.sleeper_id) for y, f in frames.items()}
    by_rate = {}
    for rate in sorted({r.points for r in rooms}):
        for y, b in boards(roles.panel_for(frames, data, rate), markets, archived).items():
            by_rate[y, rate] = b
    rows, errors = replay(rooms, markets, by_rate)
    reports = summarize(rows, errors, by_rate, markets)
    args.output.mkdir(exist_ok=False)
    for key, records in reports.items():
        pd.DataFrame(records).to_csv(
            args.output / f"market_{key}.csv", index=False, float_format="%.6f"
        )


if __name__ == "__main__":
    main()
