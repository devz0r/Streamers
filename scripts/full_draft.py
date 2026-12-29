"""Synthetic full snake and season replay on reference-market prices."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from grade_championship import YEARS, inputs, nflverse
from market_replay import boards, prices, roles
from public_drafts import load

from streamer.roster import draft_replay as dr
from streamer.roster.draft_opponents import POSITIONS, seat
from streamer.teams import CURRENT_TEAMS, normalize_team

POLICIES = ("adp", "roster", "scarcity", "blend")
SKILL = tuple(dr.lr.NEEDS)


def market(rooms, year, root, status, values):
    refs = [r for r in rooms if r.reference and r.year == year]
    table = prices(refs, year, [])
    ids = (
        pd.read_csv(root / "ids.csv", dtype=str, usecols=["gsis_id", "sleeper_id"])
        .dropna()
        .drop_duplicates()
    )
    ids = (
        ids[~ids.sleeper_id.duplicated(False) & ~ids.gsis_id.duplicated(False)]
        .set_index("sleeper_id")
        .gsis_id
    )
    july = pd.read_csv(status / f"{year}.csv", dtype=str, usecols=["team", "sleeper_id"]).dropna()
    clubs = (
        july[~july.sleeper_id.duplicated(False)].set_index("sleeper_id").team.replace(roles.ALIASES)
    )
    positions = {}
    for r in refs:
        for sid, pos in zip(r.ids, r.picks):
            positions.setdefault(sid, set()).add(POSITIONS[pos])
    pool = {}
    missing = 0
    for sid in table.index:
        if len(positions[sid]) != 1:
            missing += 1
            continue
        pos = next(iter(positions[sid]))
        if pos in SKILL:
            pid = ids.get(sid)
        else:
            team = normalize_team(sid) if pos == "DST" else clubs.get(sid)
            pid = f"{pos}:{team}" if team in CURRENT_TEAMS else None
        if not pid:
            missing += 1
            continue
        row = table.loc[sid].to_numpy(float)
        value = values.get(sid)
        if pid in pool:
            if pos != "K":
                raise ValueError("Duplicate player")
            row = np.minimum(row, pool[pid][1])
        pool[pid] = (pos, row, value)
    return pool, missing


def legal(counts, remaining):
    need = {p: max(0, n - counts[p]) for p, n in dr.lr.NEEDS.items()}
    if sum(need.values()) > remaining:
        raise ValueError("Infeasible roster")
    return [
        p
        for p in SKILL
        if counts[p] < dr.lr.CAPS[p] and (need[p] or remaining > sum(need.values()))
    ]


def penalty(pos, c, flex):
    if c[pos] < dr.lr.NEEDS[pos]:
        return 0
    if pos in ("QB", "TE"):
        return 36
    return 12 if sum(max(0, c[p] - dr.lr.NEEDS[p]) for p in ("RB", "WR")) >= flex else 0


def leaders(order, used, allowed):
    return {p: next(pid for pid in order[p] if pid not in used) for p in allowed}


def next_prices(i, n, rounds, counts, used, order, price, flex):
    """Forecast opponents' next picks without access to their private preferences."""
    stop = (i // n + 2) * n - 1 - i % n
    gone = used.copy()
    rosters = [c.copy() for c in counts]
    for j in range(i + 1, min(stop, rounds * n)):
        c = rosters[seat(j, n)]
        best = leaders(order, gone, legal(c, rounds - j // n))
        p = min(best, key=lambda p: price[best[p]] + penalty(p, c, flex))
        c[p] += 1
        gone.add(best[p])
    return gone


def draft(pool, profile, seed, mine, weight, policy, choose=None, qb_from=None):
    fmt = dr.lr.FORMATS[profile]
    n = fmt.n_teams
    flex = fmt.slot_counts["FLEX"]
    rounds = sum(fmt.slot_counts.values()) + (7 if profile == "espn" else 5)
    if policy not in POLICIES or not 0 <= mine < n:
        raise ValueError("Invalid policy or seat")
    preferences, orders = preferences_for(pool, n, seed, mine, weight)
    return complete(
        pool, n, rounds, flex, mine, policy, preferences, orders, choose=choose, qb_from=qb_from
    )


def preferences_for(pool, n, seed, mine, weight):
    price = {pid: row.mean() for pid, (_, row, _) in pool.items()}
    rng = np.random.default_rng(seed)
    preferences = []
    for t in range(n):
        ref = rng.integers(len(next(iter(pool.values()))[1]))
        preferences.append(
            price
            if t == mine
            else {
                pid: (1 - weight) * price[pid] + weight * row[ref]
                for pid, (_, row, _) in pool.items()
            }
        )
    orders = [
        {
            p: sorted(
                [pid for pid, x in pool.items() if x[0] == p], key=lambda pid: (pref[pid], pid)
            )
            for p in POSITIONS
        }
        for pref in preferences
    ]
    return preferences, orders


def complete(
    pool, n, rounds, flex, mine, policy, preferences, orders, forced=(), choose=None, qb_from=None
):
    """`qb_from` gives each opponent the round, counted from 0, of its first quarterback."""
    price = preferences[mine]
    taken = []
    used = set()
    counts = [Counter() for _ in range(n)]
    ids = [[] for _ in range(n)]
    units = [{} for _ in range(n)]
    for i in range((rounds + 2) * n):
        t = seat(i, n)
        c = counts[t]
        remaining = rounds - i // n
        order = orders[t]
        pref = preferences[t]
        if i < len(forced):
            pid = forced[i]
            p = pool[pid][0]
            if (
                pid in used
                or (remaining > 0 and p not in legal(c, remaining))
                or (remaining <= 0 and (p not in dr.lr.UNIT_SLOTS or c[p]))
            ):
                raise ValueError("Invalid forced pick")
        elif remaining <= 0:
            options = leaders(order, used, [p for p in dr.lr.UNIT_SLOTS if not c[p]])
            p = min(options, key=lambda p: pref[options[p]])
            pid = options[p]
        else:
            options = leaders(order, used, legal(c, remaining))
            scores = {
                p: pref[k] + (0 if t == mine and policy == "adp" else penalty(p, c, flex))
                for p, k in options.items()
            }
            if qb_from is not None and t != mine and not c["QB"] and "QB" in scores:
                scores["QB"] = -np.inf if i // n >= qb_from[t] else np.inf
            if t == mine and policy in ("scarcity", "blend") and remaining > 1:
                future = next_prices(i, n, rounds, counts, used, order, price, flex)
                for p, k in leaders(order, future, options).items():
                    scores[p] -= min(24, (price[k] - price[options[p]]) / 2)
            p = min(scores, key=scores.get)
            pid = options[p]
            if t == mine and policy == "blend" and p in ("RB", "WR") and pool[pid][2] is not None:
                pid = max(
                    (
                        k
                        for k in order[p]
                        if k not in used and price[k] <= price[pid] + 12 and pool[k][2] is not None
                    ),
                    key=lambda k: pool[k][2],
                )
        if choose is not None and t == mine and i >= len(forced):
            pid = choose(tuple(taken), pid, options, order)
            p = pool[pid][0]
            if p not in options or pid in used:
                raise ValueError("Invalid proposed pick")
        taken.append(pid)
        if remaining <= 0:
            units[t][p] = pid
        else:
            ids[t].append(pid)
        used.add(pid)
        c[p] += 1
    if len(used) != n * (rounds + 2):
        raise ValueError("Duplicate selection")
    return ids, [[u[p] for p in dr.lr.UNIT_SLOTS] for u in units]


def run(task, selectors=None):
    folder, profile, year, pool, missing, repeats = task
    data = inputs(folder, profile, year)
    dr.cr.lineup.use_profile(data.cfg)
    fmt = dr.lr.FORMATS[profile]
    players = [dr.PlayerRow(k, k, pos) for k, (pos, _, _) in pool.items() if pos in SKILL]
    projected = {p.player_id for rows in data.rows.values() for p in rows}
    results = []
    with patch.object(nflverse, "games_frame", lambda cfg: data.games):
        for weight in (0.35, 0.65):
            for rep in range(repeats):
                for mine in range(fmt.n_teams):
                    seed = year * 10000 + rep * 100 + mine
                    cache = {}
                    for policy in POLICIES if selectors is None else selectors:
                        choose = None
                        if selectors is not None and policy != "adp":
                            choose = selectors[policy](seed, mine)
                        ids, units = draft(
                            pool,
                            profile,
                            seed,
                            mine,
                            weight,
                            "adp" if choose is not None else policy,
                            choose=choose,
                        )
                        key = tuple(tuple(v) for v in ids + units)
                        if policy == "adp":
                            base = key
                        if key not in cache:
                            state = dr.cr.from_draft(players, fmt, seed, mine, ids)
                            dr.cr.check(state, len(ids[0]))
                            cache[key] = dr.season_result(state, data, mine, True, units)
                        results.append(
                            dict(
                                profile=profile,
                                season=year,
                                weight=weight,
                                rep=rep,
                                seat=mine + 1,
                                policy=policy,
                                changed=key != base,
                                unmapped=missing,
                                unmatched=sum(k not in projected for roster in ids for k in roster),
                                **cache[key],
                            )
                        )
    return results


def summarize(d, policies=POLICIES):
    keys = ["profile", "season", "weight", "rep", "seat"]
    if (
        set(d.policy) != set(policies)
        or d.duplicated(keys + ["policy"]).any()
        or not d.groupby(keys).size().eq(len(policies)).all()
    ):
        raise ValueError("Unpaired policy")
    d = d.merge(d[d.policy == "adp"], on=keys, suffixes=("", "_base"), validate="m:1")
    for field in ["wins", "points", "made", "bye", "title"]:
        d["delta_" + field] = d[field] - d[field + "_base"]
        if d.loc[~d.changed, "delta_" + field].ne(0).any():
            raise ValueError("Unchanged draft diverged")
    d["gain"] = d.delta_title.gt(0)
    d["loss"] = d.delta_title.lt(0)
    d = pd.concat([d, d.assign(season="all")])
    d = pd.concat([d, d.assign(weight="all")])
    return d.groupby(["profile", "season", "weight", "policy"], as_index=False).agg(
        n=("seat", "size"),
        changed=("changed", "sum"),
        points=("points", "mean"),
        wins=("wins", "mean"),
        playoffs=("made", "sum"),
        byes=("bye", "sum"),
        finals=("final", "sum"),
        titles=("title", "sum"),
        gains=("gain", "sum"),
        losses=("loss", "sum"),
        delta_points=("delta_points", "mean"),
        delta_wins=("delta_wins", "mean"),
        delta_playoffs=("delta_made", "sum"),
        delta_byes=("delta_bye", "sum"),
        unmatched=("unmatched", "mean"),
        unmapped=("unmapped", "mean"),
    )


def write_reports(d, output):
    report = summarize(d)
    output.mkdir()
    report.to_csv(output / "full_draft_summary.csv", index=False, float_format="%.5f")
    for label, subset in (("primary", d[d.rep == 0]), ("additional", d[d.rep > 0])):
        if not subset.empty:
            summarize(subset).to_csv(
                output / f"full_draft_{label}.csv", index=False, float_format="%.5f"
            )
    d.to_csv(output / "full_draft_seats.csv", index=False, float_format="%.6f")


def main():
    ap = argparse.ArgumentParser()
    for arg in ("public", "root", "status", "weekly", "output"):
        ap.add_argument(arg, type=Path)
    ap.add_argument("--repeats", type=int, default=1)
    a = ap.parse_args()
    if a.repeats < 1 or a.output.exists():
        ap.error("Need positive repeats and new output directory")
    data, frames = roles.study_inputs(a.root, a.status)
    rooms, _ = load(a.public)
    market_tables = {y: prices(rooms, y, f.sleeper_id) for y, f in frames.items()}
    forecasts = boards(roles.panel_for(frames, data, 1), market_tables, {})
    tasks = []
    for y in YEARS:
        pool, missing = market(rooms, y, a.root, a.status, forecasts[y].blend.to_dict())
        for profile in dr.lr.FORMATS:
            tasks.append((a.weekly, profile, y, pool, missing, a.repeats))
    with ProcessPoolExecutor(max_workers=4) as executor:
        d = pd.DataFrame([row for batch in executor.map(run, tasks) for row in batch])
    write_reports(d, a.output)


if __name__ == "__main__":
    main()
