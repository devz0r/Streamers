"""Repeat the draft policies on full-PPR reference drafts, graded on replayed title odds.

Offline research only. `run` writes one row per simulated seat and policy, `grade` compares them.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import market_anchor as ma
import numpy as np
import pandas as pd
import player_title as pt
import rank_draft as rd
import title_factors as tf
from scipy.stats import t as student

fd = pt.fd
dr = fd.dr
MARKETS = ("pooled", "ppr", "size")
SEARCH = "position+confirm"
LOCAL = ma.POLICIES[1:]
EXACT = ("exact", "exact_price")
SHARES = (0.1, 0.25, 0.5, 1.0)
HINDSIGHT = tuple(f"{rule}@{s}" for rule in ("pair", "local") for s in SHARES)
NOISY = tuple(f"{rule}~{s}" for rule in ("pair", "local") for s in (0.05, 0.1, 0.25, 0.5))
SCHEDULES = 400
KEYS = ["profile", "season", "weight", "rep", "seat"]
METRICS = ("odds", "dated_odds", "title", "made", "points")


def select_rooms(rooms, market):
    """Reference drafts for one market. `size` keeps mixed scoring at the full-PPR sample size."""
    refs = [r for r in rooms if r.reference]
    if market == "ppr":
        return [r for r in refs if r.points == 1]
    if market == "size":
        kept = []
        for y in sorted({r.year for r in refs}):
            pool = [r for r in refs if r.year == y]
            n = sum(r.points == 1 for r in pool)
            chosen = np.random.default_rng(y).permutation(len(pool))[:n]
            kept.extend(pool[i] for i in sorted(chosen))
        return kept
    if market != "pooled":
        raise ValueError(market)
    return refs


def settled_positions(original):
    """Drop names whose drafted position differs from their weekly one, which breaks roster caps.

    In 2022-25 this is Ty Montgomery alone. The pooled market keeps him to match the archive.
    """

    def market(rooms, year, root, status, values):
        pool, missing = original(rooms, year, root, status, values)
        stats = pd.read_parquet(
            root / f"player_stats_{year}.parquet", columns=["player_id", "position"]
        )
        listed = stats.drop_duplicates("player_id").set_index("player_id").position.to_dict()
        moved = {
            k
            for k, v in pool.items()
            if v[0] in fd.SKILL and listed.get(k, v[0]) in fd.SKILL and listed.get(k, v[0]) != v[0]
        }
        return {k: v for k, v in pool.items() if k not in moved}, missing

    return market


def title_odds(scores, schedule_rng, reseed, *, shuffle):
    """Average one league's weekly scores over random schedules, and optionally week orders."""
    n = scores.shape[1]
    rounds = np.empty((14, n), int)
    for w, a, b in dr.lr.round_robin(n, 14):
        rounds[w - 1, a], rounds[w - 1, b] = b, a
    seats = schedule_rng.permuted(np.tile(np.arange(n), (SCHEDULES, 1)), axis=1)
    weeks = np.tile(np.arange(17), (SCHEDULES, 1))
    if shuffle:
        weeks = schedule_rng.permuted(weeks, axis=1)
    # Relabel teams by seat, play the fixed round robin, then map the champion back.
    seated = scores[weeks[:, :, None], seats[:, None, :]]
    regular = seated[:, :14]
    against = np.take_along_axis(regular, rounds[None], axis=2)
    wins = (regular > against).sum(1) + 0.5 * (regular == against).sum(1)
    seeds = np.lexsort((-regular.sum(1), -wins), axis=1)[:, :6].T
    rows = np.arange(SCHEDULES)

    def winner(w, a, b):
        return np.where(seated[rows, w, a] >= seated[rows, w, b], a, b)

    one, two, three, four, five, six = seeds
    a, b = winner(14, three, six), winner(14, four, five)
    swap = (a == six) & reseed
    left = winner(15, one, np.where(swap, a, b))
    right = winner(15, two, np.where(swap, b, a))
    better = (seeds == left).argmax(0) < (seeds == right).argmax(0)
    champ = winner(16, np.where(better, left, right), np.where(better, right, left))
    return np.bincount(seats[rows, champ], minlength=n) / SCHEDULES


def play(state, data, mine, units):
    """The archived season replay, keeping every team's weekly score through Week 17."""
    cr, lr = dr.cr, dr.lr
    size = len(state.teams[0].roster)
    scores = np.empty((17, len(state.teams)))

    def week(s, w, bank):
        snap, pairs, active = cr.board(s, data.rows[w], w, data.year, data.cfg, data.bye)
        snap.bench_size = size - sum(snap.starting_slots.values())
        if bank and w == lr.REG_WEEKS + 1:
            s.seeds = cr.playoff_state(snap, data.cfg).seeds
            s.stats.update(made=int(mine in active), bye=int(mine in s.seeds[:2]))
        if w > 1:
            pool = {p.player_id: p for p in snap.free_agents}
            cr.coverage(snap, [i for i in s.order if i in active], pool)
            cr.clear(s, active, pool, snap.starting_slots, mine, None)
        cr.check(s, size)
        sides = cr.starters(snap, pairs, active, data.units[w], mine, False, 0, s.stats)
        if w == 1:
            dr.start_drafted_units(sides, data.units[w], units)
        if w <= lr.REG_WEEKS or not bank:
            for i, row in sides.items():
                scores[w - 1, i] = sum(data.points.get((w, p.player_id), 0.0) for p in row)
        if bank:
            cr.settle(s, w, pairs, sides, data.points, mine)

    for w in range(1, lr.REG_WEEKS + 1):
        week(state, w, True)
    everyone = deepcopy(state)
    for w in range(lr.REG_WEEKS + 1, lr.LAST_WEEK + 1):
        week(state, w, True)
    # Eliminated teams keep playing so any of them can be seeded under another schedule.
    alive = SimpleNamespace(opponents={}, bye_ids=[str(i) for i in range(len(state.teams))])
    with patch.object(cr, "playoff_state", lambda *a: alive):
        for w in range(lr.REG_WEEKS + 1, lr.LAST_WEEK + 1):
            week(everyone, w, False)
    team = state.teams[mine]
    if len(state.results) != 5 or team.wins + team.ties + team.losses != 14:
        raise ValueError("Unfinished replay")
    return scores, dict(
        wins=team.wins + team.ties / 2,
        points=team.points_for,
        **{k: state.stats[k] for k in ("made", "bye", "final", "title")},
    )


def hindsight(frame, share):
    """Remove a share of each forecast error. This needs the future: a yardstick, not a policy."""
    mu = frame.player_ppg + share * (frame.ppg.fillna(frame.player_ppg) - frame.player_ppg)
    prob = frame.prob + share * (frame.weeks.clip(upper=17) / 17 - frame.prob)
    return dict(zip(frame.pid, zip(mu, prob)))


def informed(frame, share, rng):
    """Forecast after a noisy signal that explains `share` of the remaining error variance."""
    out = []
    for forecast, actual in (
        (frame.player_ppg, frame.ppg.fillna(frame.player_ppg)),
        (frame.prob, frame.weeks.clip(upper=17) / 17),
    ):
        error = actual - forecast
        spread = error.groupby(frame.position).transform("std")
        noise = rng.normal(size=len(frame)) * spread
        out.append(forecast + share * error + np.sqrt(share * (1 - share)) * noise)
    return dict(zip(frame.pid, zip(out[0].clip(lower=0), out[1].clip(0, 1))))


def selectors(job, policies):
    """Policy -> function(seed, seat) giving a pick rule, or None for the built-in draft policies."""
    pool, profile, model, local, frame = (
        job[k] for k in ("pool", "profile", "model", "local", "frame")
    )
    out = {}
    board = rd.Board(pool, profile, model[0])
    for key in policies:
        if key in fd.POLICIES:
            out[key] = None
        elif key in rd.RULES:
            out[key] = partial(board.selector, key)
        elif key in LOCAL:
            out[key] = partial(local.factory, key)
        elif key in EXACT:
            from exact_draft import Planner

            out[key] = Planner(pool, profile, model[0 if key == "exact" else 2]).factory
        elif key == SEARCH:
            out[key] = partial(search, pool, model, profile)
        else:
            rule, share = key.replace("~", "@").split("@")
            if "~" in key:
                rng = np.random.default_rng([job["season"], job["rep"], 7])
                known = informed(frame, float(share), rng)
            else:
                known = hindsight(frame, float(share))
            if rule == "pair":
                out[key] = partial(rd.Board(pool, profile, known).selector, "pair")
            else:
                out[key] = partial(nearby, pool, dr.lr.FORMATS[profile].n_teams, known)
    return out


def search(pool, model, profile, seed, mine):
    return tf.Paired(pool, model, profile, mine, seed, arm=(False, True, True))


def nearby(pool, n, known, seed, mine):
    """Best forecast at ADP's position within one round of ADP's price, as in local_player."""

    def choose(prefix, base, options, order):
        if base not in known:
            return base
        taken = set(prefix)
        limit = pool[base][1].mean() + n
        names = [k for k in order[pool[base][0]] if k not in taken and pool[k][1].mean() <= limit]
        return max(names, key=lambda k: (known[k][0] * known[k][1], k == base))

    return choose


def simulate(job):
    profile, year, pool, rep = (job[k] for k in ("profile", "season", "pool", "rep"))
    data = fd.inputs(job["weekly"], profile, year)
    dr.cr.lineup.use_profile(data.cfg)
    fmt = dr.lr.FORMATS[profile]
    players = [dr.PlayerRow(k, k, pos) for k, (pos, _, _) in pool.items() if pos in fd.SKILL]
    rules = selectors(job, job["policies"])
    results = []
    with patch.object(fd.nflverse, "games_frame", lambda cfg: data.games):
        for weight in (0.35, 0.65):
            for mine in range(fmt.n_teams):
                seed = year * 10000 + rep * 100 + mine
                cache = {}
                for policy, rule in rules.items():
                    ids, units = fd.draft(
                        pool,
                        profile,
                        seed,
                        mine,
                        weight,
                        policy if rule is None else "adp",
                        choose=None if rule is None else rule(seed, mine),
                    )
                    key = tuple(map(tuple, ids + units))
                    if key not in cache:
                        state = dr.cr.from_draft(players, fmt, seed, mine, ids)
                        scores, grades = play(state, data, mine, units)
                        for name, shuffle in (("odds", True), ("dated_odds", False)):
                            rng = np.random.default_rng([seed, 40417])
                            grades[name] = title_odds(scores, rng, fmt.reseed, shuffle=shuffle)[
                                mine
                            ]
                        cache[key] = grades
                    results.append(
                        dict(
                            market=job["market"],
                            profile=profile,
                            season=year,
                            weight=weight,
                            rep=rep,
                            seat=mine + 1,
                            policy=policy,
                            **cache[key],
                        )
                    )
    return results


def build(paths, market, policies, reps):
    everyone, _ = fd.load(paths.public)
    rooms = select_rooms(everyone, market)
    eligible = fd.market if market == "pooled" else settled_positions(fd.market)
    with (
        patch.object(fd, "load", lambda folder: (rooms, None)),
        patch.object(fd, "market", eligible),
    ):
        local, _, _, frames = ma.build(paths.public, paths.root, paths.status, paths.weekly)
        models, _ = pt.tasks(
            paths.public, paths.root, paths.status, paths.weekly, include_price=True
        )
    data, inputs = fd.roles.study_inputs(paths.root, paths.status)
    tables = {y: fd.prices(rooms, y, f.sleeper_id) for y, f in inputs.items()}
    blends = fd.boards(fd.roles.panel_for(inputs, data, 1), tables, {})
    local = {j[1:3]: j[-1] for j in local}
    jobs = []
    for _, profile, year, _, _, model, _ in models:
        pool, _ = eligible(rooms, year, paths.root, paths.status, blends[year].blend.to_dict())
        frame = frames[(frames.profile == profile) & (frames.year == year)]
        for rep in reps:
            jobs.append(
                dict(
                    market=market,
                    profile=profile,
                    season=year,
                    rep=rep,
                    pool=pool,
                    model=model,
                    local=local[profile, year],
                    frame=frame,
                    weekly=paths.weekly,
                    policies=policies,
                )
            )
    return jobs


def contrast(d, baseline="adp"):
    """Paired differences. Seasons, not simulated seats, are the independent unit."""
    base = d[d.policy == baseline].drop(columns="policy")
    m = d.merge(base, on=["market", *KEYS], suffixes=("", "_base"), validate="m:1")
    m = pd.concat([m, m.assign(profile="both")])
    rows = []
    for (market, profile, policy), g in m.groupby(["market", "profile", "policy"]):
        row = dict(market=market, profile=profile, policy=policy, n=len(g))
        for key in METRICS:
            # Each format counts equally within a season.
            cells = (g[key] - g[key + "_base"]).groupby([g.season, g.profile]).mean()
            if profile == "both":
                cells = (
                    m[(m.market == market) & (m.policy == policy) & (m.profile != "both")]
                    .assign(gap=lambda x, key=key: x[key] - x[key + "_base"])
                    .groupby(["season", "profile"])
                    .gap.mean()
                )
            years = cells.groupby("season").mean()
            se = years.std(ddof=1) / np.sqrt(len(years))
            half = student.ppf(0.975, len(years) - 1) * se
            row.update(
                {
                    key: g[key].mean(),
                    "delta_" + key: years.mean(),
                    "low_" + key: years.mean() - half,
                    "high_" + key: years.mean() + half,
                    "up_" + key: int((years > 0).sum()),
                }
            )
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    for key in ("public", "root", "status", "weekly", "output"):
        r.add_argument(key, type=Path)
    r.add_argument("--market", choices=MARKETS, required=True)
    r.add_argument(
        "--set", choices=("main", "search", "exact", "hindsight", "noisy"), default="main"
    )
    r.add_argument("--reps", type=int, nargs="+", default=[0, 1, 2])
    r.add_argument("--workers", type=int, default=4)
    g = sub.add_parser("grade")
    g.add_argument("seats", type=Path, nargs="+")
    g.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    if a.command == "grade":
        d = pd.concat([pd.read_csv(p) for p in a.seats], ignore_index=True)
        d = d.drop_duplicates(["market", *KEYS, "policy"])
        contrast(d).to_csv(a.output, index=False, float_format="%.5f")
        return
    policies = {
        "main": (*fd.POLICIES, *rd.RULES, *LOCAL),
        "search": ("adp", SEARCH),
        "exact": ("adp", *EXACT),
        "hindsight": ("adp", *HINDSIGHT),
        "noisy": ("adp", *NOISY),
    }[a.set]
    jobs = build(a, a.market, policies, a.reps)
    with ProcessPoolExecutor(max_workers=a.workers) as executor:
        batches = list(executor.map(simulate, jobs))
    pd.DataFrame([r for b in batches for r in b]).to_csv(
        a.output, index=False, float_format="%.6f", mode="x"
    )


if __name__ == "__main__":
    main()
