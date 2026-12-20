"""Paired R4/R5 research on public boards. No player-level outputs."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from public_drafts import load

from streamer.roster import draft_opponents as op

RB, WR = map(op.POSITIONS.index, ("RB", "WR"))
POSITIONS = (RB, WR)


def inputs(root, year):
    s = pd.read_parquet(root / f"player_stats_{year}.parquet")
    s = s[(s.season == year) & (s.season_type == "REG") & s.week.between(1, 17)]
    teams = s.groupby("week").team.nunique()
    if (
        len(teams) != 17
        or teams.min() < 24
        or s.team.nunique() != 32
        or s.duplicated(["week", "player_id"]).any()
        or s[["fantasy_points", "receptions"]].isna().any().any()
    ):
        raise ValueError("Incomplete or duplicate weekly feed")
    totals = s.groupby("player_id")[["fantasy_points", "receptions"]].sum()
    roster = pd.read_parquet(root / f"rosters_weekly_{year}.parquet")
    roster = roster[
        (roster.season == year) & (roster.game_type == "REG") & roster.week.between(1, 17)
    ]
    ids = roster[["gsis_id", "sleeper_id", "position"]].dropna().drop_duplicates()
    ids = ids[~ids.gsis_id.duplicated(False) & ~ids.sleeper_id.duplicated(False)]
    return totals, ids


def scores(totals, reception):
    return (totals.fantasy_points + totals.receptions * reception).to_dict()


def board(prior, reception):
    totals, ids = prior
    pts = scores(totals, reception)
    pool = {RB: [], WR: []}
    for gid, sid, pos in ids.itertuples(index=False, name=None):
        if pos in ("RB", "WR") and pts.get(gid, 0) > 0:
            pool[op.POSITIONS.index(pos)].append((str(sid), gid, pts[gid]))
    return {p: sorted(rows, key=lambda x: (-x[2], x[0])) for p, rows in pool.items()}


def candidates(pool, prefix):
    gone = set(prefix)
    return {p: [row for row in pool[p] if row[0] not in gone][:4] for p in POSITIONS}


def turns(picks):
    for i in range(36, 48):
        t = op.seat(i, 12)
        owned = picks[[t, 23 - t, 24 + t]]
        if (owned == RB).sum() == 1 and WR in owned:
            yield i, 48 + t


def train(rooms, boards, year):
    past = [r for r in rooms if r.year < year]
    model = op.fit_rooms([(r.picks, 12, r.rounds) for r in past], "needs")
    ranks = np.ones((2, 4))
    # A seat's fixed snake gap determines the number of intervening opponents.
    chance = np.ones((12, 2))
    counts = np.full((12, 2), 2.0)
    for r in past:
        if r.year < 2021:
            continue
        pool = boards[r.year, r.points]
        for i in range(36, 60):
            pos = r.picks[i]
            if pos in POSITIONS:
                options = candidates(pool, r.ids[:i])[pos]
                order = [x[0] for x in options[:3]]
                rank = order.index(r.ids[i]) if r.ids[i] in order else 3
                ranks[pos - 1, rank] += 1
        for i, stop in turns(r.picks):
            options = candidates(pool, r.ids[:i])
            for j, p in enumerate(POSITIONS):
                sid = options[p][0][0]
                if sid != r.ids[i]:
                    chance[i - 36, j] += sid not in r.ids[i + 1 : stop]
                    counts[i - 36, j] += 1
    return model, ranks[:, :3] / ranks.sum(1)[:, None], chance / counts


def fallback(hazards):
    """Distribution of the best remaining original rank after 0..22 opponents.

    Bit j indicates removal of original rank j. Later picks move up.
    Anything below the first three is represented by the rank-four floor.
    """
    matrix = np.zeros((8, 8))
    best = []
    for mask in range(8):
        live = [j for j in range(3) if not mask & (1 << j)]
        best.append(live[0] if live else 3)
        for j, prob in zip(live, hazards):
            matrix[mask, mask | (1 << j)] = prob
        matrix[mask, mask] = 1 - matrix[mask].sum()
    state = np.eye(8)[0]
    result = []
    for _ in range(23):
        result.append(state @ np.eye(4)[best])
        state = state @ matrix
    return np.array(result)


def decide(model, tables, prefix, rounds, options, seed):
    # Intervening seats act twice. Under needs, their probabilities
    # depend on their own earlier picks only. Both paths share these draws.
    draws = op.next_turn(model, 12, rounds, np.append(prefix, RB), draws=256, seed=seed)
    weights = np.stack([tables[j][draws[:, p]].mean(axis=0) for j, p in enumerate(POSITIONS)])
    values = np.array([[x[2] for x in options[p]] for p in POSITIONS])
    costs = values[:, 0] - (weights * values).sum(axis=1)
    return weights, int(np.argmax(costs)), int(np.argmax(values[:, 0]))


def pairs(values, weights):
    waiting = (weights * values).sum(axis=1)
    return values[:, 0] + waiting[::-1]


def grade(r, i, stop, options, weights, choice, greedy, base, actual):
    gone = set(r.ids[i + 1 : stop])
    items = [options[p] for p in POSITIONS]
    values = np.array([[actual.get(x[1], 0.0) for x in rows] for rows in items])
    totals = pairs(values, weights)
    results = dict(
        rb=totals[0],
        wr=totals[1],
        greedy=totals[greedy],
        policy=totals[choice],
        rb_first=int(choice == 0),
        changed=int(choice != greedy),
        absent=sum(x[1] not in actual for rows in items for x in rows),
    )
    for j, key in enumerate(("back", "wide")):
        sid = items[j][0][0]
        if sid != r.ids[i]:
            alive = float(sid not in gone)
            results[key + "_observed"] = alive
            results[key + "_forecast"] = weights[j, 0]
            results[key + "_brier"] = (weights[j, 0] - alive) ** 2
            results[key + "_base"] = (base[j] - alive) ** 2
    if all(r.ids[i] != x[0] for rows in items for x in rows):
        best = [next((k for k, x in enumerate(rows) if x[0] not in gone), None) for rows in items]
        if None not in best:
            logged = pairs(values, np.eye(4)[best])
            results.update(
                log_rb=logged[0],
                log_wr=logged[1],
                log_policy=logged[choice],
                log_greedy=logged[greedy],
                log_changed=int(choice != greedy),
            )
    return results


def verify_zeroes(root, year, missing):
    """Fail closed for missing outcome rows without independent evidence."""
    if not missing:
        return
    roster = pd.read_parquet(root / f"rosters_weekly_{year}.parquet")
    snaps = pd.read_parquet(root / f"snap_counts_{year}.parquet")
    snaps = snaps[(snaps.season == year) & (snaps.game_type == "REG") & snaps.week.between(1, 17)]
    if snaps.week.nunique() != 17 or snaps.team.nunique() != 32:
        raise ValueError("Incomplete snap feed")
    for gid in missing:
        player = roster[
            (roster.gsis_id == gid) & (roster.game_type == "REG") & roster.week.between(1, 17)
        ]
        if (
            player.week.nunique() < 16
            or set(player.status) != {"RES"}
            or player.pfr_id.nunique() != 1
            or snaps.loc[snaps.pfr_player_id.isin(player.pfr_id.dropna()), "offense_snaps"].sum()
            != 0
        ):
            raise ValueError("Unresolved player outcome")


def run(rooms, data, root):
    boards = {
        (y, rate): board(data[y - 1], rate)
        for y in range(2021, 2026)
        for rate in {r.points for r in rooms}
    }
    return replay(rooms, data, root, boards)


def replay(rooms, data, root, boards, track=False):
    rows = []
    for year in range(2022, 2026):
        missing = set()
        model, hazards, baseline = train(rooms, boards, year)
        tables = [fallback(h) for h in hazards]
        for index, r in enumerate(rooms):
            if r.year != year:
                continue
            actual = scores(data[year][0], r.points)
            for i, stop in turns(r.picks):
                options = candidates(boards[year, r.points], r.ids[:i])
                predictions = decide(model, tables, r.picks[:i], r.rounds, options, index * 100 + i)
                missing.update(
                    x[1] for values in options.values() for x in values if x[1] not in actual
                )
                results = grade(r, i, stop, options, *predictions, baseline[i - 36], actual)
                if track:
                    results["first_id"] = options[POSITIONS[predictions[2]]][0][1]
                rows.append(dict(year=year, room=index, pick=i, **results))
        verify_zeroes(root, year, missing)
    return pd.DataFrame(rows)


def summarize(d):
    rows = []
    for year, part in [*d.groupby("year"), ("all", d)]:
        for name, cols in [
            ("simulated", ["rb", "wr", "greedy", "policy", "changed", "rb_first", "absent"]),
            ("logged", ["log_rb", "log_wr", "log_greedy", "log_policy", "log_changed"]),
            *[
                (pos, [pos + "_" + k for k in ("observed", "forecast", "base", "brier")])
                for pos in ("back", "wide")
            ],
        ]:
            block = part.dropna(subset=cols)
            means = block.groupby("room")[cols].mean()
            row = dict(year=year, check=name, rooms=len(means), turns=len(block))
            if name in ("logged", "simulated"):
                diff = means.iloc[:, 3] - means.iloc[:, 2]
                row.update(zip(("rb", "wr", "greedy", "policy", "changed"), means.mean()))
                row.update(delta=diff.mean(), room_se=diff.sem())
                if name == "simulated":
                    row.update(
                        rb_first=means.rb_first.mean(), missing_slots=int(block.absent.sum())
                    )
            else:
                row.update(zip(("observed", "forecast", "base_brier", "brier"), means.mean()))
            rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("cache", "raw", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    rooms, _ = load(args.cache)
    data = {y: inputs(args.raw, y) for y in range(2020, 2026)}
    summarize(run(rooms, data, args.raw)).to_csv(
        args.output, index=False, float_format="%.6f", mode="x"
    )
