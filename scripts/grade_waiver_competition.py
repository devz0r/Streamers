"""Report anonymous, prospective waiver evidence for both profiles offline."""
from streamer.config import get_config
from streamer.roster import waiver_calibration, waiver_log as wl


def report(cfg):
    wire, odds, events = (wl.read(cfg, name) for name in (wl.WIRE, wl.ODDS, wl.EVENTS))
    if wire.empty:
        print(cfg.profile, "awaiting first sync")
        return
    latest = wire[wire.synced_at == wire.synced_at.max()]
    stamp = latest.synced_at.iloc[0].tz_convert("America/New_York")
    print(f"{cfg.profile} through {stamp:%Y-%m-%d %H:%M} ET | {wire.synced_at.nunique()} syncs | "
          f"{(latest.state == 'waiver').sum()} currently listed on waivers | {len(odds)} forecast rows")
    if not events.empty:
        print("Recorded executed additions by season across all available feeds")
        print(events.groupby(["season", "kind", "ours"]).size().to_string())
    if not latest.feed_read.any():
        print("Latest transaction feed unavailable. Roster observations only for this sync.")
    paired = wl.windows(wire, odds, events)
    if paired.empty:
        print("Awaiting a pre-clear snapshot.")
        return
    for key, group in paired.groupby(["season", "week", "horizon"]):
        for label, cases in (("pool", group), ("advised", group[group.advised.eq(True)])):
            if label == "advised" and group.advised.isna().all():
                continue
            print(*key, label, len(cases), "players", cases.state.value_counts().to_dict(),
                  "forecasts", cases.p_rival.notna().sum())
            if cases.empty or cases.observed_at.isna().all():
                continue
            print("  Rival holder originally ahead / known order", cases.ahead.eq(True).sum(),
                  "/", cases.ahead.notna().sum())
            for field in ("rival_waiver", "rival_free", "own_waiver"):
                if cases[field].notna().any():
                    print("  Players with recorded", field, cases[field].count())
            if cases.winner_ahead.notna().any():
                print("  Rival waiver winners originally ahead / known order",
                      cases.winner_ahead.sum(), "/", cases.winner_ahead.count())
            if key[2] == "next":
                # A proxy for weekly pickup probability, never a count of claims.
                known = cases[cases.p_rival.notna() & cases.state.isin(["rival", "free", "waiver"])]
                if not known.empty:
                    print(f"  Weekly rival forecast sum {known.p_rival.sum():.2f} vs "
                          f"{(known.state == 'rival').sum()} rival holdings on {len(known)} observable cases")


if __name__ == "__main__":
    for profile in ("espn", "yahoo"):
        cfg = get_config(profile)
        report(cfg)
        print(waiver_calibration.report(cfg))
