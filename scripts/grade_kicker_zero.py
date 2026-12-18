"""Offline weekly kicker replay. See DECISIONS.md for the frozen protocol.

Run with OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/grade_kicker_zero.py
after caching nflverse schedules and play-by-play for 2015 through 2025.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from streamer.actuals import kicker_game_lines
from streamer.config import get_config
from streamer.features.rolling import _decayed_prior
from streamer.features.team_week import build_team_week
from streamer.models.ledger import multipliers_for
from streamer.models.positions import KickerModel
from streamer.pipeline import resolve_starting_kickers
from streamer.scoring import FG_FEATURE_BUCKETS
from streamer.teams import normalize_team_series

KEY = ["season", "week", "game_id", "team"]
BUST = 5
YEARS = range(2015, 2026)


def validated_kicks(pbp, games):
    """Fail closed on a missing game, unfinished feed or unassigned attempt."""
    end = pbp.groupby("game_id").last().reindex(games.game_id)
    if not end["desc"].str.startswith("END GAME", na=False).all():
        raise ValueError("Missing terminal play-by-play")
    for side in ("home", "away"):
        if not np.array_equal(end[f"total_{side}_score"], games[f"{side}_score"]):
            raise ValueError("Schedule and play-by-play disagree")
    kicks = pbp.loc[(pbp.field_goal_attempt.eq(1) | pbp.extra_point_attempt.eq(1))
                    & ~pbp.aborted_play.fillna(0).eq(1)].copy()
    teams = games.set_index("game_id")
    valid = (kicks.posteam.eq(kicks.game_id.map(teams.home_team))
             | kicks.posteam.eq(kicks.game_id.map(teams.away_team)))
    if (not valid.fillna(False).all() or kicks.kicker_player_id.isna().any()
            or kicks.loc[kicks.field_goal_attempt.eq(1), "field_goal_result"].isna().any()
            or kicks.loc[kicks.extra_point_attempt.eq(1), "extra_point_result"].isna().any()):
        raise ValueError("Unattributed attempt or missing result")
    return kicks


def read_history(root):
    schedule = pd.read_parquet(root / "schedules.parquet")
    cols = """season week game_id play_id posteam play_type fixed_drive fixed_drive_result
              yardline_100 field_goal_attempt extra_point_attempt field_goal_result
              extra_point_result kicker_player_id kicker_player_name kick_distance
              aborted_play desc total_home_score total_away_score""".split()
    counts, attempts = [], []
    for year in YEARS:
        g = schedule.loc[schedule.season.eq(year) & schedule.game_type.eq("REG")
                         & schedule.home_score.notna() & schedule.away_score.notna()].copy()
        expected = 256 if year < 2021 else 271 if year == 2022 else 272
        if len(g) != expected or g.game_id.duplicated().any():
            raise ValueError(f"Incomplete schedule in {year}")
        p = pd.read_parquet(root / f"pbp_{year}.parquet", columns=cols)
        p = p[p.game_id.isin(g.game_id)].copy()
        p["posteam"] = normalize_team_series(p.posteam)
        for side in ("home", "away"):
            g[f"{side}_team"] = normalize_team_series(g[f"{side}_team"])
        attempts.append(validated_kicks(p, g))
        sides = []
        for side, other, sign in [("home", "away", 1), ("away", "home", -1)]:
            spread = sign * g.spread_line
            sides.append(g.assign(team=g[f"{side}_team"], opponent=g[f"{other}_team"],
                                  team_score=g[f"{side}_score"], opp_score=g[f"{other}_score"],
                                  is_home=int(side == "home"), is_dome=g.roof.isin(["dome", "closed"]).astype(int),
                                  team_spread=spread, team_implied_total=(g.total_line + spread) / 2,
                                  opp_implied_total=(g.total_line - spread) / 2, wind=0.0))
        tw = build_team_week(p, pd.concat(sides, ignore_index=True))
        if len(tw) != 2 * expected or tw.duplicated(KEY).any() or tw.total_line.isna().any() or tw.team_spread.isna().any():
            raise ValueError(f"Incomplete team-game data in {year}")
        counts.append(tw)
    return pd.concat(counts, ignore_index=True), pd.concat(attempts, ignore_index=True)


def week_start(frame):
    return frame.season.astype(int) * 100 + frame.week.astype(int)


def rate(frame, group, num, den, strength, per_game=False):
    """Same decay as production, freezing even league priors at week start.

    Frames must be chronological with a RangeIndex. The first week's
    neutral cold start is in the 2015 warmup only.
    """
    when = week_start(frame)
    first = when.groupby(when).transform("idxmin").to_numpy()
    n, d = _decayed_prior(frame, [group], num, den)
    ln, ld = _decayed_prior(frame, [], num, den)
    league = np.divide(ln, ld, out=np.zeros_like(ln), where=ld > 0)[first]
    if per_game:
        earlier = frame[den].fillna(0).cumsum().shift(fill_value=0).to_numpy()[first]
        strength = strength * earlier / np.maximum(first, 1)
    return (n + strength * league) / np.maximum(d + strength, 1e-9)


def team_features(tw, cfg):
    tw = tw.assign(one=1., scores=tw.drive_tds + tw.drive_fgs)
    k = cfg.team_prior_games("K")
    for feature, num, den in [
        ("off_fga_per_drive", "fga", "drives"),
        ("off_rz_td_rate", "rz_tds", "rz_trips"),
        ("off_rz_trips_per_drive", "rz_trips", "drives"),
        ("off_drives_per_game", "drives", "one"),
        ("off_plays_per_game", "plays", "one"),
        ("off_td_per_drive", "drive_tds", "drives"),
        ("off_fg_share_of_scores", "drive_fgs", "scores"),
        ("def_rz_td_rate_allowed", "faced_rz_tds", "faced_rz_trips"),
        ("def_points_per_drive_allowed", "opp_score", "faced_drives"),
        ("def_drives_per_game_allowed", "faced_drives", "one"),
    ]:
        values = pd.Series(rate(tw, "team", num, den, k, per_game=True))
        if feature.startswith("def_"):
            lookup = values.set_axis(pd.MultiIndex.from_frame(tw[["game_id", "team"]]))
            values = lookup.loc[pd.MultiIndex.from_frame(tw[["game_id", "opponent"]])].to_numpy()
        tw[feature] = values
    tw["implied_x_fga_rate"] = tw.team_implied_total * tw.off_fga_per_drive
    tw["implied_x_rz_stall"] = tw.team_implied_total * (1 - tw.off_rz_td_rate)
    tw["wind_x_long_share"] = 0.
    return tw[KEY + [c for c in KickerModel.FEATURES if not c.startswith("k_")]]


def starters(tw, kicks):
    slates = []
    dates = week_start(kicks)
    for when, slate in tw.groupby(week_start(tw)):
        earlier = kicks[dates < when]
        if earlier.empty:
            forecast = slate[KEY].assign(player_id=None)
        else:
            latest = resolve_starting_kickers(earlier, [])
            forecast = slate[KEY].merge(latest[["team", "player_id"]], how="left", validate="m:1")
        slates.append(forecast)
    return pd.concat(slates, ignore_index=True)


def examples(tw, kicks, proxy, cfg):
    lines = kicker_game_lines(kicks, cfg)
    totals = lines.groupby(KEY).agg(points=("fantasy_points", "sum"),
                                    count=("player_id", "size"), actual=("player_id", "first"))
    slots = proxy.join(totals, on=KEY)
    slots["zero"] = slots["count"].isna()
    slots["match"] = slots.zero | (slots["count"].eq(1) & slots.actual.eq(slots.player_id))
    slots["fantasy_points"] = slots.points.fillna(0.)
    # Query prior accuracy for *all* slates before updating with that week's
    # actual kickers. No synthetic attempt or decay for zero opportunities.
    rows = pd.concat([slots.assign(is_future=1), lines.assign(is_future=0)], ignore_index=True)
    rows = rows.sort_values(["season", "week", "is_future", "game_id", "team"],
                            ascending=[True, True, False, True, True]).reset_index(drop=True)
    strength = cfg.shrinkage["kicker_accuracy_prior_attempts"]
    for name, buckets in FG_FEATURE_BUCKETS:
        rows["made"] = sum(rows[f"fg_made_{b}"] for b in buckets)
        rows["att"] = rows.made + sum(rows[f"fg_missed_{b}"] for b in buckets)
        if name == "50_plus":
            rows["long_att"] = rows["att"]
        rows[f"k_acc_{name}"] = rate(rows, "player_id", "made", "att", strength)
    rows["pat_att"] = rows.pat_made + rows.pat_missed
    rows["k_pat_acc"] = rate(rows, "player_id", "pat_made", "pat_att", strength)
    rows["k_long_att_share"] = rate(rows, "player_id", "long_att", "fg_att", strength)
    rows = rows.merge(team_features(tw, cfg), on=KEY, validate="m:1")
    slate = rows[rows.is_future.eq(1)].copy()
    slate[["zero", "match"]] = slate[["zero", "match"]].astype(bool)
    actual = rows[rows.is_future.eq(0)].copy()
    if len(slate) != len(tw) or len(actual) != len(lines) or slate.loc[slate.season >= 2019, "player_id"].isna().any():
        raise ValueError("Missing proxy or unmatched game")
    actual["zero"] = False
    pool = pd.concat([actual, slate[slate.zero]]).sort_values(KEY)
    columns = KEY + list(KickerModel.FEATURES) + ["fantasy_points", "zero"]
    return pool[columns], slate[columns + ["match"]]


def forecast(pool, slate, cfg):
    season, week = int(slate.season.iloc[0]), int(slate.week.iloc[0])
    train = pool[pool.season.ge(season - 5)]
    factors = multipliers_for(train, list(KickerModel.FEATURES), "fantasy_points",
                              "K", season, week, cfg)
    model = KickerModel.fit(train, cfg, current_season=season, multipliers=factors,
                            compute_weights=False)
    mean = model.predict(slate, pool).frame.expected_points.to_numpy()
    # Integrate the same residual distribution used for the live intervals.
    prob = np.array([np.mean(m + model.core.bands._bucket(m) <= BUST) for m in mean])
    return mean, prob


def logistic(train, slate, features, target):
    y = train[target].astype(int)
    if y.nunique() < 2:
        return np.full(len(slate), (y.sum() + .5) / (len(y) + 1))
    model = make_pipeline(StandardScaler(), LogisticRegression(C=1., tol=1e-9))
    model.fit(train[features], y)
    return model.predict_proba(slate[features])[:, 1]


def mixture(points, probability, zero):
    return points * (1 - zero), zero + (1 - zero) * probability


def replay(pool, slots, cfg):
    scores = []
    dates, sample_dates = week_start(pool), week_start(slots)
    for when, group in slots.groupby(sample_dates):
        if when < 201901:
            continue
        past = pool[dates < when]
        features = group[KEY + list(KickerModel.FEATURES)]
        out = group[KEY + ["team_implied_total", "team_spread", "is_dome",
                           "fantasy_points", "zero", "match"]].copy()
        out["bust"] = out.fantasy_points.le(BUST)
        out["base"], out["bands"] = forecast(past[~past.zero], features, cfg)
        if when >= 202101:
            out["include"], out["incl_cdf"] = forecast(past, features, cfg)
            history = slots[sample_dates < when]
            out["constant"] = history.zero.mean()
            out["market"] = logistic(history, out, ["team_implied_total"], "zero")
            for name, p in [("pooled", "constant"), ("conditional", "market")]:
                out[name], out[name + "_cdf"] = mixture(out.base, out.bands, out[p])
            earlier = pd.concat(scores, ignore_index=True)
            out["rate"] = earlier.bust.mean()
            out["mean_only"] = logistic(earlier, out, ["base"], "bust")
            out["matchup"] = logistic(earlier, out, ["base", "team_implied_total",
                                                     "team_spread", "is_dome"], "bust")
        scores.append(out)
    return pd.concat(scores, ignore_index=True).query("season >= 2021")


POINTS = ["base", "include", "pooled", "conditional"]
ODDS = ["bands", "incl_cdf", "pooled_cdf", "conditional_cdf", "rate", "mean_only", "matchup"]
ZERO = ["constant", "market"]


def metrics(data, name):
    x = data[name].to_numpy(float)
    if not np.isfinite(x).all():
        raise ValueError("Incomplete prediction")
    if name in POINTS:
        err = x - data.fantasy_points.to_numpy()
        groups = data.groupby(["season", "week"])
        ranks = groups[[name, "fantasy_points"]].rank()
        rho = ranks.groupby([data.season, data.week]).corr().loc[
            (slice(None), slice(None), name), "fantasy_points"]
        top = data[groups[name].rank(ascending=False, method="first").le(5)]
        return [np.abs(err).mean(), rho.mean(), np.sqrt(np.mean(err**2)), err.mean(),
                top.fantasy_points.mean()]
    y = data["zero" if name in ZERO else "bust"].to_numpy(float)
    if np.any((x < 0) | (x > 1)):
        raise ValueError("Invalid probability")
    clipped = np.clip(x, 1e-6, 1 - 1e-6)
    return [np.mean((x - y)**2), -np.mean(y*np.log(clipped)+(1-y)*np.log1p(-clipped)),
            x.mean(), y.mean()]


def comparison_table(groups):
    pairs = [("include", "base"), ("pooled", "base"), ("conditional", "base"),
             ("conditional", "pooled"), ("market", "constant"),
             ("incl_cdf", "bands"), ("pooled_cdf", "bands"), ("conditional_cdf", "bands"),
             ("conditional_cdf", "pooled_cdf"), ("mean_only", "rate"), ("mean_only", "bands"),
             ("matchup", "rate"), ("matchup", "bands"), ("matchup", "mean_only")]
    print("\n| Candidate | Reference | Δ first | Worse years | Δ second | Worse years | Both pass |")
    print("|---|---|---:|---:|---:|---:|---|")
    scores = {name: np.array([metrics(g, name)[:2] for _, g in groups])
              for name in POINTS + ZERO + ODDS}
    for name, ref in pairs:
        change = scores[name] - scores[ref]
        loss = change * [1, -1 if name in POINTS else 1]
        worse = (loss[:-1] > 1e-12).sum(axis=0)
        passed = (loss[-1] < -1e-12).all() and max(worse) <= 1
        print(f"| {name} | {ref} | {change[-1, 0]:+.6f} | {worse[0]} | "
              f"{change[-1, 1]:+.6f} | {worse[1]} | {'yes' if passed else 'no'} |")


def report(data):
    print("| Season | N | No attempts | Points ≤ 0 | Busts | Matched or no attempts |")
    print("|---|---:|---:|---:|---:|---:|")
    groups = [*data.groupby("season"), ("All", data)]
    for year, d in groups:
        print(f"| {year} | {len(d)} | {d.zero.sum()} | {d.fantasy_points.le(0).sum()} | {d.bust.sum()} | {d.match.sum()} |")
    for label, g in [("Below 20", data[data.team_implied_total < 20]),
                     ("20+", data[data.team_implied_total >= 20])]:
        print(f"| {label} | {len(g)} | {g.zero.sum()} | {g.fantasy_points.le(0).sum()} | {g.bust.sum()} | {g.match.sum()} |")
    comparison_table(groups)
    for names, headings in [(POINTS, "MAE | Rank | RMSE | Bias | Top five"),
                            (ZERO + ODDS, "Brier | Log loss | Predicted | Observed")]:
        print(f"\n| Season | Model | {headings} |")
        print("|---|---|" + "---:|" * (headings.count("|")+1))
        for year, d in groups:
            for name in names:
                print(f"| {year} | {name} | " + " | ".join(f"{v:.6f}" for v in metrics(d, name)) + " |")
    print("\n| Subset | N | Model | MAE or Brier | Rank or log loss |")
    print("|---|---:|---|---:|---:|")
    for label, d in [("Matched or zero", data[data.match]),
                     ("Implied below 20", data[data.team_implied_total < 20]),
                     ("Implied 20+", data[data.team_implied_total >= 20])]:
        for name in (POINTS + ZERO + ODDS if label == "Matched or zero" else ZERO + ODDS):
            a, b = metrics(d, name)[:2]
            print(f"| {label} | {len(d)} | {name} | {a:.6f} | {b:.6f} |")
    print("\n| Forecast | Bust range | N | Predicted | Observed |")
    print("|---|---|---:|---:|---:|")
    for name in ("bands", "mean_only", "matchup"):
        for low, high in [(0, .2), (.2, .3), (.3, .4), (.4, 1.01)]:
            d = data[(data[name] >= low) & (data[name] < high)]
            if len(d):
                print(f"| {name} | {low:.0%}–{min(high,1):.0%} | {len(d)} | "
                      f"{d[name].mean():.3%} | {d.bust.mean():.3%} |")


if __name__ == "__main__":
    tw, kicks = read_history(get_config().raw_dir)
    proxy = starters(tw, kicks)
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        pool, slate = examples(tw, kicks, proxy, cfg)
        print(f"\n#### {profile.upper()}\n")
        report(replay(pool, slate, cfg))
