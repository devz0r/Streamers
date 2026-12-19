"""Aggregate observable rival pickup counts without publishing team or player keys."""
import argparse
from pathlib import Path

import pandas as pd

from streamer.config import get_config
from streamer.roster import league_replay as lr
from streamer.roster import waiver_log as wl


def cohort(batch, snapshot, events, n):
    if batch.empty or batch.observed_at.isna().any() or batch.observed_at.nunique() != 1:
        raise ValueError("Missing observation window")
    rivals = snapshot[snapshot.state == "rival"]
    slots = set(rivals.slot.dropna())
    if len(slots) != n:
        raise ValueError("Incomplete rival roster coverage")
    pool = set(batch.player_id)
    held = {(s, p) for s, p in zip(rivals.slot, rivals.player_id) if p in pool}
    confirmed = set()
    if not events.empty:
        x = batch.iloc[0]
        matched = events[(events.league == x.league) & (events.season == x.season)
                         & (events.processed_at > x.synced_at) & (events.processed_at <= x.observed_at)
                         & (events.kind == "WAIVER") & ~events.ours & events.player_id.isin(batch.player_id)]
        confirmed = set(zip(matched.slot, matched.player_id))
        if any(s not in slots for s, _ in confirmed):
            raise ValueError("Unmatched rival execution")
    picks = held | confirmed
    sizes = sorted(sum(s == slot for s, _ in picks) for slot in slots)
    return dict(pool=len(batch), missing=int((batch.state == "missing").sum()), held=len(held),
                confirmed=len(confirmed), overlap=len(held & confirmed),
                feed=int(snapshot.feed_read.eq(True).any()), counts=" ".join(map(str, sizes)))


def aggregate():
    rows = []
    for profile, fmt in lr.FORMATS.items():
        cfg = get_config(profile)
        wire, odds, events = (wl.read(cfg, f) for f in (wl.WIRE, wl.ODDS, wl.EVENTS))
        d = wl.windows(wire, odds, events)
        pre = wl.windows(wire, odds, events, forecast_only=True)
        for week in range(8, 16):
            b = d[(d.season == 2026) & (d.week == week) & (d.horizon == "morning")]
            if b.empty or b.league.nunique() != 1:
                raise ValueError("Need one league per format and week")
            x = b.iloc[0]
            snap = wire[(wire.league == x.league) & (wire.synced_at == x.observed_at)]
            eligible = 0 if pre.empty else len(pre[(pre.season == 2026) & (pre.week == week)
                                                   & (pre.horizon == "morning") & pre.p_rival.notna()])
            rows.append(dict(profile=profile, week=week, forecasts=eligible,
                             **cohort(b, snap, events, fmt.n_teams - 1)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    aggregate().to_csv(parser.parse_args().output, index=False)
