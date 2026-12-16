"""Simulated futures: how a player's outlook moves week by week."""

from __future__ import annotations

import numpy as np

from streamer.league.model import PlayerRow
from streamer.roster.futures import simulate


def _p(pid, pos="WR", ros=12.0, team="KC", status="", sd=7.0):
    return PlayerRow(player_id=pid, name=pid, position=pos, team=team, status=status,
                     projection=ros, projection_sd=sd, outcome_sd=sd, ros_value=ros)


def test_uncertainty_about_his_level_grows_with_time():
    f = simulate([_p("a")], weeks=list(range(4, 16)), byes={}, n_sims=4000)
    lv = f.levels[:, 0, :]
    playing = lv > 0
    early = lv[:, 1][playing[:, 1]].std()
    late = lv[:, 10][playing[:, 10]].std()
    # Persistent error (~c*sqrt(12) = 5.2) is there from day one; weekly drift
    # (~0.95/week) adds to it: sqrt(5.2^2 + 10*0.95^2) = 6.0.
    assert late > early * 1.1


def test_byes_score_nothing_and_absences_happen_at_a_plausible_rate():
    f = simulate([_p("a", team="KC")], weeks=[5, 6, 7], byes={"KC": {6}}, n_sims=4000)
    assert (f.scores[:, 0, 1] == 0).all()
    missing = (f.levels[:, 0, 2] == 0).mean()
    assert 0.03 < missing < 0.25


def test_injured_reserve_starts_him_out_for_weeks():
    """Measured 2022-2025: nobody comes straight back, most never do that season."""
    f = simulate([_p("a", status="INJURY_RESERVE")], weeks=list(range(4, 12)), byes={}, n_sims=4000)
    assert (f.scores[:, 0, 0] == 0).all()
    never = (f.played[:, 0, :] == 0).all(axis=1).mean()
    assert 0.35 < never < 0.85


def test_the_next_man_up_gains_while_the_lead_is_out():
    lead, cuff = _p("lead", "RB", 18.0), _p("cuff", "RB", 5.0)
    f = simulate([lead, cuff], weeks=list(range(4, 12)), byes={}, n_sims=4000, heirs=[("lead", "cuff")])
    lead_out = f.levels[:, 0, :] == 0
    cuff_on = f.levels[:, 1, :] > 0
    with_job = f.levels[:, 1, :][lead_out & cuff_on].mean()
    without = f.levels[:, 1, :][~lead_out & cuff_on].mean()
    assert with_job > without + 2.0


def test_the_average_future_stays_near_todays_projection():
    f = simulate([_p("a", ros=12.0)], weeks=list(range(4, 10)), byes={}, n_sims=6000)
    assert 9.5 < f.scores[:, 0, :].mean() < 12.5          # absences pull it a little below


def test_a_rookies_outlook_moves_more_than_a_veterans():
    rookie, vet = _p("rookie"), _p("vet")
    rookie.experience, vet.experience = 0, 6
    f = simulate([rookie, vet], weeks=list(range(4, 16)), byes={}, n_sims=6000)
    k = 11
    spread = [f.levels[:, j, k][f.levels[:, j, k] > 0].std() for j in (0, 1)]
    assert spread[0] > spread[1] * 1.03


def test_the_week_in_progress_plays_at_this_weeks_projection():
    """A great matchup this week, a season-long 10: this week scores like
    this week's 15, later weeks like the season's 10."""
    p = _p("a", "WR", 10.0)
    p.projection = 15.0
    q = _p("b", "WR", 10.0)                                  # no matchup news: the same both ways
    f = simulate([p, q], weeks=[4, 5, 6], byes={}, n_sims=6000)
    this_week = f.scores[:, 0, 0][f.levels[:, 0, 0] > 0].mean()
    later = f.scores[:, 0, 2][f.levels[:, 0, 2] > 0].mean()
    assert 14.0 < this_week < 16.5 and 9.0 < later < 11.5
    assert abs(f.scores[:, 1, 0][f.levels[:, 1, 0] > 0].mean() - 10.0) < 1.0
    # Questionable: his projection folds in the chance he sits; given he
    # plays, he is at full value, and the simulation flips the coin itself.
    r = _p("c", "WR", 10.0, status="QUESTIONABLE")
    r.play_probability, r.projection = 0.8, 8.0
    g = simulate([r], weeks=[4, 5], byes={}, n_sims=6000)
    playing = g.levels[:, 0, 0] > 0
    assert 0.6 < playing.mean() < 0.85                       # the tag, plus the week's fresh injuries
    assert abs(g.scores[:, 0, 0][playing].mean() - 10.0) < 1.0


def test_a_takeover_varies_by_absence_and_can_stick(monkeypatch):
    """Hall out now, Allen next up: how much of the job Allen gets is a draw
    for each absence, and when Hall is back Allen keeps part of it. (Read in
    full: what a manager sees of a change is a separate test.)"""
    import numpy as np

    _with(monkeypatch, visibility={}, projection_noise={})

    lead = _p("lead", "RB", 16.0, status="OUT")
    cuff = _p("cuff", "RB", 6.0)
    cuff.inherited_ros = 1.0                      # already in his season value: played out here instead
    cuff.projection = 11.0                        # this week, starting while Hall is out
    f = simulate([lead, cuff], weeks=list(range(4, 14)), byes={}, n_sims=6000, heirs=[("lead", "cuff")],
                 takeover={"RB": 0.55}, takeover_sd={"RB": 0.8}, kept=0.26)
    first = f.levels[:, 1, 0][f.levels[:, 1, 0] > 0]
    second = f.levels[:, 1, 1][(f.levels[:, 1, 1] > 0) & (f.levels[:, 0, 1] == 0)]
    # Week one plays at this week's projection, around which his share of
    # the job is still a draw: bell cow in some futures, a bystander in others.
    assert 10.0 < first.mean() < 12.0
    assert first.std() > 5.0
    assert np.quantile(first, 0.9) > 16.0
    # Next week, Hall still out: back to the season level (5, less the
    # inherited point) plus the drawn share of the ~11-point gap.
    assert 9.0 < second.mean() < 12.5
    # Futures where Hall has been back for a while: Allen is above where he started.
    lead_back = (f.levels[:, 0, 0] == 0) & (f.levels[:, 0, 6:] > 0).all(axis=1)
    after = f.levels[lead_back, 1, 9]
    assert after[after > 0].mean() > 5.0 + 0.4


def test_an_absence_that_has_already_run_long_tends_to_run_longer():
    """Josh Jacobs had missed all three of his team's games (the exempt
    list, tagged day-to-day). On the measured absence lengths, one already
    three games old is less often back next week and runs longer."""
    fresh = _p("fresh", "RB", 12.0)
    fresh.play_probability = 0.0
    long_out = _p("long", "RB", 12.0)
    long_out.play_probability, long_out.games_missed = 0.0, 3
    f = simulate([fresh, long_out], weeks=list(range(4, 12)), byes={}, n_sims=8000)
    back_next = (f.levels[:, :, 1] > 0).mean(axis=0)
    assert back_next[1] < back_next[0] - 0.03
    games_out = (f.levels == 0).sum(axis=2).mean(axis=0)
    assert games_out[1] > games_out[0] + 0.4


def _with(monkeypatch, **conf):
    import streamer.roster.futures as fut

    base = dict(fut._params())
    base.update(conf)
    monkeypatch.setattr(fut, "_params", lambda: base)


def test_a_player_on_ir_follows_the_measured_return(monkeypatch):
    ir = {"levels": [6.0, 12.0], "missed": [3, 6], "gone": [[1.0] * 3, [0.0] * 3, [0.0] * 3],
          "wait": [0.0, 0.0, 1.0]}
    _with(monkeypatch, ir=ir)
    gone, back = _p("gone", ros=4.0, status="IR"), _p("back", ros=9.0, status="IR")
    f = simulate([gone, back], weeks=list(range(4, 10)), byes={}, n_sims=500)
    assert not f.played[:, 0, :].any()                         # a low player who is gone stays gone
    assert not f.played[:, 1, :2].any()                        # misses exactly two games...
    assert f.played[:, 1, 2].mean() > 0.8                      # ...then plays


def test_a_star_simulated_below_his_number_is_not_a_backup(monkeypatch):
    """The absence hazard reads the projection: a 20-point QB whose hidden
    level is drawn low does not inherit a backup's 46% weekly absence."""
    star = _p("qb", "QB", 20.0)
    _with(monkeypatch, persistent_error=4.0, hazard_on="level")
    by_level = simulate([star], weeks=list(range(4, 14)), byes={}, n_sims=3000).played[:, 0, :].mean()
    _with(monkeypatch, persistent_error=4.0, hazard_on="projection")
    by_projection = simulate([star], weeks=list(range(4, 14)), byes={}, n_sims=3000).played[:, 0, :].mean()
    assert by_projection > by_level + 0.05


def test_a_multiplicative_error_does_not_lift_a_low_players_average(monkeypatch):
    low = _p("low", ros=2.0, sd=1.0)
    common = {"persistent_error": 3.0, "hazard_scale": None, "absence_scale": 0.0, "step": {"WR": 0.0}}
    _with(monkeypatch, error_shape="normal", **common)
    normal = simulate([low], weeks=[4, 5, 6], byes={}, n_sims=8000).scores[:, 0, :].mean()
    _with(monkeypatch, error_shape="lognormal", **common)
    logn = simulate([low], weeks=[4, 5, 6], byes={}, n_sims=8000).scores[:, 0, :].mean()
    # A normal error floored at zero: E[max(2 + 4.2z, 0)] = 2.9.
    assert normal > logn + 0.5 and logn < 2.4


def test_offsets_and_error_scale_move_the_level_and_the_spread(monkeypatch):
    rb = _p("rb", "RB", 6.0)
    flat = {"levels": [4.0, 7.0], "RB": [0.0, 0.0, 0.0]}
    _with(monkeypatch, level_offset=flat, error_scale={"levels": [4.0, 7.0], "RB": [1.0, 1.0, 1.0]},
          absence_scale=0.0, hazard_scale=None, step={"RB": 0.0})
    plain = simulate([rb], weeks=[4, 5, 6, 7], byes={}, n_sims=6000).levels[:, 0, :]
    _with(monkeypatch, level_offset={"levels": [4.0, 7.0], "RB": [0.0, -2.0, 0.0]},
          error_scale={"levels": [4.0, 7.0], "RB": [1.0, 2.0, 1.0]}, absence_scale=0.0, hazard_scale=None,
          step={"RB": 0.0})
    moved = simulate([rb], weeks=[4, 5, 6, 7], byes={}, n_sims=6000).levels[:, 0, :]
    # The week in progress plays at this week's projection; the offset is
    # about the weeks after it.
    assert abs(plain[:, 0].mean() - moved[:, 0].mean()) < 0.3
    assert abs((plain[:, 1:].mean() - moved[:, 1:].mean()) - 2.0) < 0.3
    assert moved[:, 1:].std() / moved[:, 1:].mean() > plain[:, 1:].std() / plain[:, 1:].mean()


def _quiet(monkeypatch, **conf):
    """No absences, no drift and almost no hidden error: what a manager sees
    can only move by luck or by the projection's own noise."""
    base = {"persistent_error": 0.01, "absence_scale": 0.0, "hazard_scale": None, "step": {"WR": 0.0},
            "level_offset": None, "error_scale": None, "projection_noise": {}, "visibility": {}}
    base.update(conf)
    _with(monkeypatch, **base)


def test_a_managers_read_of_a_player_mixes_in_the_luck_of_his_games(monkeypatch):
    """Three hot games move what a manager sees even when the player is
    exactly his projection -- and nothing about the hot games carries on."""
    import numpy as np

    _quiet(monkeypatch)
    f = simulate([_p("a", ros=14.0)], weeks=list(range(4, 14)), byes={}, n_sims=4000)
    seen, later = f.levels[:, 0, 4], f.scores[:, 0, 5:].mean(axis=1)
    assert seen.std() > 1.0                                    # games moved his read
    assert abs(np.corrcoef(seen, later)[0, 1]) < 0.1           # but said nothing about what came next


def test_projection_noise_moves_what_a_manager_sees_not_the_player(monkeypatch):
    import numpy as np

    _quiet(monkeypatch, visibility={"WR": 0.0})
    still = simulate([_p("a", ros=14.0)], weeks=list(range(4, 12)), byes={}, n_sims=3000)
    assert still.levels[:, 0, 5].std() < 0.2
    _quiet(monkeypatch, visibility={"WR": 0.0}, projection_noise={"WR": 2.0})
    noisy = simulate([_p("a", ros=14.0)], weeks=list(range(4, 12)), byes={}, n_sims=3000)
    seen, later = noisy.levels[:, 0, 5], noisy.scores[:, 0, 6:].mean(axis=1)
    assert seen.std() > 2.0 and abs(np.corrcoef(seen, later)[0, 1]) < 0.1
    assert abs(later.mean() - still.scores[:, 0, 6:].mean()) < 0.3     # the player himself is unchanged


def test_a_manager_sees_only_part_of_how_a_player_has_changed(monkeypatch):
    import numpy as np

    _with(monkeypatch, visibility={"WR": 1.0}, projection_noise={})
    full = simulate([_p("a", ros=14.0)], weeks=list(range(4, 12)), byes={}, n_sims=3000, seed=4)
    _with(monkeypatch, visibility={"WR": 0.4}, projection_noise={})
    part = simulate([_p("a", ros=14.0)], weeks=list(range(4, 12)), byes={}, n_sims=3000, seed=4)
    on = (full.levels[:, 0, 6] > 0) & (part.levels[:, 0, 6] > 0)
    assert part.levels[on, 0, 6].std() < 0.6 * full.levels[on, 0, 6].std()
    # The player is the same either way; only the read of him changed.
    assert np.allclose(full.scores, part.scores)


def test_a_confirmed_return_sits_him_exactly_until_then():
    """Jacobs again, week 6: off the exempt list, eligible week 7. With the
    return known he sits this week only (a bye in between is not counted)."""
    p = _p("back", "RB", 12.0, team="GB")
    p.play_probability, p.games_missed, p.return_week = 0.0, 5, 8
    f = simulate([p], weeks=list(range(6, 12)), byes={"GB": {7}}, n_sims=4000)
    assert (f.levels[:, 0, 0] == 0).all()                 # week 6: still out
    back = (f.levels[:, 0, 2] > 0).mean()                 # week 8: back, bar a fresh absence
    p.return_week = None
    g = simulate([p], weeks=list(range(6, 12)), byes={"GB": {7}}, n_sims=4000)
    assert back > 0.9 and back > (g.levels[:, 0, 2] > 0).mean() + 0.2


def test_a_record_of_missed_games_raises_the_odds_of_another_absence():
    from streamer.roster.futures import hazard_mult

    conf = {"hazard_history": {"coef": {"missed_share": 1.3, "prev_missed": 0.4, "no_prev": -0.2},
                               "centre": 0.3, "clip": [0.5, 3.0]}}
    p = _p("a")
    healthy = hazard_mult(p, 6, 6, 17, conf)
    hurt = hazard_mult(p, 3, 6, 9, conf)
    assert healthy < 1.0 < hurt <= 3.0
    assert hazard_mult(p, 6, 6, 17, {}) is None
    assert hazard_mult(_p("k", pos="K"), 6, 6, 17, conf) is None

    weeks = list(range(8, 18))
    played = []
    for mult in (None, 2.5):
        q = _p("a")
        q.hazard_mult = mult
        f = simulate([q], weeks=weeks, byes={}, n_sims=4000, seed=3)
        played.append(f.played[:, 0, :].mean())
    assert played[1] < played[0] - 0.02


def test_a_bye_this_week_is_not_an_absence():
    """On bye his chance to play this week reads 0; that once drew an
    injury's worth of missed games (Josh Allen played 6 of his 10 left)."""
    import numpy as np

    from streamer.league.model import PlayerRow
    from streamer.roster import futures as fut

    bye = PlayerRow(player_id="a", name="a", position="QB", team="BUF", projection=0.0, ros_value=21.4,
                    on_bye=True, play_probability=0.0)
    playing = PlayerRow(player_id="b", name="b", position="QB", team="DET", projection=19.0, ros_value=21.4,
                        play_probability=1.0)
    f = fut.simulate([bye, playing], list(range(7, 18)), {"BUF": {7}}, n_sims=3000)
    weekly = f.played.mean(axis=0)
    assert weekly[0, 0] == 0.0                                  # the bye itself
    # Back the next week, then as anyone a game behind (before the fix he
    # was out the week after the bye in every season and 30% two weeks on).
    assert np.allclose(weekly[0, 1:], weekly[1, :-1], atol=0.04)


def _roled(pid, pos, role, team, ros, sd=7.0):
    p = _p(pid, pos, ros, team, sd=sd)
    p.role = role
    return p


def test_players_in_the_same_game_are_drawn_together():
    """A quarterback's big week is his WR1's too; the defence facing him has a
    bad one. Each player's own distribution is unchanged."""
    qb, wr = _roled("qb", "QB", "QB", "KC", 20.0), _roled("wr", "WR", "WR1", "KC", 14.0)
    dst, other = _roled("d", "DST", "DST", "BUF", 7.0, 4.0), _roled("o", "WR", "WR1", "MIA", 14.0)
    players, weeks = [qb, wr, dst, other], [5, 6]
    opp = {"KC": {5: "BUF", 6: "BUF"}, "BUF": {5: "KC", 6: "KC"}, "MIA": {5: "NYJ", 6: "NYJ"}}
    linked = simulate(players, weeks, {}, n_sims=6000, opponents=opp)
    alone = simulate(players, weeks, {}, n_sims=6000)

    def corr(f, a, b):
        both = f.played[:, a, 0] & f.played[:, b, 0]
        x, y = f.scores[both, a, 0] - f.levels[both, a, 0], f.scores[both, b, 0] - f.levels[both, b, 0]
        return np.corrcoef(x, y)[0, 1]

    assert corr(linked, 0, 1) > 0.2 and abs(corr(alone, 0, 1)) < 0.05
    assert corr(linked, 0, 2) < -0.25
    assert abs(corr(linked, 1, 3)) < 0.05                    # a different game
    on = linked.played[:, 1, 0]
    assert abs(linked.scores[on, 1, 0].mean() - alone.scores[alone.played[:, 1, 0], 1, 0].mean()) < 0.4


def test_a_players_draws_are_his_whatever_else_is_simulated():
    """Common random numbers: the same player gets the same simulated
    seasons whether the list is reordered or another player joins it, so a
    roster change elsewhere does not re-roll everyone's numbers."""
    qb, wr = _roled("qb", "QB", "QB", "KC", 20.0), _roled("wr", "WR", "WR1", "KC", 14.0)
    rb, other = _p("rb", "RB", 11.0, "SF", status="QUESTIONABLE"), _p("o", "WR", 9.0, "MIA")
    rb.play_probability = 0.6
    opp = {"KC": {5: "BUF", 6: "BUF"}, "BUF": {5: "KC", 6: "KC"}, "MIA": {5: "NYJ", 6: "NYJ"},
           "SF": {5: "LA", 6: "LA"}, "LA": {5: "SF", 6: "SF"}}
    weeks = [5, 6]
    a = simulate([qb, wr, rb, other], weeks, {}, n_sims=500, seed=3, opponents=opp)
    b = simulate([other, rb, wr, qb, _p("new", "TE", 6.0, "DEN")], weeks, {}, n_sims=500, seed=3, opponents=opp)
    for pid in ("qb", "wr", "rb", "o"):
        i, j = a.player_ids.index(pid), b.player_ids.index(pid)
        assert np.array_equal(a.scores[:, i, :], b.scores[:, j, :]), pid
    # A different seed is a different simulation.
    c = simulate([qb, wr, rb, other], weeks, {}, n_sims=500, seed=4, opponents=opp)
    assert not np.array_equal(a.scores[:, 0, :], c.scores[:, 0, :])


def test_signing_share_matches_simulation_with_a_bye_and_current_week_excluded(monkeypatch):
    from streamer.data.news import expected_share
    from streamer.roster import futures

    monkeypatch.setattr(futures, "_hazard", lambda pos, risk, conf: np.zeros_like(risk))
    for games in ([14, 16, 17], [15, 16, 17], [], [14]):
        p = _p("vet", team=None)
        p.signing_team, p.signing_odds, p.signing_games = "SEA", 8/12, games
        p.signing_weeks = 1
        p.reported_back = [14, 14]  # cannot replace his signing draw
        share = expected_share(8/12, 0, 4, 1, games_left=len(games), current_game=14 in games)
        f = simulate([p], [14, 15, 16, 17], {}, n_sims=24000)
        assert not f.played[:, 0, 0].any()
        assert abs(f.played.mean() - share) < .01
    assert expected_share(8/12, 0, 0, 1) == 0
    assert expected_share(8/12, 0, 3, 1) == 1/6
