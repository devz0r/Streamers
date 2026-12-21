"""Offline paired draft search. Historical outcomes are used only by the grader."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import full_draft as fd
import numpy as np
import pandas as pd

POLICIES = ("adp", "title")
DRAWS = 256
COMPLETIONS = 3


def estimate(pool, histories, year, profile):
    """Smooth previous player-season lines within position by draft price."""
    result = {}
    for pos in fd.SKILL:
        samples = []
        for y, (prior, stats) in histories.items():
            if y >= year:
                continue
            for pid, (p, row, _) in prior.items():
                if p != pos:
                    continue
                n, pts, td = stats.get(pid, (0, 0, 0))
                samples.append((row.mean(), n, pts + (2 * td if profile == "yahoo" else 0)))
        if not samples:
            raise ValueError("Missing prior position history")
        prices, weeks, points = np.array(samples).T
        for pid, (p, row, _) in pool.items():
            if p != pos:
                continue
            weights = np.exp(-0.5 * ((np.log1p(prices) - np.log1p(row.mean())) / 0.35) ** 2)
            weights /= weights.sum()
            active = weights @ weeks
            result[pid] = (float(weights @ points / max(active, 1)), min(1, active / 17))
    return result


def champions(scores, opponents, reseed):
    """scores: draw x 17 x team. Tied playoff scores go to the better seed."""
    regular = scores[:, :14]
    against = np.take_along_axis(regular, opponents[None], axis=2)
    wins = (regular > against).sum(1) + 0.5 * (regular == against).sum(1)
    seeds = np.lexsort((-regular.sum(1), -wins), axis=1)[:, :6].T
    rows = np.arange(len(scores))

    def winner(w, a, b):
        return np.where(scores[rows, w, a] >= scores[rows, w, b], a, b)

    one, two, three, four, five, six = seeds
    a = winner(14, three, six)
    b = winner(14, four, five)
    swap = (a == six) & reseed
    left = winner(15, one, np.where(swap, a, b))
    right = winner(15, two, np.where(swap, b, a))
    better = (seeds == left).argmax(0) < (seeds == right).argmax(0)
    return winner(16, np.where(better, left, right), np.where(better, right, left))


def lineup_means(pool, estimates, flex, rng):
    """Average over availability scenarios. Waiver floors proxy for uncovered slots."""
    keys = list(estimates)
    means, prob = np.array(list(estimates.values())).T
    active = rng.random((len(keys), 32)) < prob[:, None]
    values = dict(zip(keys, np.where(active, means[:, None], 0)))
    cache = {}
    floors = {"QB": 13, "RB": 6, "WR": 6, "TE": 5}

    def strength(roster):
        key = tuple(sorted(roster))
        if key not in cache:
            total = np.zeros(32)
            extra = []
            for pos, count in fd.dr.lr.NEEDS.items():
                stack = np.stack([values[pid] for pid in key if pool[pid][0] == pos])
                stack.sort(axis=0)
                total += np.maximum(stack[-count:], floors[pos]).sum(0)
                if pos != "QB":
                    extra.extend(stack[:-count])
            total += np.maximum(np.sort(extra, axis=0)[-flex:], 6).sum(0)
            cache[key] = total.mean()
        return cache[key]

    return strength


class Search:
    def __init__(self, pool, estimates, profile, mine, seed):
        self.pool = pool
        self.mine = mine
        self.fmt = fd.dr.lr.FORMATS[profile]
        self.n = self.fmt.n_teams
        self.flex = self.fmt.slot_counts["FLEX"]
        self.rounds = sum(self.fmt.slot_counts.values()) + (7 if profile == "espn" else 5)
        self.rng = np.random.default_rng([seed, 91271])
        self.strength = lineup_means(pool, estimates, self.flex, self.rng)
        self.traces = []
        self.units = {}
        for pos in fd.dr.lr.UNIT_SLOTS:
            ranked = sorted(
                (k for k, v in pool.items() if v[0] == pos), key=lambda k: pool[k][1].mean()
            )
            self.units.update({k: 1 - j / 16 for j, k in enumerate(ranked)})

    def noise(self):
        return self.rng.normal(0, 24, (DRAWS, 17, self.n)) + self.rng.normal(
            0, 8, (DRAWS, 1, self.n)
        )

    def compare(self, prefix, choices):
        wins = np.zeros(len(choices))
        for _ in range(COMPLETIONS):
            pref, orders = fd.preferences_for(
                self.pool, self.n, self.rng.integers(2**32), self.mine, 0.5
            )
            schedule = np.empty((14, self.n), int)
            seats = self.rng.permutation(self.n)
            for w, a, b in fd.dr.lr.round_robin(self.n, 14):
                schedule[w - 1, seats[a]] = seats[b]
                schedule[w - 1, seats[b]] = seats[a]
            noise = self.noise()
            for j, candidate in enumerate(choices):
                ids, units = fd.complete(
                    self.pool,
                    self.n,
                    self.rounds,
                    self.flex,
                    self.mine,
                    "adp",
                    pref,
                    orders,
                    forced=prefix + (candidate,),
                )
                scores = noise + np.stack([self.strength(team) for team in ids], axis=-1)
                scores[:, 0] += np.array([sum(self.units[k] for k in pair) for pair in units])
                wins[j] += np.count_nonzero(
                    champions(scores, schedule, self.fmt.reseed) == self.mine
                )
        return wins / (DRAWS * COMPLETIONS)

    def __call__(self, prefix, base, options, order):
        taken = set(prefix)
        pos = self.pool[base][0]
        choices = list(dict.fromkeys([base, *options.values()]))
        backup = next((k for k in order[pos] if k != base and k not in taken), None)
        if backup:
            choices.append(backup)
        odds = self.compare(prefix, choices)
        best = int(odds.argmax())
        use = best if odds[best] - odds[0] >= 0.01 else 0
        self.traces.append(
            dict(
                round=len(prefix) // self.n + 1,
                candidates=len(choices),
                switched=int(use != 0),
                adp=odds[0],
                chosen=odds[use],
                gain=odds[use] - odds[0],
            )
        )
        return choices[use]


def run(task, search_factory=Search, alternative="title"):
    folder, profile, year, pool, missing, estimates, rep = task
    data = fd.inputs(folder, profile, year)
    dr = fd.dr
    dr.cr.lineup.use_profile(data.cfg)
    fmt = dr.lr.FORMATS[profile]
    players = [dr.PlayerRow(k, k, pos) for k, (pos, _, _) in pool.items() if pos in fd.SKILL]
    projected = {p.player_id for rows in data.rows.values() for p in rows}
    results = []
    decisions = []
    with patch.object(fd.nflverse, "games_frame", lambda cfg: data.games):
        for weight in (0.35, 0.65):
            for mine in range(fmt.n_teams):
                seed = year * 10000 + rep * 100 + mine
                meta = dict(profile=profile, season=year, weight=weight, rep=rep, seat=mine + 1)
                search = search_factory(pool, estimates, profile, mine, seed)
                for policy in ("adp", alternative):
                    ids, units = fd.draft(
                        pool,
                        profile,
                        seed,
                        mine,
                        weight,
                        "adp",
                        choose=search if policy == alternative else None,
                    )
                    if policy == "adp":
                        base = (ids, units)
                    state = dr.cr.from_draft(players, fmt, seed, mine, ids)
                    dr.cr.check(state, len(ids[0]))
                    results.append(
                        dict(
                            **meta,
                            policy=policy,
                            changed=(ids, units) != base,
                            unmapped=missing,
                            unmatched=sum(k not in projected for roster in ids for k in roster),
                            **dr.season_result(state, data, mine, True, units),
                        )
                    )
                decisions.extend(dict(**meta, **r) for r in search.traces)
    return results, decisions


def study_tasks(public, root, status, weekly, *, years=fd.YEARS):
    rooms, _ = fd.load(public)
    fd.roles.pre.verify_games(root)
    histories = {}
    tasks = []
    for year in range(2020, 2026):
        pool, missing = fd.market(rooms, year, root, status, {})
        if year in years:
            for profile in fd.dr.lr.FORMATS:
                tasks.append(
                    (
                        weekly,
                        profile,
                        year,
                        pool,
                        missing,
                        estimate(pool, histories, year, profile),
                    )
                )
        stats = pd.read_parquet(root / f"player_stats_{year}.parquet")
        stats = stats[
            (stats.season == year) & stats.season_type.eq("REG") & stats.week.between(1, 17)
        ]
        grouped = stats.groupby("player_id").agg(
            n=("week", "nunique"), pts=("fantasy_points_ppr", "sum"), td=("passing_tds", "sum")
        )
        histories[year] = (pool, {k: (n, pts, td) for k, n, pts, td in grouped.itertuples()})
    return tasks


def main():
    parser = argparse.ArgumentParser()
    for key in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--additional", action="store_true")
    a = parser.parse_args()
    if a.output.exists():
        parser.error("Use a fresh directory")
    tasks = study_tasks(a.public, a.root, a.status, a.weekly)
    tasks = [(*task, rep) for task in tasks for rep in ((1, 2) if a.additional else (0,))]
    with ProcessPoolExecutor(max_workers=4) as executor:
        batches = list(executor.map(run, tasks))
    results = pd.DataFrame([x for rows, _ in batches for x in rows])
    decisions = pd.DataFrame([x for _, rows in batches for x in rows])
    summary = fd.summarize(results, POLICIES)
    diagnostics = decisions.groupby(["profile", "season", "weight", "round"], as_index=False).agg(
        picks=("seat", "size"),
        candidates=("candidates", "sum"),
        switched=("switched", "sum"),
        adp=("adp", "mean"),
        chosen=("chosen", "mean"),
        gain=("gain", "mean"),
    )
    a.output.mkdir()
    for key, d in [("seats", results), ("summary", summary), ("choices", diagnostics)]:
        d.to_csv(a.output / f"title_draft_{key}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
