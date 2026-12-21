"""Offline preseason forecasts and independently confirmed title search."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import title_draft as td

fd = td.fd
FEATURES = "price log_price frequency prior rate games carries targets late age rookie capital free".split()


def production(root, y, profile):
    d = pd.read_parquet(root / f"player_stats_{y}.parquet")
    d = d[(d.season == y) & d.season_type.eq("REG") & d.week.between(1, 17)].copy()
    d["points"] = d.fantasy_points_ppr + (2 if profile == "yahoo" else 0) * d.passing_tds
    d["late"] = (d.carries + d.targets) * d.week.ge(13)
    return d.groupby("player_id").agg(
        games=("week", "nunique"),
        prior=("points", "sum"),
        carries=("carries", "sum"),
        targets=("targets", "sum"),
        late=("late", "sum"),
    )


def cohort(pool, root, status, y, previous, current):
    d = pd.DataFrame(
        [
            dict(pid=k, position=p, price=row.mean(), frequency=(row < 181).mean())
            for k, (p, row, _) in pool.items()
            if p in fd.SKILL
        ]
    ).set_index("pid")
    d["log_price"] = np.log1p(d.price)
    d = d.join(previous)
    d["rate"] = d.prior / d.games
    roster = pd.read_parquet(root / f"rosters_weekly_{y - 1}.parquet")
    last = (
        roster[roster.game_type.eq("REG") & roster.week.between(1, 17)]
        .sort_values("week")
        .drop_duplicates("gsis_id", keep="last")
        .set_index("gsis_id")
    )
    draft = pd.read_parquet(root / "draft_picks.parquet")
    rook = draft[(draft.season == y) & draft.gsis_id.notna()].set_index("gsis_id")
    d["rookie"] = d.index.isin(rook.index)
    d["capital"] = np.log(300 / rook.pick)
    d["age"] = (
        (y - pd.to_datetime(last.birth_date, errors="coerce").dt.year)
        .reindex(d.index)
        .fillna(rook.age)
        .fillna(25)
    )
    july = (
        pd.read_csv(status / f"{y}.csv", usecols=["gsis_id", "team"], dtype=str)
        .dropna()
        .drop_duplicates("gsis_id", keep=False)
    )
    d["free"] = d.index.isin(july.loc[july.team.eq("FA"), "gsis_id"])
    d["year"] = y
    d = d.fillna(0)
    d["weeks"] = current.games.reindex(d.index, fill_value=0)
    d["points"] = current.prior.reindex(d.index, fill_value=0)
    d["ppg"] = d.points / d.weeks.replace(0, np.nan)
    return d.reset_index()


def forecast(panel, y):
    train = panel[panel.year < y]
    test = panel[panel.year == y].copy()

    def fit(rows, target):
        frame = pd.concat([rows.assign(target=target), test[["year", "position", *FEATURES]]])
        return fd.roles.pre.predict(frame, y, FEATURES)

    test["mean"] = fit(train[train.weeks > 0], train.ppg)
    test["prob"] = fit(train, train.weeks / 17).clip(upper=1)
    return test


def tasks(public, root, status, weekly, *, include_price=False):
    rooms, _ = fd.load(public)
    pools = {y: fd.market(rooms, y, root, status, {})[0] for y in range(2020, 2026)}
    jobs = td.study_tasks(public, root, status, weekly)
    errors = []
    work = []
    for profile in fd.dr.lr.FORMATS:
        stats = {y: production(root, y, profile) for y in range(2019, 2026)}
        panel = pd.concat(
            [cohort(pool, root, status, y, stats[y - 1], stats[y]) for y, pool in pools.items()],
            ignore_index=True,
        )
        past = []
        for y in range(2021, 2026):
            test = forecast(panel, y)
            if y in fd.YEARS:
                (job,) = [job for job in jobs if job[1:3] == (profile, y)]
                history = pd.concat(past)
                shocks = {
                    p: (v - v.mean()).to_numpy() for p, v in history.groupby("position").error
                }
                estimates = dict(zip(test.pid, zip(test["mean"], test.prob)))
                if set(estimates) != set(job[-1]):
                    raise ValueError("Different forecast cohorts")
                model = (estimates, shocks)
                if include_price:
                    model = (*model, job[-1])
                work.append((*job[:-1], model, 0))
                for method, values in [("price", job[-1]), ("player", estimates)]:
                    mu, prob = np.array([values[k] for k in test.pid]).T
                    errors.append(
                        test.assign(
                            profile=profile,
                            method=method,
                            projected=17 * mu * prob,
                            rate_error=(test.ppg - mu).abs(),
                            week_error=(test.weeks - 17 * prob).abs(),
                            points_error=(test.points - 17 * mu * prob).abs(),
                        )
                    )
            past.append(test.assign(error=test.ppg - test["mean"]).dropna(subset=["error"]))
    return sorted(work, key=lambda task: (task[2], task[1])), pd.concat(errors)


def lineup(pool, estimates, shocks, flex, rng, *, shock_rng=None):
    """Choose starters by forecasts before applying persistent scoring errors."""
    active = {k: rng.random(32) < prob for k, (_, prob) in estimates.items()}
    if shock_rng is not None:
        rng = shock_rng
    scores = {k: mu + rng.choice(shocks[pool[k][0]], td.DRAWS) for k, (mu, _) in estimates.items()}
    floors = {"QB": 13, "RB": 6, "WR": 6, "TE": 5}
    needs = fd.dr.lr.NEEDS
    cache = {}

    def strength(roster):
        key = tuple(sorted(roster))
        if key in cache:
            return cache[key]
        filled = {p: np.zeros(32, int) for p in needs}
        extra = np.zeros(32, int)
        total = np.full(td.DRAWS, float(sum(floors[p] * n for p, n in needs.items()) + 6 * flex))
        for k in sorted(key, key=lambda k: -estimates[k][0]):
            pos = pool[k][0]
            mu = estimates[k][0]
            if mu < floors[pos]:
                continue
            start = active[k] & (filled[pos] < needs[pos])
            filled[pos] += start
            total += start.mean() * (scores[k] - floors[pos])
            if pos != "QB" and mu >= 6:
                use = active[k] & ~start & (extra < flex)
                extra += use
                total += use.mean() * (scores[k] - 6)
        cache[key] = total[:, None]
        return cache[key]

    return strength


class PlayerSearch(td.Search):
    def __init__(self, pool, model, profile, mine, seed):
        estimates, shocks = model
        super().__init__(pool, estimates, profile, mine, seed)
        self.strength = lineup(pool, estimates, shocks, self.flex, self.rng)

    def noise(self):
        return self.rng.normal(0, 24, (td.DRAWS, 17, self.n))


class Confirmed(PlayerSearch):
    def __init__(self, pool, model, profile, mine, seed):
        super().__init__(pool, model, profile, mine, seed)
        self.check = PlayerSearch(pool, model, profile, mine, seed + 1000000)

    def compare(self, prefix, choices):
        odds = super().compare(prefix, choices)
        j = int(odds.argmax())
        self.proposal = odds[j] - odds[0]
        self.repeat = np.nan
        if self.proposal >= 0.01:
            a, b = self.check.compare(prefix, [choices[0], choices[j]])
            self.repeat = b - a
            if self.repeat < 0.01:
                return np.full_like(odds, odds[0])
        return odds

    def __call__(self, *args):
        choice = super().__call__(*args)
        self.traces[-1].update(proposal=self.proposal, repeat=self.repeat)
        return choice


def run(task):
    return td.run(task, Confirmed, "confirmed")


def reports(results, choices, errors, reference):
    def controls(d):
        keys = ["profile", "season", "weight", "rep", "seat"]
        return d[d.policy == "adp"].sort_values(keys).reset_index(drop=True)

    pd.testing.assert_frame_equal(controls(results), controls(reference), atol=1e-6, rtol=0)
    combined = pd.concat([results, reference[reference.policy == "title"]])
    summary = fd.summarize(combined, ("adp", "title", "confirmed"))
    errors = pd.concat([errors, errors.assign(position="all")])
    errors = pd.concat([errors, errors.assign(year="all")])
    grades = errors.groupby(["profile", "year", "position", "method"], as_index=False).agg(
        players=("pid", "size"),
        played=("ppg", "count"),
        ppg_mae=("rate_error", "mean"),
        weeks_mae=("week_error", "mean"),
        points_mae=("points_error", "mean"),
    )
    choices = pd.concat([choices, choices.assign(season="all")])
    checks = choices.groupby(["profile", "season"], as_index=False).agg(
        picks=("seat", "size"),
        proposed=("repeat", "count"),
        confirmed=("switched", "sum"),
        repeat_gain=("repeat", "mean"),
    )
    return dict(summary=summary, forecasts=grades, checks=checks, seats=results)


def main():
    parser = argparse.ArgumentParser()
    for key in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    jobs, errors = tasks(a.public, a.root, a.status, a.weekly)
    with ProcessPoolExecutor(max_workers=4) as executor:
        batches = list(executor.map(run, jobs))
    results = pd.DataFrame([r for rows, _ in batches for r in rows])
    choices = pd.DataFrame([r for _, rows in batches for r in rows])
    reference = pd.read_csv(
        Path(__file__).resolve().parents[1] / "reports/title_draft/primary/title_draft_seats.csv"
    )
    tables = reports(results, choices, errors, reference)
    a.output.mkdir()
    for key, table in tables.items():
        table.to_csv(a.output / f"{key}.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
