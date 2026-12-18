"""Reconstruct a historical baseline on the capped 2026 archive, read-only.

The phase rule was introduced in December. Earlier predictions with that
rule are estimates, not published forecasts. Never write the forecast log.
"""
import io
import subprocess
from types import SimpleNamespace

import numpy as np
import pandas as pd
from archive_waiver_wire import ET, revisions

from streamer.config import get_config
from streamer.roster import waiver_calibration as calibration
from streamer.roster import waiver_log
from streamer.roster.title_moves import PICKUPS_BY_PHASE, TitleEngine

AS_OF = pd.Timestamp("2026-12-17", tz=ET)


def baseline(profile, week, rev, data):
    """Use only the archived team playoff probabilities for this decision."""
    path = f"results/{profile}/odds_log.parquet"
    raw = subprocess.check_output(["git", "show", f"{rev}:{path}"])
    log = pd.read_parquet(io.BytesIO(raw), columns=["season", "week", "team_id", "p_playoffs"])
    probs = log[(log.season == 2026) & (log.week == week)].set_index("team_id").p_playoffs
    teams = data["teams"]
    p = np.array([probs.loc[str(t["team_id"])] for t in teams])
    ranks = [t["waiver_rank"] for t in teams]
    if sorted(ranks) != list(range(1, len(teams) + 1)) or not np.all((0 <= p) & (p <= 1)):
        raise ValueError("Missing order or playoff odds")
    mine, = [i for i, t in enumerate(teams) if t["is_mine"]]
    # Phase normalization cancels in the ratio. One column holds the mean
    # over simulated seasons for each rival. No new simulations are needed.
    rates = {phase: (p * yes + (1 - p) * no)[:, None] for phase, (yes, no) in PICKUPS_BY_PHASE.items()}
    reg = data["rules"]["regular_season_weeks"]
    phase = "playoffs" if week > reg else "late" if week > reg - 3 else "early"
    engine = SimpleNamespace(snapshot=SimpleNamespace(profile=profile), n_teams=len(teams),
                             mine=mine, rank=ranks[mine], ranks=ranks, model=SimpleNamespace(lag=0),
                             _live=rates, _rate_scale=lambda _: rates[phase].T)
    return {str(x["player_id"]): TitleEngine.claim_odds(engine, SimpleNamespace(
                on_waivers=True, percent_owned=x.get("percent_owned")))
            for x in data["free_agents"] if x.get("on_waivers") is True}


def replay(profile):
    wire = waiver_log.read(get_config(profile), waiver_log.WIRE)
    wire = wire[wire.synced_at < AS_OF]
    batches = []
    for week in range(8, 16):
        (rev, data), _ = revisions(profile, week)
        odds = baseline(profile, week, rev, data)
        at = pd.Timestamp(data["synced_at"])
        batch = wire[(wire.synced_at == at) & (wire.state == "waiver")][waiver_log.KEY + ["week"]].copy()
        if set(batch.player_id) != set(odds) or not odds:
            raise ValueError("Archive mismatch. Check the seeded observations and full git history.")
        # Stand-in time for replay only. The archive selection checks both
        # commit time and sync time against the pre-clear cutoff.
        batch["logged_at"] = at
        batch["advised"] = None
        batch["p_rival"], batch["p_ahead"] = zip(*(odds[pid] for pid in batch.player_id))
        batches.append(batch)
    windows = waiver_log.windows(wire, pd.concat(batches), pd.DataFrame(), forecast_only=True)
    return calibration.walk_forward(windows, AS_OF)


if __name__ == "__main__":
    for profile in ("espn", "yahoo"):
        print(f"\n# {profile.upper()} historical estimates\n")
        print(calibration.tables(replay(profile)))
