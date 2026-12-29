"""Does knowing when each Yahoo opponent takes a quarterback add to drafting by ADP?

Offline research only. Reads the owner's private habit table, writes no names. `run` gives each
simulated opponent a first-quarterback round and compares quarterback timing rules that know
nothing, the league's habit, each team's habit, or the actual round.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from math import erf, sqrt
from pathlib import Path
from unittest.mock import patch

import draft_scoring_market as ds
import long_replay as lr
import numpy as np
import pandas as pd
import rank_draft as rd

fd = lr.fd
PROFILE = "yahoo"
RULES = ("adp", "league", "habits", "oracle")
PLANS = ("adp", "plan-league", "plan-habits", "plan-oracle")
STATES, DRAFTS = 32, 20


def habits(table, season):
    """Mean first-quarterback round, its spread, and each current opponent's (shift, spread).

    Shifts are shrunk toward zero by how repeatable teams are, then centred on this league.
    """
    q = table.set_index(["owner", "year"]).first_qb_round
    z = q - q.groupby("year").transform("mean")
    n = z.groupby("owner").size()
    many = z[z.index.get_level_values("owner").isin(n[n > 1].index)]
    within = ((many - many.groupby("owner").transform("mean")) ** 2).sum() / (n[n > 1] - 1).sum()
    between = max(z.var() - within, 0.01)
    now = z.xs(season, level="year").index
    count, mean = n[now].to_numpy(), z.groupby("owner").mean()[now].to_numpy()
    shift = mean * count * between / (count * between + within)
    left = 1 / (1 / between + count / within)
    shift = shift - shift.mean()
    middle = q.groupby("year").mean().mean()
    return middle, sqrt(within + between), list(zip(shift, np.sqrt(within + left)))


def below(x, mean, spread):
    return 0.5 * (1 + erf((x - mean) / (spread * sqrt(2))))


def taken(turns, mean, spread):
    """Chance that a team still without a quarterback takes one in `turns`, rounds from 0.

    A draw T means round ceil(T) counted from 1, so round r is reached once T <= r + 1.
    """
    if not turns:
        return 0.0
    start, stop = below(turns[0], mean, spread), below(turns[-1] + 1, mean, spread)
    return 1.0 if start > 0.999 else (stop - start) / (1 - start)


def counts(chances):
    """Distribution of how many of several independent events happen."""
    out = np.ones(1)
    for p in chances:
        out = np.convolve(out, [1 - p, p])
    return out


class Timing:
    """ADP, except that the first quarterback waits, or goes now, by expected points."""

    def __init__(self, pool, price, beliefs, n, rounds, mine):
        self.pool, self.beliefs, self.n, self.rounds, self.mine = pool, beliefs, n, rounds, mine
        self.value = {k: 17 * mu * prob for k, (mu, prob) in price.items()}
        self.adp = {k: v[1].mean() for k, v in pool.items()}

    def __call__(self, prefix, base, options, order):
        i, n = len(prefix), self.n
        gap = 2 * (n - 1 - i % n)
        mine = [k for j, k in enumerate(prefix) if fd.seat(j, n) == self.mine]
        others = [p for p in options if p != "QB"]
        if (
            i // n >= self.rounds - 1
            or not gap
            or "QB" not in options
            or not others
            or any(self.pool[k][0] == "QB" for k in mine)
        ):
            return base
        used = set(prefix)
        armed = {fd.seat(j, n) for j, k in enumerate(prefix) if self.pool[k][0] == "QB"}
        turns = {}
        for j in range(i + 1, i + 1 + gap):
            turns.setdefault(fd.seat(j, n), []).append(j // n)
        gone = counts([taken(r, *self.beliefs[t]) for t, r in turns.items() if t not in armed])
        passers = [k for k in order["QB"] if k not in used]
        later_qb = sum(p * self.value[passers[m]] for m, p in enumerate(gone))
        # The other pick stays at the position ADP would take, so both orders fill the same slots.
        now = min((options[p] for p in others), key=self.adp.get)
        rest = sorted((k for k in self.adp if k not in used), key=self.adp.get)
        rest = [k for k in rest if self.pool[k][0] in others]
        lost = set(rest[1 : 1 + round(gap - gone @ np.arange(len(gone)))])
        same = self.pool[now][0]
        next_other = next((k for k in order[same] if k not in used | lost | {now}), None)
        quarterback = self.value[passers[0]] + self.value.get(next_other, 0)
        waiting = self.value[now] + later_qb
        return passers[0] if quarterback > waiting else now


class Plan:
    """Choose the turn for the first quarterback that gives the best whole expected lineup.

    `Timing` looks one turn ahead and assumes players go in price order. This plays the rest of
    the draft against sampled opponents, who stray from price as much as the real ones do.
    """

    def __init__(self, room, beliefs, seed, mine, weight):
        self.room, self.beliefs, self.mine, self.weight = room, beliefs, mine, weight
        self.seed = seed

    def round_for(self, rng, seat, last):
        """Sampled first-quarterback round, given that none came by round `last`."""
        mean, spread = self.beliefs[seat]
        for _ in range(100):
            r = max(0, int(np.ceil(rng.normal(mean, spread))) - 1)
            if r > last:
                return r
        return last + 1

    def __call__(self, prefix, base, options, order):
        room, i, n = self.room, len(prefix), self.room.n
        pool = room.pool
        mine = [k for j, k in enumerate(prefix) if fd.seat(j, n) == self.mine]
        others = [p for p in options if p != "QB"]
        if (
            i // n >= room.rounds - 1
            or "QB" not in options
            or not others
            or any(pool[k][0] == "QB" for k in mine)
        ):
            return base
        armed = {fd.seat(j, n) for j, k in enumerate(prefix) if pool[k][0] == "QB"}
        last = {fd.seat(j, n): j // n for j in range(i)}
        # Every rule sees the same sampled opponents, so only its beliefs differ.
        rng = np.random.default_rng([self.seed, i, 41])
        totals = np.zeros(room.rounds - i // n)
        for _ in range(DRAFTS):
            refs = rng.integers(room.refs, size=n)
            due = {
                t: 0 if t in armed else self.round_for(rng, t, last.get(t, -1))
                for t in self.beliefs
            }
            views = [room.view(None if t == self.mine else refs[t], self.weight) for t in range(n)]
            passers, picks = [], []

            def wait(_, base, options, order, passers=passers, picks=picks):
                if len(passers) >= len(totals):
                    return base
                passers.append(options.get("QB"))
                rest = [options[p] for p in options if p != "QB"]
                picks.append(min(rest, key=room.adp.get) if rest else None)
                return picks[-1] or options["QB"]

            fd.complete(
                pool,
                n,
                room.rounds,
                room.flex,
                self.mine,
                "adp",
                [v[0] for v in views],
                [v[1] for v in views],
                forced=prefix,
                choose=wait,
                qb_from=due,
            )
            for m, passer in enumerate(passers):
                roster = mine + [k for j, k in enumerate(picks) if j != m and k]
                totals[m] += room.lineup((*roster, passer))
        if totals.argmax() == 0:
            return options["QB"]
        return min((options[p] for p in others), key=room.adp.get)


class Room:
    """Player prices, expected points and opponents' boards shared by every draft in a job."""

    def __init__(self, pool, price, n, rounds, flex):
        self.pool, self.n, self.rounds, self.flex = pool, n, rounds, flex
        self.adp = {k: v[1].mean() for k, v in pool.items()}
        self.refs = len(next(iter(pool.values()))[1])
        self.views = {}
        rng = np.random.default_rng(83)
        # Scoring per week in random availability states, with the same draws for every plan.
        self.states = {k: mu * (rng.random(STATES) < prob) for k, (mu, prob) in price.items()}

    def view(self, ref, weight):
        """One opponent's prices and order, as fd.preferences_for builds them."""
        if (ref, weight) not in self.views:
            pref = (
                self.adp
                if ref is None
                else {
                    k: (1 - weight) * self.adp[k] + weight * row[ref]
                    for k, (_, row, _) in self.pool.items()
                }
            )
            order = {p: [] for p in fd.POSITIONS}
            for k in sorted(pref, key=lambda k: (pref[k], k)):
                order[self.pool[k][0]].append(k)
            self.views[ref, weight] = pref, order
        return self.views[ref, weight]

    def lineup(self, roster):
        """Average weekly points of the starters, with waiver players filling gaps."""
        total, extra = 0, [np.full((self.flex, STATES), rd.FLOORS["RB"])]
        for pos, need in rd.NEEDS.items():
            own = [self.states[k] for k in roster if self.pool[k][0] == pos]
            stack = np.sort(np.vstack([np.full((need, STATES), rd.FLOORS[pos]), *own]), axis=0)
            total = total + stack[-need:].sum(0)
            if pos != "QB":
                extra.append(stack[:-need])
        return (total + np.sort(np.vstack(extra), axis=0)[-self.flex :].sum(0)).mean()


def setup(seed, seat, middle, spread, teams, n):
    """Opponents' habits and actual rounds for one room, then what each rule believes."""
    rng = np.random.default_rng([seed, 6011])
    seats = [t for t in range(n) if t != seat]
    known = dict(zip(seats, [teams[j] for j in rng.permutation(len(teams))]))
    actual = {t: rng.normal(middle + s, e) for t, (s, e) in known.items()}
    qb_from = {t: max(0, int(np.ceil(x)) - 1) for t, x in actual.items()}
    return qb_from, {
        "league": {t: (middle, spread) for t in seats},
        "habits": {t: (middle + s, e) for t, (s, e) in known.items()},
        "oracle": {t: (x, 1e-6) for t, x in actual.items()},
    }


def simulate(job):
    pool, year, rep = job["pool"], job["season"], job["rep"]
    price = job["model"][2]
    positions = {k: v[0] for k, v in pool.items() if v[0] in fd.SKILL}
    data = lr.inputs(fd.inputs, positions)(job["weekly"], PROFILE, year)
    fd.dr.cr.lineup.use_profile(data.cfg)
    fmt = fd.dr.lr.FORMATS[PROFILE]
    n = fmt.n_teams
    rounds, flex = sum(fmt.slot_counts.values()) + 5, fmt.slot_counts["FLEX"]
    room = Room(pool, price, n, rounds, flex)
    players = [fd.dr.PlayerRow(k, k, pos) for k, pos in positions.items()]
    results = []
    with patch.object(fd.nflverse, "games_frame", lambda cfg: data.games):
        for weight in (0.35, 0.65):
            for mine in range(n):
                seed = year * 10000 + rep * 100 + mine
                qb_from, beliefs = setup(seed, mine, *job["habits"], n)
                draft = partial(fd.draft, pool, PROFILE, seed, mine, weight, "adp")
                cache = {}
                for rule in job["policies"]:
                    choose = None
                    if rule != "adp":
                        belief = beliefs[rule.removeprefix("plan-")]
                        choose = (
                            Plan(room, belief, seed, mine, weight)
                            if rule in PLANS
                            else Timing(pool, price, belief, n, rounds, mine)
                        )
                    ids, units = draft(choose=choose, qb_from=qb_from)
                    key = tuple(map(tuple, ids + units))
                    if key not in cache:
                        state = fd.dr.cr.from_draft(players, fmt, seed, mine, ids)
                        scores, grades = ds.play(state, data, mine, units)
                        for name, shuffle in (("odds", True), ("dated_odds", False)):
                            rng = np.random.default_rng([seed, 40417])
                            odds = ds.title_odds(scores, rng, fmt.reseed, shuffle=shuffle)
                            grades[name] = odds[mine]
                        first = [k for k in ids[mine] if positions[k] == "QB"][0]
                        # Lineup strength at price, a far less noisy check than a replayed season.
                        grades["priced"] = room.lineup(ids[mine])
                        grades["qb_round"] = ids[mine].index(first) + 1
                        cache[key] = grades
                    results.append(
                        dict(
                            market="ffc",
                            profile=PROFILE,
                            season=year,
                            weight=weight,
                            rep=rep,
                            seat=mine + 1,
                            policy=rule,
                            room_qb=np.mean(list(qb_from.values())) + 1,
                            **cache[key],
                        )
                    )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("habits", "ffc", "root", "weekly", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--years", type=int, nargs="+", default=list(range(lr.SCORED, 2026)))
    parser.add_argument("--reps", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--league", type=int, default=2026, help="Season whose teams to use")
    parser.add_argument("--spread", type=float, default=4.0, help="Opponents' distance from ADP")
    parser.add_argument("--plan", action="store_true", help="Plan the whole draft")
    parser.add_argument("--workers", type=int, default=4)
    a = parser.parse_args()
    known = habits(pd.read_csv(a.habits), a.league)
    jobs, _, _ = lr.build(a.ffc, a.root, a.weekly, a.years, a.reps, PLANS if a.plan else RULES)
    jobs = [
        {**j, "pool": lr.loosen(j["pool"], a.spread), "habits": known}
        for j in jobs
        if j["profile"] == PROFILE
    ]
    with ProcessPoolExecutor(max_workers=a.workers) as executor:
        batches = list(executor.map(simulate, jobs))
    pd.DataFrame([r for b in batches for r in b]).to_csv(
        a.output, index=False, float_format="%.6f", mode="x"
    )


if __name__ == "__main__":
    main()
