"""Archive platform-wide percentages from fresh syncs, independent of advice."""

import logging
from datetime import timedelta

import pandas as pd

from .freshness import instant

log = logging.getLogger(__name__)
FILE = "start_rates.parquet"
KEY = ["platform", "season", "week", "player_id", "synced_at"]


def percentage(value):
    """Percentage points. Missing, censored and sentinel values are unknown."""
    if isinstance(value, bool):
        return None
    try:
        rate = float(str(value).strip().removesuffix("%"))
    except ValueError:
        return None
    return rate if 0 <= rate <= 100 else None


def observe(cfg, snap, games):
    """After validation only. Use sync completion as the conservative observation time."""
    from ..roster.locked import kickoff_utc

    at = instant(snap.synced_at)
    source = snap.extra.get("source") or f"{snap.platform}-api"
    # Ownership metadata may describe the current week even on a historical query.
    current = snap.extra.get("current_week")
    if at is None or (source != "yahoo-web" and str(current) != str(snap.week)):
        log.warning("%s start rates skipped (unverified time or week)", snap.platform)
        return 0
    regular = games[(games.season == snap.season) & (games.game_type == "REG")]
    slate = regular[regular.week == snap.week]
    previous = regular[regular.week == snap.week - 1]
    if slate.empty or slate.team.duplicated().any():
        return 0
    if snap.week > 1 and (previous.empty or previous.team_score.isna().any()):
        log.warning("%s start rates skipped (prior slate incomplete)", snap.platform)
        return 0
    pending = {}
    for g in slate.itertuples():
        kickoff = kickoff_utc(g.gameday, g.gametime)
        if kickoff and at < kickoff <= at + timedelta(days=7) and pd.isna(g.team_score):
            pending[g.team] = (g.game_id, kickoff)

    supplement = getattr(snap, "_roster_rates", {})
    roster = {p.player_id for team in snap.teams for p in team.roster}
    rows = []
    for p in snap.all_players():
        if p.on_bye or p.team not in pending:
            continue
        game_id, kickoff = pending[p.team]
        started, owned = supplement.get(p.player_id, (None, None))
        rows.append(
            dict(
                platform=snap.platform,
                source=source,
                season=snap.season,
                week=snap.week,
                synced_at=at,
                kickoff=kickoff,
                game_id=game_id,
                player_id=p.player_id,
                team=p.team,
                position=p.position,
                percent_started=percentage(p.percent_started if started is None else started),
                percent_owned=percentage(p.percent_owned if owned is None else owned),
            )
        )
    if not rows:
        log.info("%s start rates: no eligible games", snap.platform)
        return 0
    frame = pd.DataFrame(rows).astype({"percent_started": "float64", "percent_owned": "float64"})
    path = cfg.results_dir / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    merged = pd.concat([old, frame], ignore_index=True).drop_duplicates(KEY, keep="first")
    added = len(merged) - len(old)
    if added:
        temp = path.with_suffix(".tmp")
        merged.to_parquet(temp, compression="zstd", index=False)
        temp.replace(path)
    on_roster = frame.player_id.isin(roster)
    log.info(
        "%s start rates: %d/%d observed before kickoff, %d new rows, rosters %d/%d, wire %d/%d",
        snap.platform,
        frame.percent_started.count(),
        len(frame),
        added,
        frame.loc[on_roster, "percent_started"].count(),
        on_roster.sum(),
        frame.loc[~on_roster, "percent_started"].count(),
        (~on_roster).sum(),
    )
    return added
