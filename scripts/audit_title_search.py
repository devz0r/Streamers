"""Separate pick instability, player values and season-model error in simulation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import copy, deepcopy
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import title_draft as td
from title_draft import fd

POLICIES = ("adp", "title", "triple")


def pick(odds):
    index = int(odds.argmax())
    return index if odds[index] - odds[0] >= 0.01 else 0


class Audit(td.Search):
    """Run the original search, then reuse its random streams for a paired budget check."""

    def __init__(self, pool, estimates, profile, mine, seed):
        super().__init__(pool, estimates, profile, mine, seed)
        self.repeats = [
            td.Search(pool, estimates, profile, mine, seed + offset)
            for offset in (1000000, 2000000)
        ]
        self.frozen = {}
        self.audit = []
        self.triple = False

    def compare(self, prefix, choices):
        searches = [self, *self.repeats]
        if self.triple:
            prior, options, states, odds = self.frozen[len(prefix)]
            if prior == prefix:
                if options != choices:
                    raise ValueError("Identical board changed options")
                return odds.mean(axis=0)
            # Resume each independent search at the corresponding turn.
            return np.mean(
                [rerun(s, rng, s.strength, prefix, choices) for s, rng in zip(searches, states)],
                axis=0,
            )
        states = [deepcopy(s.rng) for s in searches]
        odds = np.stack([td.Search.compare(s, prefix, choices) for s in searches])
        self.frozen[len(prefix)] = (prefix, choices, states, odds)
        a, b, c = map(pick, odds)
        row = dict(
            round=len(prefix) // self.n + 1,
            base=choices[0],
            choice=choices[a],
            switch=int(a != 0),
            agreement=((a == b) + (a == c)) / 2,
            unanimous=int(a == b == c),
            both_repeat=int(a == b == c and a != 0),
            in_sample=odds[0, a] - odds[0, 0],
            independent=(odds[1:, a] - odds[1:, 0]).mean(),
            retained=((b == a) + (c == a)) / 2 if a else np.nan,
        )
        if a:
            # Cross the availability patterns and remaining draws without changing either stream.
            for key, draws, values in [
                ("availability", states[0], searches[1].strength),
                ("completion", states[1], self.strength),
            ]:
                fresh = rerun(self, draws, values, prefix, choices)
                row[key] = int(pick(fresh) == a)
        self.audit.append(row)
        return odds[0]


def rerun(search, rng, strength, prefix, choices):
    clone = copy(search)
    clone.rng = deepcopy(rng)
    clone.strength = strength
    return td.Search.compare(clone, prefix, choices)


def actuals(data, estimates):
    # Labels only. data.points includes team units which are absent from estimates.
    weeks = {k: [] for k in estimates}
    for (w, pid), v in data.points.items():
        if pid in weeks and 1 <= w <= 17:
            weeks[pid].append(v)
    return {k: (sum(v) / max(1, len(v)), len(v) / 17) for k, v in weeks.items()}


def total(value):
    return value[0] * value[1] * 17


def player_errors(pool, ids, estimates, labels):
    rows = []
    for k in sorted(ids):
        pos, prices, _ = pool[k]
        predicted = total(estimates[k])
        actual = total(labels[k])
        rows.append(
            dict(
                pos=pos,
                early=prices.mean() <= 60,
                forecast=predicted,
                actual=actual,
                absolute=abs(predicted - actual),
                weeks_error=17 * abs(estimates[k][1] - labels[k][1]),
                missing=int(labels[k][1] == 0),
            )
        )
    return rows


def score_switches(audit, pool, estimates, labels):
    for row in audit:
        base, choice = row.pop("base"), row.pop("choice")
        if row["switch"] and base in estimates and pool[base][0] == pool[choice][0]:
            row["expected_gap"] = total(estimates[choice]) - total(estimates[base])
            row["realized_gap"] = total(labels[choice]) - total(labels[base])
    return audit


def room_forecast(search, ids, units, seed):
    rng = np.random.default_rng([seed, 389])
    n = search.n
    strength = np.array([search.strength(team) for team in ids])
    bonus = np.array([sum(search.units[k] for k in pair) for pair in units])
    tally = np.zeros(n)
    for _ in range(8):
        schedule = np.empty((14, n), int)
        seats = rng.permutation(n)
        for w, a, b in fd.dr.lr.round_robin(n, 14):
            schedule[w - 1, seats[a]] = seats[b]
            schedule[w - 1, seats[b]] = seats[a]
        noise = rng.normal(0, 24, (256, 17, n)) + rng.normal(0, 8, (256, 1, n))
        scores = noise + strength
        scores[:, 0] += bonus
        tally += np.bincount(td.champions(scores, schedule, search.fmt.reseed), minlength=n)
    return tally / tally.sum()


def grade_room(state, prob):
    final = state.results[-1]
    winner = max(
        map(int, final["teams"]), key=lambda i: (final["scores"][str(i)], -state.seeds.index(i))
    )
    n = len(prob)
    if not np.isclose(sum(prob), 1) or len(state.teams) != n:
        raise ValueError("Invalid championship forecast")
    target = np.eye(n)[winner]
    ranks = pd.Series(prob).rank()
    points = pd.Series([t.points_for for t in state.teams]).rank()
    return dict(
        brier=np.mean((prob - target) ** 2),
        flat=(n - 1) / n**2,
        winner_rank=n + 1 - ranks[winner],
        random_rank=(n + 1) / 2,
        correlation=ranks.corr(points),
        top_odds=prob.max(),
        top_won=target[prob == prob.max()].mean(),
    )


def run(task):
    folder, profile, year, pool, missing, estimates = task
    data = fd.inputs(folder, profile, year)
    dr = fd.dr
    dr.cr.lineup.use_profile(data.cfg)
    fmt = dr.lr.FORMATS[profile]
    players = [dr.PlayerRow(k, k, pos) for k, (pos, _, _) in pool.items() if pos in fd.SKILL]
    projected = {p.player_id for rows in data.rows.values() for p in rows}
    labels = actuals(data, estimates)
    results, choices, grades = [], [], []
    drafted = set()
    with patch.object(fd.nflverse, "games_frame", lambda cfg: data.games):
        for weight in (0.35, 0.65):
            for mine in range(fmt.n_teams):
                seed = year * 10000 + mine
                meta = dict(profile=profile, season=year, weight=weight, rep=0, seat=mine + 1)
                search = Audit(pool, estimates, profile, mine, seed)
                raters = {
                    name: td.Search(pool, values, profile, mine, seed + 3000000)
                    for name, values in [("prior", estimates), ("hindsight", labels)]
                }
                for policy in POLICIES:
                    search.triple = policy == "triple"
                    ids, units = fd.draft(
                        pool,
                        profile,
                        seed,
                        mine,
                        weight,
                        "adp",
                        choose=None if policy == "adp" else search,
                    )
                    if policy == "adp":
                        base = (ids, units)
                    if policy != "triple":
                        drafted.update(k for team in ids for k in team)
                    state = dr.cr.from_draft(players, fmt, seed, mine, ids)
                    dr.cr.check(state, len(ids[0]))
                    result = dr.season_result(state, data, mine, True, units)
                    results.append(
                        dict(
                            **meta,
                            policy=policy,
                            changed=(ids, units) != base,
                            unmapped=missing,
                            unmatched=sum(k not in projected for team in ids for k in team),
                            **result,
                        )
                    )
                    for model, rater in raters.items():
                        probs = room_forecast(rater, ids, units, seed)
                        grades.append(
                            dict(
                                **meta,
                                policy=policy,
                                model=model,
                                mine=probs[mine],
                                won=result["title"],
                                **grade_room(state, probs),
                            )
                        )
                choices.extend(
                    dict(**meta, **row)
                    for row in score_switches(search.audit, pool, estimates, labels)
                )
    errors = [
        dict(profile=profile, season=year, **row)
        for row in player_errors(pool, drafted, estimates, labels)
    ]
    return [pd.DataFrame(rows) for rows in (results, choices, grades, errors)]


def main():
    parser = argparse.ArgumentParser()
    for key in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    a.output.mkdir()
    tasks = td.study_tasks(a.public, a.root, a.status, a.weekly)
    with ProcessPoolExecutor(max_workers=4) as executor:
        for batch in executor.map(run, tasks):
            first = batch[0].iloc[0]
            for name, d in zip(("seats", "choices", "rooms", "players"), batch):
                d.to_csv(a.output / f"{name}-{first.profile}-{first.season}.csv", index=False)
            print(first.profile, first.season, flush=True)


if __name__ == "__main__":
    main()
