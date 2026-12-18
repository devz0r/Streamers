"""A shadow forecast must be reproducible before its outcome is observed."""
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd
import pytest

from streamer.roster import waiver_calibration as wc, waiver_log as wl
from test_waiver_log import _advice, _snap


def _record(cfg, snap, sync, now, risk):
    snap.synced_at = sync
    wl.observe(cfg, snap)
    engine = NS(claim_odds=lambda p: (risk, risk / 2))
    wl.forecast(cfg, snap, NS(title_moves=[], plans=[]), engine, now)


def _cases(cfg):
    return wl.windows(wl.read(cfg, wl.WIRE), wl.read(cfg, wl.ODDS), pd.DataFrame(), forecast_only=True)


def test_last_timely_decision_and_no_retrospective_or_midweek_odds(tmp_cfg):
    s = _snap("espn")
    _record(tmp_cfg, s, "2026-12-10 12:00-05:00", "2026-12-10 12:05-05:00", .1)
    assert _cases(tmp_cfg).empty
    _record(tmp_cfg, s, "2026-12-15 13:00-05:00", "2026-12-15 13:05-05:00", .2)
    s.free_agents[3].on_waivers = False
    _record(tmp_cfg, s, "2026-12-16 01:00-05:00", "2026-12-16 01:05-05:00", .3)
    _record(tmp_cfg, s, "2026-12-16 01:55-05:00", "2026-12-16 02:00-05:00", .4)
    windows = _cases(tmp_cfg)
    assert len(windows) == 6
    df = wc.walk_forward(windows, pd.Timestamp("2026-12-16 02:10-05:00"))
    assert len(df) == 3 and df.p_rival.eq(.3).all() and df.y_rival.isna().all()
    assert df.state.eq("pending").all()
    assert "Insufficient evidence" in wc.tables(df)
    # A successful morning acquisition does not supply a weekly label.
    s.synced_at = "2026-12-16 05:00-05:00"
    s.teams[1].roster.append(s.free_agents.pop(0))
    wl.observe(tmp_cfg, s)
    df = wc.walk_forward(_cases(tmp_cfg), pd.Timestamp("2026-12-23 05:00-05:00"))
    assert df.y_rival.isna().all() and df.state.eq("no sync").all()


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_never_score_provisional_missing_or_own_outcomes(tmp_cfg, profile):
    cfg = tmp_cfg.for_profile(profile)
    s = _snap(profile)
    wl.observe(cfg, s)
    wl.forecast(cfg, s, _advice(s), NS(claim_odds=lambda p: (.4, .2)), "2026-12-15 23:05-05:00")
    s.week += 1
    s.synced_at = "2026-12-22 04:00-05:00"
    wl.observe(cfg, s)
    early = wc.walk_forward(_cases(cfg), pd.Timestamp("2026-12-22 06:00-05:00"))
    assert early.y_rival.isna().all()
    a, b, c, d = s.free_agents[:4]
    s.synced_at = "2026-12-23 01:30-05:00"
    s.free_agents = [d]
    s.teams[1].roster.append(a)
    s.my_team.roster.append(b)
    s.my_team.waiver_rank, s.teams[1].waiver_rank = 1, 2
    wl.observe(cfg, s)
    s.synced_at = "2026-12-23 04:00-05:00"
    wl.observe(cfg, s)
    data = wc.walk_forward(_cases(cfg), pd.Timestamp(s.synced_at))
    for target in ("rival", "ahead"):
        r = wc.paired(data, target)
        assert dict(zip(r.player_id, r.y)) == {a.player_id: 1., d.player_id: 0.}
        assert r.advised.sum() == 1 and (r.q == r.p).all()
    wc.save(cfg)
    assert (cfg.results_dir / wc.REPORT).read_text() == wc.report(cfg)
    assert "| Advised | 1 | 1 |" in wc.report(cfg)
    assert "private" not in wc.report(cfg)


def _weekly(league="a", risk=.2):
    rows = []
    for week in range(1, 8):
        at = pd.Timestamp("2026-09-08 12:00", tz=wc.ET) + pd.Timedelta(weeks=week - 1)
        for i in range(20):
            rows.append(dict(league=league, season=2026, week=week, horizon="next", logged_at=at,
                             observed_at=at + pd.Timedelta(weeks=1), closes_at=at + pd.Timedelta(days=7, hours=14),
                             player_id=str(i), p_rival=risk, p_ahead=0. if week == 5 else risk / 2,
                             state="rival" if i < 10 else "free", ahead=i < 5 and week != 5,
                             rank=1 if week == 5 else 2, advised=i == 0))
    return pd.DataFrame(rows)


LATE = pd.Timestamp("2026-12-01 12:00", tz=wc.ET)


def test_expanding_fit_cannot_see_revisable_labels_or_other_leagues():
    raw = _weekly()
    result = wc.walk_forward(raw, LATE)
    assert (result.loc[result.week <= 3, "shift"] == 0).all()
    changed = result[result.week > 3]
    assert (changed.q_rival > changed.p_rival).all() and (changed.q_rival < .5).all()
    assert (changed.q_ahead <= changed.q_rival).all()
    assert (changed.loc[changed.week == 5, "q_ahead"] == 0).all()
    assert "Eligible for review" in wc.assessment(wc.paired(result, "rival"))
    assert "Insufficient evidence" in wc.assessment(wc.paired(result, "ahead"))
    # At the week 4 forecast, week 3's last observation is still provisional.
    raw.loc[raw.week >= 3, "state"] = "free"
    rerun = wc.walk_forward(pd.concat([raw, _weekly("b", .8)], ignore_index=True), LATE)
    a = rerun[rerun.league == "a"]
    assert a.loc[a.week == 4, "shift"].equals(result.loc[result.week == 4, "shift"])
    assert not a.loc[a.week == 5, "shift"].equals(result.loc[result.week == 5, "shift"])
    assert (rerun.loc[(rerun.league == "b") & (rerun.week == 4), "shift"] < 0).all()


def test_unknown_order_and_extreme_inputs_are_not_spurious_wins():
    raw = _weekly()
    raw.loc[raw.week == 1, "rank"] = None
    raw.loc[raw.week == 2, "p_ahead"] = .9
    raw.loc[raw.week == 3, "p_ahead"] = None
    raw.loc[raw.week == 4, "p_rival"] = 1.
    raw.loc[raw.week == 6, "p_rival"] = 0.
    raw.loc[raw.week == 7, "p_rival"] = np.nan
    data = wc.walk_forward(raw, LATE)
    assert set(wc.paired(data, "ahead").week) == {4, 5}
    assert len(wc.paired(data, "rival")) == 120
    assert np.isfinite(wc._metrics(wc.paired(data, "rival"))).all()
    with pytest.raises(ValueError, match="multiple forecasts"):
        wc.walk_forward(pd.concat([raw, raw], ignore_index=True), LATE)


def test_evidence_rule_rejects_two_worse_weeks_even_if_average_improves():
    rows = wc.paired(wc.walk_forward(_weekly(), LATE), "rival").copy()
    # Big improvement in two weeks and small regressions in two others.
    rows.loc[rows.week.isin([4, 5]), "q"] = .5
    rows.loc[rows.week.isin([6, 7]), "q"] = .19
    old, new, brier, adjusted = wc._metrics(rows)
    assert new < old and adjusted < brier
    assert "Fails comparison" in wc.assessment(rows)
    assert "regressions 2" in wc.assessment(rows)


def test_dst_and_repeated_week_dont_move_decision(tmp_cfg):
    s = _snap("espn")
    _record(tmp_cfg, s, "2026-10-28 01:15-04:00", "2026-10-28 01:20-04:00", .1)
    _record(tmp_cfg, s, "2026-11-03 22:55-05:00", "2026-11-03 23:00-05:00", .8)
    df = wc.walk_forward(_cases(tmp_cfg), LATE)
    assert len(df) == 4 and df.p_rival.eq(.1).all()
    assert df.closes_at.eq(pd.Timestamp("2026-11-04 02:00-05:00")).all()
    assert df.y_rival.isna().all()


def test_failed_sync_and_events_without_forecasts(tmp_cfg):
    from streamer.league.store import record_sync

    s = _snap("espn")
    ms = int(pd.Timestamp("2026-12-09 04:01-05:00").timestamp() * 1000)
    s._executed_adds = [("1", "1", ms, "WAIVER")]
    wl.observe(tmp_cfg, s)
    record_sync(tmp_cfg, s.week, False, "private failure detail")
    result = wc.report(tmp_cfg)
    assert "1 executed rival waiver" in result
    assert "latest league sync failed" in result and "private" not in result
    assert "No eligible pre-clear" in result
    assert wl.read(tmp_cfg, wl.ODDS).empty
