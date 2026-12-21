"""Walk-forward market calibration and same-position draft overrides."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import player_title as pt

fd = pt.fd
PHASES = ("1-5", "6-10", "11+")
MODELS = ("price", "player", "equal", "anchor")
POLICIES = ("adp", "local_player", "local_equal", "local_anchor", "guarded")


def phase(round_number):
    return PHASES[int(round_number > 5) + int(round_number > 10)]


def pooled(position, stage, fit):
    """Pool each cell toward both marginal fits. fit(empty, parent) returns parent."""
    grand = fit(None, None, 0.0, 1)
    by_pos = fit(position, None, grand, 1)
    by_stage = fit(None, stage, grand, 1)
    return fit(position, stage, (by_pos + by_stage) / 2, 2)


def subset(d, pos, stage):
    if pos is not None:
        d = d[d.position == pos]
    if stage is not None:
        d = d[d.phase == stage]
    return d


def weight(history, pos, stage, endpoint):
    """Penalized slope of observed minus market on player minus market."""
    if history.empty:
        return 0.0, 0
    data = history[history[endpoint].notna()]
    scale = {"weeks": 2, "ppg": 3}[endpoint]

    def fit(p, g, parent, mult):
        d = subset(data, p, g)
        x = d["player_" + endpoint] - d["price_" + endpoint]
        y = d[endpoint] - d["price_" + endpoint]
        penalty = 50 * mult * scale**2
        return float(np.clip((x @ y + parent * penalty) / (x @ x + penalty), 0, 1))

    return pooled(pos, stage, fit), len(subset(data, pos, stage))


def penalty(history, pos, stage):
    """Each selected player-season has one vote within the fitted group."""
    if history.empty:
        return None, 0

    def observations(p, g):
        return subset(history, p, g).groupby(["season", "pick"]).optimism.mean()

    def fit(p, g, parent, mult):
        d = observations(p, g)
        prior = 20 * mult
        return (d.sum() + prior * parent) / (len(d) + prior)

    return max(0.0, pooled(pos, stage, fit)), len(observations(pos, stage))


def parameters(history, proposals, profile, year):
    past = history[(history.profile == profile) & (history.year < year)]
    prior = proposals[(proposals.profile == profile) & (proposals.season < year)]
    rows = []
    for pos in fd.SKILL:
        for stage in PHASES:
            a, n = weight(past, pos, stage, "weeks")
            b, m = weight(past, pos, stage, "ppg")
            cost, k = penalty(prior, pos, stage)
            rows.append(
                dict(
                    profile=profile,
                    season=year,
                    position=pos,
                    phase=stage,
                    week_weight=a,
                    rate_weight=b,
                    players=n,
                    played=m,
                    penalty=cost,
                    proposers=k,
                )
            )
    return pd.DataFrame(rows)


def blend(frame, params):
    """One profile and year, one row per player. Parameters use ADP phase."""
    d = frame.merge(
        params[["position", "phase", "week_weight", "rate_weight"]],
        on=["position", "phase"],
        how="left",
        validate="m:1",
    )
    if d[["week_weight", "rate_weight"]].isna().any().any():
        raise ValueError("Unknown calibration cell")
    for endpoint, w in [("weeks", d.week_weight), ("ppg", d.rate_weight)]:
        a, b = d["price_" + endpoint], d["player_" + endpoint]
        d["equal_" + endpoint] = (a + b) / 2
        d["anchor_" + endpoint] = a + w * (b - a)
    for model in MODELS:
        if model in ("anchor", "equal"):
            d[model + "_weeks"] = d[model + "_weeks"].clip(0, 16)
        d[model] = d[model + "_weeks"] * d[model + "_ppg"]
    return d


class Selector:
    def __init__(self, frame, params, profile):
        self.n = fd.dr.lr.FORMATS[profile].n_teams
        # No historical outcomes or private opponent preferences enter the selector.
        self.values = frame.set_index("pid")[[*MODELS, "adp"]].to_dict("index")
        self.cost = params.set_index(["position", "phase"]).penalty.to_dict()

    def decide(self, policy, base, available, pos, rd):
        if policy == "adp":
            return base
        scores = self.values
        model = "anchor" if policy == "guarded" else policy.removeprefix("local_")
        best = max(available, key=lambda k: scores[k][model])

        def gain(method):
            return scores[best][method] - scores[base][method]

        if gain(model) <= 1e-9:
            return base
        if policy == "guarded":
            cost = self.cost[pos, phase(rd)]
            if pd.isna(cost) or gain("anchor") <= cost or gain("player") <= gain("price"):
                return base
        return best

    def candidates(self, prefix, base, order, pos):
        taken = set(prefix)
        ceiling = self.values[base]["adp"] + self.n
        return [k for k in order[pos] if k not in taken and self.values[k]["adp"] <= ceiling]

    def choose(self, policy, prefix, base, options, order):
        if base not in self.values:
            return base
        pos = next(p for p, k in options.items() if k == base)
        return self.decide(
            policy, base, self.candidates(prefix, base, order, pos), pos, len(prefix) // self.n + 1
        )

    def factory(self, policy, seed, mine):
        return partial(self.choose, policy)


def fixed_boards(pool, profile, year, selector):
    """Advance ADP regardless of the counterfactual choices."""
    records = []
    for rep in range(3):
        for weight in (0.35, 0.65):
            for mine in range(selector.n):

                def record(prefix, base, options, order, *, rep=rep, weight=weight, mine=mine):
                    pos = pool[base][0]
                    if pos in fd.SKILL:
                        rd = len(prefix) // selector.n + 1
                        group = selector.candidates(prefix, base, order, pos)
                        for method in POLICIES:
                            pick = selector.decide(method, base, group, pos, rd)
                            records.append(
                                (
                                    profile,
                                    year,
                                    rep,
                                    weight,
                                    mine + 1,
                                    rd,
                                    pos,
                                    phase(rd),
                                    base,
                                    method,
                                    pick,
                                )
                            )
                    return base

                fd.draft(
                    pool,
                    profile,
                    year * 10000 + rep * 100 + mine,
                    mine,
                    weight,
                    "adp",
                    choose=record,
                )
    return pd.DataFrame(
        records,
        columns=[
            "profile",
            "season",
            "rep",
            "weight",
            "seat",
            "round",
            "position",
            "phase",
            "base",
            "policy",
            "pick",
        ],
    )


def run(job):
    weekly, profile, year, pool, missing, selector = job
    policies = {p: partial(selector.factory, p) for p in POLICIES}
    return fd.run((weekly, profile, year, pool, missing, 3), policies)


def build(public, root, status, weekly):
    rooms, _ = fd.load(public)
    years = range(2021, 2026)
    tasks = pt.td.study_tasks(public, root, status, weekly, years=years)
    pools = {y: fd.market(rooms, y, root, status, {})[0] for y in range(2020, 2026)}
    work = []
    coefficients = []
    decisions = []
    frames = []
    for profile, fmt in fd.dr.lr.FORMATS.items():
        stats = {y: pt.production(root, y, profile) for y in range(2019, 2026)}
        panel = pd.concat(
            [pt.cohort(pool, root, status, y, stats[y - 1], stats[y]) for y, pool in pools.items()],
            ignore_index=True,
        )
        history = pd.DataFrame(columns=["profile", "year"])
        proposals = pd.DataFrame(columns=["profile", "season"])
        for year in years:
            (job,) = [j for j in tasks if j[1:3] == (profile, year)]
            price = job[-1]
            d = pt.forecast(panel, year).rename(columns={"mean": "player_ppg", "price": "adp"})
            d["profile"] = profile
            d["phase"] = d.adp.map(lambda x, n=fmt.n_teams: phase(np.ceil(x / n)))
            d["player_weeks"] = 17 * d.prob
            d["price_ppg"] = [price[k][0] for k in d.pid]
            d["price_weeks"] = [17 * price[k][1] for k in d.pid]
            params = parameters(history, proposals, profile, year)
            d = blend(d, params)
            selector = Selector(d, params, profile)
            turns = fixed_boards(job[3], profile, year, selector)
            # Only after selection, grade proposals for future years.
            proposed = turns[(turns.policy == "local_anchor") & (turns.pick != turns.base)].copy()
            error = d.set_index("pid").eval("anchor - points")
            proposed["optimism"] = proposed.pick.map(error) - proposed.base.map(error)
            proposals = (
                proposed if proposals.empty else pd.concat([proposals, proposed], ignore_index=True)
            )
            history = d if history.empty else pd.concat([history, d], ignore_index=True)
            if year in fd.YEARS:
                work.append((*job[:-1], selector))
                coefficients.append(params)
                decisions.append(turns)
                frames.append(d)
    return work, pd.concat(coefficients), pd.concat(decisions), pd.concat(frames)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("public", "root", "status", "weekly", "output"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    a.output.mkdir()
    work, weights, turns, grades = build(a.public, a.root, a.status, a.weekly)
    for name, d in dict(weights=weights, turns=turns, grades=grades).items():
        d.to_parquet(a.output / f"{name}.parquet", index=False)
    with ProcessPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(run, work))
    pd.DataFrame([r for batch in results for r in batch]).to_csv(
        a.output / "seats.csv", index=False, float_format="%.6f"
    )


if __name__ == "__main__":
    main()
