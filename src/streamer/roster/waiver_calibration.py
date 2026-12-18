"""Shadow calibration of frozen weekly acquisition probabilities.

Only explicit ownership observations supply labels. A transaction proves an
addition, but the absence of a transaction does not prove a negative. Keep
the two evidence streams separate. This module never writes engine inputs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import expit, logit

from ..league.store import read_status
from . import waiver_log

ET = "America/New_York"
REPORT = "waiver_calibration.md"
WEEK = ["league", "season", "week"]
BANDS = (0, .01, .05, .10, .25, .50, 1.0)


def fit_shift(train):
    """One shrunk log-odds intercept, with the original curve as fallback."""
    rows = train[train.y_rival.notna() & train.p_rival.between(0, 1, inclusive="neither")]
    hits = rows.y_rival.sum()
    if rows.groupby(WEEK).ngroups < 2 or min(hits, len(rows) - hits) < 10:
        return 0.0
    offsets = logit(rows.p_rival.to_numpy(float))

    def gradient(delta):
        return expit(offsets + delta).sum() - hits + 4 * delta

    return brentq(gradient, -len(rows), len(rows))


def walk_forward(windows, as_of):
    """Keep pending predictions, but score only closed next-week holdings.

    The last sync of the following pre-clear window is unknowable until
    Wednesday 02:00 ET. Never use it at Tuesday's decision in that window.
    """
    if windows.empty:
        return pd.DataFrame()
    df = windows[windows.horizon.eq("next") & windows.logged_at.notna()
                 & (windows.logged_at <= as_of)].copy()
    if df.empty:
        return df
    if df.duplicated([*WEEK, "player_id"]).any():
        raise ValueError("multiple forecasts for one waiver decision")
    df["p_rival"] = pd.to_numeric(df.p_rival, errors="coerce")
    df["p_ahead"] = pd.to_numeric(df.p_ahead, errors="coerce")
    df = df[df.p_rival.between(0, 1)].reset_index(drop=True)
    df.loc[~df.p_ahead.between(0, df.p_rival) | df["rank"].isna(), "p_ahead"] = np.nan
    # A pending-only batch has an all-NaT column with no inferred zone.
    df["observed_at"] = pd.to_datetime(df.observed_at, utc=True)
    closed = (df.closes_at <= as_of) & (df.observed_at > df.logged_at) & (df.observed_at < df.closes_at)
    known = closed & df.state.isin(["rival", "free", "waiver"])
    rival = df.state.eq("rival")
    df["y_rival"] = rival.astype(float).where(known)
    df["y_ahead"] = df.ahead.eq(True).astype(float).where(
        known & df.p_ahead.notna() & (~rival | df.ahead.notna()))
    df.loc[df.closes_at > as_of, "state"] = "pending"
    df.loc[(df.closes_at <= as_of) & df.observed_at.isna(), "state"] = "no sync"
    df["shift"] = 0.0
    for _, league in df.groupby("league"):
        for _, test in league.groupby(["season", "week"]):
            train = league[(league.closes_at < test.logged_at.min()) & league.y_rival.notna()]
            df.loc[test.index, "shift"] = fit_shift(train)
    for target in ("rival", "ahead"):
        p = df["p_" + target].to_numpy(float)
        delta = df["shift"].to_numpy()
        df["q_" + target] = np.where(delta == 0, p, expit(logit(p) + delta))
    return df


def _metrics(rows):
    y = rows.y.to_numpy(float)

    def score(p):
        x = np.clip(p, 1e-6, 1 - 1e-6)
        return -np.mean(y * np.log(x) + (1 - y) * np.log1p(-x)), np.mean((y - p) ** 2)

    ll, brier = score(rows.p.to_numpy(float))
    new_ll, new_brier = score(rows.q.to_numpy(float))
    return ll, new_ll, brier, new_brier


def paired(df, target):
    """Comparable observations for one target, without imputing unknown outcomes."""
    rows = df.rename(columns={f"{k}_{target}": k for k in ("y", "p", "q")})
    return rows.dropna(subset=["y", "p", "q"])


def assessment(rows):
    """Evidence screen only. Rank-one structural zeroes never count as wins."""
    exposed = rows[abs(rows.q - rows.p) > 1e-12]
    weeks = list(exposed.groupby(WEEK))
    positives = int(exposed.y.sum())
    hit_weeks = sum(g.y.sum() > 0 for _, g in weeks)

    def change(group):
        old, new, _, _ = _metrics(group)
        return new - old

    changes = [change(g) for _, g in weeks]
    better, worse = sum(d < 0 for d in changes), sum(d > 0 for d in changes)
    worse_years = sum(change(g) > 0 for _, g in exposed.groupby("season"))
    if len(weeks) < 4 or positives < 20 or hit_weeks < 3:
        decision = "Insufficient evidence"
    else:
        old, new, brier, new_brier = _metrics(rows)
        passes = new < old and new_brier <= brier and better >= 2 and worse <= 1 and worse_years <= 1
        decision = "Eligible for review" if passes else "Fails comparison"
    return (f"{decision}. {len(weeks)} weeks with changes, {positives} positives in {hit_weeks} weeks. "
            f"Weekly improvements {better}, regressions {worse}. Season regressions {worse_years}.")


def _line(name, group):
    if group.empty:
        return f"| {name} | 0 | — | — | — | — | — | — | — | — | — |"
    ll, new, brier, new_b = _metrics(group)
    return (f"| {name} | {len(group)} | {int(group.y.sum())} | {group.p.sum():.2f} | {group.q.sum():.2f} "
            f"| {ll:.6f} | {new:.6f} | {new - ll:+.6f} | {brier:.6f} | {new_b:.6f} | {new_b-brier:+.6f} |")


def tables(df):
    """Public aggregates. Separate the scoring pool from evidence of executed claims."""
    if df.empty:
        return "No eligible pre-clear forecast batch. Both targets await paired observations."
    lines = ["## Coverage", "",
             "| Cycle | Forecasts | Rival | Unowned | Ours | Missing or uncertain | Pending | Shift |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for (_, season, week), g in df.groupby(WEEK):
        counts = g.state.value_counts()
        n = int(g.y_rival.count())
        hits = int(g.y_rival.sum())
        own, pending = counts.get("ours", 0), counts.get("pending", 0)
        lines.append(f"| {season} W{week} | {len(g)} | {hits} | {n-hits} | {own} | "
                     f"{len(g)-n-own-pending} | {pending} | {g['shift'].iloc[0]:+.4f} |")
    for target, name in (("rival", "Any rival"), ("ahead", "Rival originally ahead")):
        rows = paired(df, target)
        lines.extend(["", f"## {name}", "", assessment(rows), "",
                      "| Cycle or group | N | Observed | Expected | Adjusted | Log loss | Adjusted | Change "
                      "| Brier | Adjusted | Change |", "|---|" + "---:|" * 10])
        for (_, year, week), batch in df.groupby(WEEK):
            lines.append(_line(f"{year} W{week}", rows.loc[rows.index.intersection(batch.index)]))
        if df.season.nunique() > 1:
            for year, group in rows.groupby("season"):
                lines.append(_line(f"{year} total", group))
        lines.append(_line("Overall", rows))
        lines.append(_line("Changed", rows[abs(rows.q - rows.p) > 1e-12]))
        if df.advised.notna().any():
            lines.append(_line("Advised", rows[rows.advised.eq(True)]))
        if rows.empty:
            continue
        lines.extend(["", "| Original probability | N | Mean | Adjusted mean | Observed rate |",
                      "|---|---:|---:|---:|---:|"])
        for low, high in zip(BANDS, BANDS[1:]):
            g = rows[(rows.p >= low) & ((rows.p < high) | (high == 1))]
            if not g.empty:
                lines.append(f"| {low:.0%}–{high:.0%} | {len(g)} | {g.p.mean():.2%} | "
                             f"{g.q.mean():.2%} | {g.y.mean():.2%} |")
    return "\n".join(lines)


def report(cfg):
    """Deterministic as of the latest logged observation or forecast."""
    wire = waiver_log.read(cfg, waiver_log.WIRE)
    forecasts = waiver_log.read(cfg, waiver_log.ODDS)
    profile = "Yahoo" if cfg.profile == "yahoo" else cfg.profile.upper()
    lines = [f"# {profile} weekly waiver calibration", "",
             "Shadow evaluation only. The target is next week's rival ownership. "
             "Unobserved or losing claims cannot be counted.", ""]
    status = read_status(cfg)
    if status and not status.get("ok"):
        lines.extend(["**The latest league sync failed.** Coverage stops at the last recorded data.", ""])
    if wire.empty:
        return "\n".join(lines + ["Awaiting the first wire sync.\n"])
    as_of = wire.synced_at.max()
    if not forecasts.empty:
        as_of = max(as_of, forecasts.logged_at.max())
    events = waiver_log.read(cfg, waiver_log.EVENTS)
    if not events.empty:
        rival = events[~events.ours & events.kind.eq("WAIVER")]
        lines.extend([f"The transaction log contains {len(rival)} executed rival waiver additions."
                      " These may predate the forecasts. Only roster observations enter the weekly scores.", ""])
    windows = waiver_log.windows(wire, forecasts, pd.DataFrame(), forecast_only=True)
    df = walk_forward(windows, as_of)
    lines.extend([f"Through {as_of.tz_convert(ET):%Y-%m-%d %H:%M} ET. "
                  f"{len(forecasts)} forecast rows across all refreshes. "
                  f"{len(df)} eligible weekly player decisions.", "",
                  "The last pre-clear forecast before 2 a.m. Wednesday ET is graded a week later. "
                  "Missing listings and our own holdings stay ungraded. "
                  "Changes are adjusted minus original. Lower loss is better.", "", tables(df)])
    return "\n".join(lines) + "\n"


def save(cfg):
    output = report(cfg)
    (cfg.results_dir / REPORT).write_text(output, encoding="utf-8")
