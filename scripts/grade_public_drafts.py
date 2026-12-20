"""Research diagnostics. Publish aggregate reports only."""

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

import grade_draft_opponents as grade
from public_drafts import load
from streamer.roster import draft_opponents as op


def split(rooms, year):
    return [r for r in rooms if r.year < year], [r for r in rooms if r.year == year]


def score(model, rooms):
    scores = []
    for r in rooms:
        target = r.picks
        band, held, recent = map(np.array, zip(*op.observations(target, 12, r.rounds)))
        probs = model.probabilities(band, held, recent)
        loss = -np.log(probs[np.arange(len(target)), target])
        brier = np.square(probs - np.eye(6)[target]).sum(axis=1)
        scores.append(
            dict(
                season=r.year,
                model=model.stage,
                reception=r.points,
                picks=len(target),
                logloss=loss.mean(),
                brier=brier.mean(),
            )
        )
    return pd.DataFrame(scores)


def train(rooms, stage):
    return op.fit_rooms([(r.picks, 12, r.rounds) for r in rooms], stage)


def fold(task):
    rooms, year = task
    prior, test = split(rooms, year)
    return pd.concat([score(train(prior, stage), test) for stage in op.STAGES])


def forward(rooms):
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=4) as pool:
        df = pd.concat(pool.map(fold, [(rooms, y) for y in range(2022, 2026)]))
    grouped = pd.concat([df, df.assign(reception="all")]).groupby(
        ["season", "model", "reception"], as_index=False
    )
    return grouped.agg(
        rooms=("picks", "size"),
        picks=("picks", "sum"),
        logloss=("logloss", "mean"),
        brier=("brier", "mean"),
    )


def write(df, folder, name):
    df.to_csv(folder / f"public_draft_{name}.csv", index=False, float_format="%.6f")


def contrasts(seats):
    """Within-room difference. Resample complete room contrasts for a sensitivity band."""
    metrics = ["z", "top6"]
    rates = seats.groupby(["season", "room", "group"])[metrics].mean().unstack()
    rng = np.random.default_rng(419)
    results = []
    for alt in ("both_depth", "qb_depth", "te_depth"):
        if alt not in rates.columns.levels[1] or "single" not in rates.columns.levels[1]:
            continue
        delta = (
            rates.xs("single", level="group", axis=1) - rates.xs(alt, level="group", axis=1)
        ).dropna()
        for season, part in [*delta.groupby(level="season"), ("all", delta)]:
            n = len(part)
            if not n:
                continue
            arr = part.to_numpy()
            averages = arr[rng.integers(n, size=(2000, n))].mean(axis=1)
            row = dict(season=season, alternative=alt, rooms=n)
            for i, key in enumerate(metrics):
                row[key] = arr[:, i].mean()
                if n >= 5:
                    row[key + "_lo"], row[key + "_hi"] = np.quantile(averages[:, i], [0.025, 0.975])
            results.append(row)
    return pd.DataFrame(results)


def behavior(rooms):
    """Separate descriptives from forecasting. Outcomes never enter training."""
    seats = []
    picks = []
    for index, room in enumerate(rooms):
        p = room.picks
        # Reshape by actual seat, reversing the order of each even round.
        matrix = p.reshape(-1, 12).copy()
        matrix[1::2] = matrix[1::2, ::-1]
        for seat, roster in enumerate(matrix.T):
            qb, te = (int((roster == j).sum()) for j in (0, 3))
            group = (
                "missing"
                if min(qb, te) == 0
                else "both_depth"
                if min(qb, te) >= 2
                else "qb_depth"
                if qb >= 2
                else "te_depth"
                if te >= 2
                else "single"
            )
            seats.append(
                dict(
                    room=index,
                    season=room.year,
                    reception=room.points,
                    pass_td=room.pass_td,
                    group=group,
                    z=room.z[seat],
                    top6=room.top[seat],
                    multi_qb=qb >= 2,
                    multi_te=te >= 2,
                )
            )
        for i, pos in enumerate(p):
            previous = matrix[: i // 12, op.seat(i, 12)]
            picks.append(
                dict(
                    season=room.year,
                    position=op.POSITIONS[pos],
                    round=i // 12 + 1,
                    backup=bool(pos in previous),
                    triple=i >= 2 and p[i - 2] == p[i - 1] == pos,
                )
            )
    seats = pd.DataFrame(seats)
    picks = pd.DataFrame(picks)
    strategy = (
        pd.concat([seats, seats.assign(season="all")])
        .groupby(["season", "group"], as_index=False)
        .agg(teams=("z", "size"), points_z=("z", "mean"), top6_rate=("top6", "mean"))
    )
    scoring = seats.groupby(["reception", "pass_td"], as_index=False).agg(
        teams=("z", "size"), multi_qb=("multi_qb", "mean"), multi_te=("multi_te", "mean")
    )
    by_round = picks.groupby(["position", "round"], as_index=False).agg(
        picks=("backup", "size"), later_picks=("backup", "sum"), triples=("triple", "sum")
    )
    return strategy, scoring, by_round, contrasts(seats)


def market(rooms):
    """Retrospective price dispersion against a disjoint same-season sample."""
    rows = []
    for year in range(2022, 2026):
        pool = [r for r in rooms if r.year == year]
        reference = [r for r in pool if r.reference]
        evaluation = [r for r in pool if not r.reference]
        sums = {}
        for r in reference:
            for i, (pid, p) in enumerate(zip(r.ids, r.picks), 1):
                if p < 4:
                    sums.setdefault((pid, p), []).append(i)
        for (pid, p), prices in sums.items():
            if len(prices) * 2 < len(reference):
                continue
            adp = np.mean(prices)
            for r in evaluation:
                if len(r.ids) < adp + 12:
                    continue
                n = r.ids.index(pid) + 1 if pid in r.ids else np.inf
                rows.append(
                    dict(
                        season=year,
                        position=op.POSITIONS[p],
                        reference=len(reference),
                        evaluation=len(evaluation),
                        early=n <= adp - 12,
                        late=n >= adp + 12,
                        undrafted=not np.isfinite(n),
                    )
                )
    frame = pd.DataFrame(rows)
    return frame.groupby(["season", "position"], as_index=False).agg(
        reference_rooms=("reference", "first"),
        test_rooms=("evaluation", "first"),
        opportunities=("early", "size"),
        early=("early", "sum"),
        late_or_undrafted=("late", "sum"),
        undrafted=("undrafted", "sum"),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    rooms, audit = load(args.data)
    args.output.mkdir(parents=True, exist_ok=False)
    write(audit, args.output, "audit")
    for name, df in zip(("strategy", "scoring", "rounds", "contrasts"), behavior(rooms)):
        write(df, args.output, name)
    write(market(rooms), args.output, "market")
    write(forward(rooms), args.output, "forward")
    if args.private:
        boards = {year: grade.prior_board(year - 1) for year in {r.year for r in rooms}}
        coverage = []
        for year, board in sorted(boards.items()):
            for j, position in enumerate(op.POSITIONS[:4]):
                ids = set(board[j])
                names = [
                    name
                    for r in rooms
                    if r.year == year
                    for name, p in zip(r.names, r.picks)
                    if p == j
                ]
                matched = sum(name in ids for name in names)
                if not matched:
                    raise ValueError("No historical matches for a skill position")
                coverage.append(
                    dict(season=year, position=position, picks=len(names), matched=matched)
                )
        write(pd.DataFrame(coverage), args.output, "coverage")
        test_board = grade.prior_board()
        scores, stats = [], []
        subsets = {
            "all": rooms,
            "ppr_units": [r for r in rooms if r.points == 1 and 4 in r.picks and 5 in r.picks],
        }
        for sample, subset in subsets.items():
            hazards = op.pooled_rates((boards[r.year], r.picks, r.names) for r in subset)
            for stage in op.STAGES:
                model = train(subset, stage)
                for league in grade.FORMATS:
                    private = grade.read(args.private / f"{league}.csv", league)
                    s, t = grade.evaluate(league, private, test_board, model, hazards)
                    scores.extend(dict(sample=sample, rooms=len(subset), **item) for item in s)
                    stats.extend(dict(sample=sample, rooms=len(subset), **item) for item in t)
        write(pd.DataFrame(scores), args.output, "transfer")
        write(pd.DataFrame(stats), args.output, "simulated")


if __name__ == "__main__":
    main()
