"""Pregame opportunity splits and residual forecasts for the weekly replay."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import chain

import numpy as np
import pandas as pd

from ..teams import normalize_team

POSITIONS = ("RB", "WR", "TE")
CHANNELS = ("carry", "target")
FEATURES = {name: tuple(f"{name}_{c}" for c in CHANNELS) for name in ("vacancy", "depth", "script")}
FEATURES["joint"] = tuple(chain.from_iterable(FEATURES.values()))
PBP = ["season_type", "week", "posteam", "qtr", "score_differential", "play_type", "play_deleted",
       "two_point_attempt", "qb_kneel", "rusher_player_id", "receiver_player_id"]


@dataclass
class Game:
    plays: Counter
    ahead: Counter
    behind: Counter


def games(pbp: pd.DataFrame) -> dict[tuple[str, int], Game]:
    """One season, with the same team opportunity denominator for both channels."""
    real = pbp.loc[pbp.season_type.eq("REG") & pbp.play_type.isin(["run", "pass"])
                   & ~pbp.play_deleted.eq(1) & ~pbp.two_point_attempt.eq(1) & ~pbp.qb_kneel.eq(1)]
    result = {}
    for (team, week), group in real.groupby(["posteam", "week"]):
        game = Game(Counter(), Counter(), Counter())
        for p in group.itertuples():
            run = p.play_type == "run"
            pid = p.rusher_player_id if run else p.receiver_player_id
            if pd.isna(pid):
                continue
            key = ("carry" if run else "target", pid)
            game.plays[key] += 1
            if p.qtr >= 3 and p.score_differential >= 7:
                game.ahead[key] += 1
            if p.qtr >= 3 and p.score_differential <= -7:
                game.behind[key] += 1
        result[normalize_team(team), int(week)] = game
    return result


def outs(reports: pd.DataFrame, kickoff: pd.Timestamp) -> set[str]:
    """Pass a single team-week. Unknown timing is allowed only for undated feeds."""
    if "date_modified" in reports:
        times = pd.to_datetime(reports.date_modified, utc=True, errors="coerce")
        reports = reports.loc[times.lt(kickoff)].assign(stamp=times).sort_values("stamp", kind="stable")
    last = reports.drop_duplicates("gsis_id", keep="last")
    return set(last.loc[last.report_status.eq("Out"), "gsis_id"].dropna())


def _sum(group, field):
    total = Counter()
    for game in group:
        total.update(getattr(game, field))
    return total


def features(history: dict[tuple[str, int], Game], team: str, week: int, scheduled: list[int],
             members: set[str], out: set[str], spread: float) -> dict[str, dict[str, float]]:
    """One position and franchise. Team weeks skip byes, never skip feed holes."""
    prior = sorted(w for w in scheduled if w < week)[-8:]
    available = members - out
    values = {pid: dict.fromkeys(FEATURES["joint"], 0.) for pid in available}
    if len(prior) < 4 or week not in scheduled:
        return values
    past = [history.get((normalize_team(team), w)) for w in prior]
    if any(g is None or not g.plays for g in past[-4:]):
        return values
    older, newer = (_sum(group, "plays") for group in (past[-4:-2], past[-2:]))
    recent = older + newer
    complete = all(g is not None and g.plays for g in past)
    if complete:
        total, ahead, behind = (_sum(past, attr) for attr in ("plays", "ahead", "behind"))
    for c in CHANNELS:
        def count(work, pid):
            return work[c, pid]

        def margin(work, pid):
            rival = max((count(work, q) for q in members if q != pid), default=0)
            return (count(work, pid) - rival) / 2

        contributors = {pid for pid in available if count(recent, pid)}
        supply = sum(count(recent, q) for q in members & out) / 4
        pool = sum(count(recent, q) + 1 for q in contributors)
        for pid in available:
            row = values[pid]
            if pid in contributors:
                row["vacancy_" + c] = supply * (count(recent, pid) + 1) / pool
                row["depth_" + c] = margin(newer, pid) - margin(older, pid)
            if complete and np.isfinite(spread) and ahead and behind:
                rate = count(total, pid) / total.total()
                up = (count(ahead, pid) + 50 * rate) / (ahead.total() + 50)
                down = (count(behind, pid) + 50 * rate) / (behind.total() + 50)
                row["script_" + c] = (up - down) * np.clip(spread / 7, -2., 2.)
    return values


def predict(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    """Estimate a single position's corrections without access to test labels."""
    y = (train.actual - train.base).to_numpy()
    x = np.column_stack([np.ones(len(train)), train.base])
    z = np.column_stack([np.ones(len(test)), test.base])
    slope = np.linalg.lstsq(x, y, rcond=None)[0]
    result = pd.DataFrame({"base": test.base, "control": test.base + z @ slope})
    for name, cols in FEATURES.items():
        a = train[list(cols)].to_numpy(dtype=float)
        b = test[list(cols)].to_numpy(dtype=float)
        scale = np.sqrt((a ** 2).mean(axis=0))
        scale[scale == 0] = 1
        a, b = a / scale, b / scale
        gram = a.T @ a + len(train) / 4 * np.eye(len(cols))
        for ref, target, prefix in (("base", y, ""), ("control", y - x @ slope, "adjusted_")):
            beta = np.linalg.solve(gram, a.T @ target)
            result[prefix + name] = result[ref] + np.clip(b @ beta, -2, 2)
    return result
