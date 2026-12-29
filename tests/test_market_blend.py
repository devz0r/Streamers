"""Blending sportsbook-implied points into projections."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fixtures_league import snapshot
from streamer.league.model import PlayerRow
from streamer.roster.vegas import blend_market, fit_market_weight, vegas_lineup


def test_blend_moves_toward_the_market_by_book_depth(cfg):
    snap = snapshot(week=3)
    a, b = snap.my_team.roster[4], snap.my_team.roster[5]       # WR 14.0, WR 11.0
    a.vegas_points, a.vegas_books = 20.0, 3
    b.vegas_points, b.vegas_books = 20.0, 1
    blend_market(snap, cfg, weight=0.4)
    assert a.projection == 14.0 + 0.4 * 6.0 and a.pre_market_projection == 14.0
    assert b.projection == round(11.0 + 0.4 * 0.6 * 9.0, 2)    # one book counts for less


def test_blend_respects_injury_tags_and_locks(cfg):
    q = PlayerRow(player_id="q", name="q", position="WR", projection=7.5, play_probability=0.75,
                  vegas_points=14.0, vegas_books=3)
    done = PlayerRow(player_id="d", name="d", position="WR", projection=10.0, locked=True,
                     actual_points=28.4, vegas_points=12.0, vegas_books=3)
    snap = snapshot(week=3)
    snap.free_agents = [q, done]
    blend_market(snap, cfg, weight=0.5)
    assert q.projection == round(0.75 * (0.5 * 10.0 + 0.5 * 14.0), 2)
    assert done.projection == 10.0 and done.market_weight == 0.0


def test_weight_is_the_prior_until_enough_games(forecast_cfg):
    tmp_cfg = forecast_cfg
    w, n = fit_market_weight(tmp_cfg, history=pd.DataFrame(columns=["player_id", "season", "week",
                                                                     "fantasy_points_ppr"]))
    assert w == 0.4 and n == 0


def test_weight_is_fitted_and_shrunk_once_the_log_fills(forecast_cfg):
    tmp_cfg = forecast_cfg
    rng = np.random.default_rng(0)
    n = 900
    truth = rng.uniform(4, 20, n)
    log_ = pd.DataFrame({
        "season": 2026, "week": np.repeat(np.arange(1, 10), 100), "player_id": [f"p{i}" for i in range(n)],
        "nfl_id": [f"n{i}" for i in range(n)], "projection": truth + rng.normal(0, 4, n),
        "vegas_points": truth + rng.normal(0, 1, n),              # a much sharper market
        "vegas_version": 2,                                        # built the current way
    })
    path = tmp_cfg.results_dir / "skill_log.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    log_.assign(team="KC", logged_at="2026-09-01T00:00:00Z").to_parquet(path)
    hist = pd.DataFrame({"player_id": log_["nfl_id"], "season": 2026, "week": log_["week"],
                         "fantasy_points_ppr": truth + rng.normal(0, 0.5, n)})
    w, used = fit_market_weight(tmp_cfg, history=hist)
    assert used == n and 0.7 < w < 0.95                          # well above the 0.4 prior


def test_market_lineup_keeps_locked_starters_and_final_scores(cfg):
    snap = snapshot(week=3)
    roster = {p.player_id: p for p in snap.my_team.roster}
    roster["9"].locked, roster["9"].actual_points = True, 1.5    # TE starter, played badly
    roster["10"].vegas_points = 12.0                            # bench TE the market loves
    roster["7"].locked = True                                   # bench WR, game started
    roster["7"].vegas_points = 30.0
    lu = vegas_lineup(snap, cfg)
    assert [p.player_id for p in lu.starters["TE"]] == ["9"]   # locked in his slot
    assert "7" not in lu.player_ids                             # cannot come off the bench


def test_the_consensus_projection_is_blended_beside_the_market(cfg):
    both = PlayerRow(player_id="b", name="b", position="WR", projection=10.0, vegas_points=14.0, vegas_books=3,
                     fp_projection=12.0)
    expert = PlayerRow(player_id="e", name="e", position="RB", projection=8.0, fp_projection=10.0)
    benched = PlayerRow(player_id="z", name="z", position="RB", projection=6.0, fp_projection=0.0)
    hurt = PlayerRow(player_id="h", name="h", position="WR", projection=7.5, play_probability=0.75,
                     fp_projection=12.0)
    snap = snapshot(week=3)
    snap.free_agents = [both, expert, benched, hurt]
    blend_market(snap, cfg, weight=0.3, consensus_weight=0.25)
    assert both.projection == round(10.0 + 0.3 * 4.0 + 0.25 * 2.0, 2)
    assert (both.market_weight, both.consensus_weight) == (0.3, 0.25)
    assert expert.projection == 8.5 and expert.market_weight == 0.0
    assert benched.projection == 6.0 and benched.consensus_weight == 0.0     # a zero says he sits
    assert hurt.projection == round(0.75 * (10.0 + 0.25 * 2.0), 2)            # on the if-he-plays number


def test_both_weights_are_fitted_together_from_the_logs(forecast_cfg):
    tmp_cfg = forecast_cfg
    from streamer.data import fantasypros as fp
    from streamer.roster.vegas import fit_week_weights

    rng = np.random.default_rng(1)
    n = 900
    truth = rng.uniform(4, 20, n)
    week = np.repeat(np.arange(1, 10), 100)
    ids = [f"n{i}" for i in range(n)]
    priced = rng.random(n) < 0.5                                   # the market prices half of them
    log_ = pd.DataFrame({"season": 2026, "week": week, "player_id": ids, "nfl_id": ids,
                         "projection": truth + rng.normal(0, 4, n),
                         "vegas_points": np.where(priced, truth + rng.normal(0, 3, n), np.nan),
                         "vegas_version": 2})
    path = tmp_cfg.results_dir / "skill_log.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    log_.assign(team="KC", logged_at="2026-09-01T00:00:00Z").to_parquet(path)
    pd.DataFrame({"season": 2026, "week": week, "nfl_id": ids,
                  "logged_at": "2026-09-01T00:00:00Z", "fp_projection": truth + rng.normal(0, 1, n)}).to_parquet(fp.log_path(tmp_cfg))
    hist = pd.DataFrame({"player_id": ids, "season": 2026, "week": week,
                         "fantasy_points_ppr": truth + rng.normal(0, 0.5, n)})
    w = fit_week_weights(tmp_cfg, history=hist)
    assert w.market_games == priced.sum() and w.consensus_games == n
    assert w.consensus > 0.6 and w.consensus > w.market          # the sharper source earns more
    # Too few graded games: the starting weights.
    small = fit_week_weights(tmp_cfg, history=hist[hist.week == 1])
    assert (small.market, small.consensus) == (0.4, 0.3)


def test_the_lineup_says_where_its_numbers_come_from_and_what_is_missing(cfg):
    from streamer.roster.page import _sources
    from streamer.roster.vegas import WeekWeights

    snap = snapshot(week=3)
    snap._week_weights = WeekWeights(market=0.26, market_games=201, consensus=0.3, consensus_games=13)
    for p in snap.my_team.roster[:5]:
        p.consensus_weight = 0.3
    text = _sources(snap, cfg)
    assert "none in this week's numbers yet" in text                 # no props bought
    assert "<b>30%</b> (5 of your" in text and "13 so far" in text
    assert "FantasyPros" in text and "waiver adds and drops" in text
    snap.my_team.roster[0].market_weight = 0.26
    assert "measured on 201 graded games" in _sources(snap, cfg)



def test_vegas_numbers_built_the_old_way_do_not_set_the_markets_weight(forecast_cfg):
    tmp_cfg = forecast_cfg
    """Built before the shape and fill fix they ran about 1.5 a game low:
    the prior stands until enough rows built the new way are graded."""
    import numpy as np
    import pandas as pd
    import pytest

    from streamer.roster.vegas import fit_week_weights

    rng = np.random.default_rng(1)
    n = 400
    truth = rng.uniform(4, 20, n)
    log_ = pd.DataFrame({"season": 2026, "week": rng.integers(1, 6, n), "player_id": [f"p{i}" for i in range(n)],
                         "nfl_id": [f"n{i}" for i in range(n)], "position": "WR", "projection": truth + 3.0,
                         "vegas_points": truth + rng.normal(0, 1, n)})
    path = tmp_cfg.results_dir / "skill_log.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    log_.assign(team="KC", logged_at="2026-09-01T00:00:00Z").to_parquet(path)
    hist = pd.DataFrame({"player_id": log_["nfl_id"], "season": 2026, "week": log_["week"], "fantasy_points_ppr": truth})
    w = fit_week_weights(tmp_cfg, history=hist)
    assert w.market_games == 0 and w.market == pytest.approx(0.4)


def test_sleeper_blends_last_on_the_if_he_plays_number(cfg):
    snap = snapshot(week=3)
    a = snap.my_team.roster[4]                                   # WR 14.0
    a.vegas_points, a.vegas_books, a.sleeper_projection = 20.0, 3, 10.0
    blend_market(snap, cfg, weight=0.4, sleeper_weight=0.25)
    after_market = 14.0 + 0.4 * 6.0
    assert a.projection == round(after_market + 0.25 * (10.0 - after_market), 2)
    assert a.sleeper_weight == 0.25 and a.pre_market_projection == 14.0


def test_sleeper_alone_moves_a_player_with_no_other_second_forecast(cfg):
    q = PlayerRow(player_id="q", name="q", position="WR", projection=8.0, play_probability=0.5,
                  sleeper_projection=12.0)
    snap = snapshot(week=3)
    snap.free_agents = [q]
    blend_market(snap, cfg, weight=0.4, sleeper_weight=0.5)
    assert q.projection == round(0.5 * (16.0 + 0.5 * (12.0 - 16.0)), 2)


def test_sleeper_weight_comes_from_config_and_missing_values_are_ignored(cfg):
    snap = snapshot(week=3)
    a, b = snap.my_team.roster[4], snap.my_team.roster[5]
    a.sleeper_projection = 20.0                                   # b has none
    blend_market(snap, cfg, weight=0.4)
    w = float(cfg.raw["roster"]["sleeper_projection"]["weight"])
    assert w > 0 and a.projection == round(14.0 + w * 6.0, 2) and b.sleeper_weight == 0.0


def test_the_platform_step_comes_last_and_only_for_untagged_players(cfg):
    snap = snapshot(week=3)
    a = snap.my_team.roster[4]                                   # WR 14.0, no injury tag
    a.vegas_points, a.vegas_books, a.sleeper_projection, a.platform_projection = 20.0, 3, 10.0, 18.0
    q = PlayerRow(player_id="q", name="q", position="WR", projection=7.5, play_probability=0.75, status="QUESTIONABLE",
                  vegas_points=14.0, vegas_books=3, platform_projection=16.0)
    snap.free_agents = [q]
    blend_market(snap, cfg, weight=0.4, sleeper_weight=0.25, platform_weight=0.5)
    after_sleeper = 14.0 + 0.4 * 6.0 + 0.25 * (10.0 - (14.0 + 0.4 * 6.0))
    assert a.pre_platform_projection == round(after_sleeper, 2) and a.platform_catch_up == 0.5
    assert a.projection == round(after_sleeper + 0.5 * (18.0 - after_sleeper), 2)
    # A tagged player's number already counts his chance to play; the platform's step leaves him be.
    assert q.platform_catch_up == 0.0 and q.projection == round(0.75 * (0.6 * 10.0 + 0.4 * 14.0), 2)


def test_no_platform_step_without_its_weight_or_the_platforms_number(cfg):
    snap = snapshot(week=3)
    a, b = snap.my_team.roster[4], snap.my_team.roster[5]       # WR 14.0, WR 11.0
    a.platform_projection = 18.0
    b.platform_projection = 0.0                                  # the platform projects nothing
    blend_market(snap, cfg, weight=0.4, sleeper_weight=0.0)
    assert a.projection == 14.0 and a.platform_catch_up == 0.0
    blend_market(snap, cfg, weight=0.4, sleeper_weight=0.0, platform_weight=0.5)
    assert a.projection == 16.0 and b.projection == 11.0 and b.platform_catch_up == 0.0


def test_the_platform_step_is_fitted_on_the_number_before_it(forecast_cfg):
    tmp_cfg = forecast_cfg
    from streamer.roster.vegas import fit_platform_catch_up

    rng = np.random.default_rng(1)
    n = 900
    truth = rng.uniform(4, 20, n)
    before = truth + rng.normal(0, 3, n)
    plat = truth + rng.normal(0, 3, n)                          # as sharp as ours, its own errors: half way
    log_ = pd.DataFrame({
        "season": 2026, "week": np.repeat(np.arange(1, 10), 100), "player_id": [f"p{i}" for i in range(n)],
        "nfl_id": [f"n{i}" for i in range(n)], "status": "", "pre_platform_projection": before,
        "blended_projection": before + 0.5 * (plat - before),     # what was shown, after a step already taken
        "platform_projection": plat})
    yahoo = tmp_cfg.for_profile("yahoo")
    path = yahoo.results_dir / "skill_log.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    log_.assign(team="KC", logged_at="2026-09-01T00:00:00Z").to_parquet(path)
    hist = pd.DataFrame({"player_id": log_["nfl_id"], "season": 2026, "week": log_["week"],
                         "fantasy_points_ppr": truth + rng.normal(0, 0.5, n)})
    w, used = fit_platform_catch_up(yahoo, hist)
    kept = int(((before > 0) & (plat > 0.5)).sum())                # a number of 0 or less says nothing
    assert used == kept and abs(w - 0.5 * kept / (kept + 300)) < 0.08   # about half way, shrunk toward the prior 0
    assert fit_platform_catch_up(tmp_cfg.for_profile("espn"), hist) == (0.0, 0)   # no step in that profile
    w_few, used_few = fit_platform_catch_up(yahoo, hist.head(100))
    assert used_few < 150 and w_few == 0.0                        # too few graded games: the prior


def test_no_platform_step_for_defences_and_kickers(cfg):
    """Held out on Yahoo 2026, the step made D/ST and K numbers worse."""
    snap = snapshot(week=3)
    d = PlayerRow(player_id="sea", name="Seahawks", position="DST", projection=10.98, platform_projection=9.03)
    k = PlayerRow(player_id="k", name="K", position="K", projection=9.0, platform_projection=7.0)
    w = snap.my_team.roster[4]
    w.platform_projection = 18.0
    snap.free_agents = [d, k]
    blend_market(snap, cfg, weight=0.0, sleeper_weight=0.0, platform_weight=0.615)
    assert d.projection == 10.98 and d.platform_catch_up == 0.0
    assert k.projection == 9.0 and k.platform_catch_up == 0.0
    assert w.platform_catch_up == 0.615


def test_an_unpriced_quarterback_in_a_priced_game_is_a_backup(cfg):
    from streamer.roster.vegas import BACKUP_QB_SHARE, backup_quarterbacks

    snap = snapshot(week=3)
    wr = PlayerRow(player_id="w", name="W", position="WR", team="IND", projection=12.0, vegas_points=13.0)
    starter = PlayerRow(player_id="s", name="Jones", position="QB", team="IND", projection=17.0, vegas_points=18.0)
    backup = PlayerRow(player_id="b", name="Richardson", position="QB", team="IND", projection=12.77, depth_order=2)
    named = PlayerRow(player_id="n", name="Named", position="QB", team="IND", projection=11.0, starter_call="start")
    first = PlayerRow(player_id="f", name="First", position="QB", team="IND", projection=14.0, depth_order=1)
    other = PlayerRow(player_id="o", name="Elsewhere", position="QB", team="MIN", projection=13.68)    # game not priced
    snap.free_agents = [wr, starter, backup, named, first, other]
    n = backup_quarterbacks(snap, cfg)
    assert n == 1 and backup.projection == round(12.77 * BACKUP_QB_SHARE, 2)
    assert "no passing props" in backup.signals[-1]
    assert starter.projection == 17.0 and named.projection == 11.0 and first.projection == 14.0
    assert other.projection == 13.68


def test_a_game_priced_days_early_says_nothing_about_who_starts(cfg):
    """On a Tuesday books post Sunday's lines a few players at a time: a quarterback they have not reached yet
    is not a backup, though the lines that are up still count for the players who have them."""
    from datetime import UTC, datetime

    from streamer.data import sgo
    from streamer.data.props import PropsResult
    from streamer.roster.vegas import attach, backup_quarterbacks

    snap = snapshot(week=3)
    wr = PlayerRow(player_id="w", name="Early Wideout", position="WR", team="IND", projection=12.0)
    qb = PlayerRow(player_id="b", name="Not Posted", position="QB", team="IND", projection=12.77, depth_order=2)
    snap.free_agents = [wr, qb]
    frame = pd.DataFrame([{"event_id": "sun", "bookmaker": b, "market": "m", "stat": "receiving_yards", "kind": "normal",
                           "player": "Early Wideout", "line": 64.5, "over_price": -110.0, "under_price": -110.0,
                           "yes_price": None} for b in ("fanduel", "caesars")])
    pulled = PropsResult(frame, datetime.now(UTC), events=1)
    sgo.EARLY.add("sun")
    try:
        attach(snap, cfg, prefetched=pulled)
        assert wr.vegas_points is not None and backup_quarterbacks(snap, cfg) == 0 and qb.projection == 12.77
    finally:
        sgo.EARLY.clear()
    attach(snap, cfg, prefetched=pulled)                       # four days out, the same gap is a backup
    assert backup_quarterbacks(snap, cfg) == 1


def test_quarterback_evidence_is_frozen_at_the_discount_and_survives_refresh(forecast_cfg):
    tmp_cfg = forecast_cfg
    from streamer.roster.vegas import log_projections

    for profile in ("espn", "yahoo"):
        cfg = tmp_cfg.for_profile(profile)
        snap = snapshot()
        snap.profile = snap.platform = profile

        def qb(pid, **kwargs):
            return PlayerRow(player_id=pid, name=pid, position="QB", team=kwargs.pop("team", "LAR"),
                             projection=10., model_projection=10., ros_value=14., **kwargs)

        backup = qb("reserve", platform_projection=14., starter_call="benched", depth_order=2)
        # This teammate contributes to pricing even though absent from the log.
        wr = PlayerRow(player_id="line", name="Line", position="WR", team="LA",
                       projection=None, vegas_points=0.)
        snap.teams = []
        snap.free_agents = [backup, wr, qb("first", depth_order=1), qb("named", starter_call="start"),
                            qb("tag", status="QUESTIONABLE"), qb("sole", team="SEA", vegas_points=13.),
                            qb("none", team="MIN")]
        blend_market(snap, cfg, weight=0., sleeper_weight=0., platform_weight=.5)
        assert (backup.projection, backup.model_projection, backup.ros_value) == (4.2, 3.5, 14.)
        assert "qb_pre_discount" not in snap.to_json()
        backup.depth_order, backup.starter_call, wr.vegas_points = 1, "start", None
        before = snap.to_json()
        assert log_projections(snap, cfg) == 6
        assert before == snap.to_json()
        path = cfg.results_dir / "skill_log.parquet"
        rows = pd.read_parquet(path).set_index("player_id")
        assert rows.logged_at.nunique() == 1
        r = rows.loc["reserve"]
        assert (r.projection, r.qb_pre_discount, r.blended_projection) == (10., 12., 4.2)
        assert r.qb_team_priced and r.qb_teammate_priced and not r.qb_has_prop
        assert r.qb_depth_order == 2 and r.qb_starter_call == "benched"
        assert r.qb_discount_applied and r.qb_multiplier == .35
        assert rows.qb_discount_applied.sum() == 1
        from scripts.audit_qb_discounts import audit

        assert audit(rows) == (6, 1, 0)
        altered = rows.copy()
        altered.loc["reserve", "blended_projection"] = 12.
        assert audit(altered) == (6, 1, 1)
        assert rows.loc["sole"].qb_has_prop and not rows.loc["sole"].qb_teammate_priced
        assert not rows.loc["none"].qb_team_priced
        assert rows.loc["named"].qb_starter_call == "start"
        assert rows.loc["first"].qb_depth_order == 1
        for row in rows.itertuples():
            assert round(row.qb_pre_discount * row.qb_multiplier, 2) == row.blended_projection

        backup.locked = True
        blend_market(snap, cfg, weight=0., sleeper_weight=0.)
        log_projections(snap, cfg)
        again = pd.read_parquet(path).set_index("player_id")
        assert len(again) == 6 and again.loc["reserve"].logged_at == r.logged_at
        assert again.loc["reserve"].qb_discount_applied
        assert not again.loc["first"].qb_team_priced


def test_missing_quarterback_rule_evidence_stays_unknown(forecast_cfg):
    tmp_cfg = forecast_cfg
    from streamer.roster.vegas import log_projections

    snap = snapshot()
    snap.teams = []
    snap.free_agents = [PlayerRow(player_id="a", name="A", team="SEA", position="QB", projection=8.)]
    log_projections(snap, tmp_cfg)
    snap.week += 1
    blend_market(snap, tmp_cfg, weight=0., sleeper_weight=0.)
    log_projections(snap, tmp_cfg)
    rows = pd.read_parquet(tmp_cfg.results_dir / "skill_log.parquet").sort_values("week")
    assert rows.iloc[0].filter(like="qb_").isna().all()
    assert rows.iloc[1].qb_multiplier == 1 and not rows.iloc[1].qb_discount_applied
    assert pd.isna(rows.iloc[1].qb_depth_order)
