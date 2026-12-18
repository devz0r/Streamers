"""Advancement from platform results, including title-move counterfactuals."""
import json
from types import SimpleNamespace as NS

import numpy as np
import pytest

from streamer.league import espn, yahoo_web
from streamer.league.model import LeagueSnapshot, settle_lagging_week
from streamer.publish import view_as
from streamer.roster import season
from streamer.roster.page import kpi_tiles
from streamer.roster.title_moves import TitleEngine
from test_season import _league


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(season, "nfl_byes", lambda *args: {})
    monkeypatch.setattr(season, "nfl_opponents", lambda *args: {})


def _game(week, a, b, x, y):
    return dict(week=week, teams=[a, b], scores={a: x, b: y})


def _snap(week, reseed=True):
    s = _league([1.0] * 8)
    s.week = week
    for i, t in enumerate(s.teams):
        t.wins, t.losses, t.points_for = 11-i, 3+i, 1500-20*i
    games = [_game(15, "2", "5", 94, 100), _game(15, "3", "4", 80, 95),
             _game(15, "6", "7", 200, 199),  # consolation
             _game(16, "0", "5", 120, 95), _game(16, "1", "4", 90, 105),
             _game(17, "0", "4", 101, 104)]
    s.rules.update(regular_season_weeks=14, playoff_teams=6, reseed=reseed, schedule=[],
                   playoff_results=[g for g in games if g["week"] < week])
    return s


@pytest.mark.parametrize("week,alive", [(15, {0, 1, 2, 3, 4, 5}), (16, {0, 1, 4, 5}),
                                        (17, {0, 4}), (18, {4})])
def test_only_survivors_can_win_and_only_unfinished_weeks_are_simulated(cfg, week, alive):
    s = _snap(week)
    m = season.SeasonModel(s, cfg, n_sims=500)
    assert m.weeks == list(range(week, 18)) and m.lag == 0
    odds = m.odds()
    assert odds.p_title.sum() == pytest.approx(1)
    assert set(np.flatnonzero(odds.p_title)) == alive
    assert set(np.flatnonzero(odds.p_playoffs)) == set(range(6))
    assert set(np.flatnonzero(odds.p_bye)) == {0, 1}
    assert np.array_equal(odds.exp_wins, [t.wins for t in s.teams])
    assert np.array_equal(m.champion(), odds.champion)
    boost = {"2": m.base_scores[2] + 1000}
    assert np.array_equal(m.champion(boost), m.odds(boost).champion)
    if week > 15:
        assert np.array_equal(m.champion(boost), odds.champion)
    if week == 17:
        # The championship equals the final on identical draws. A tie goes to seed 1.
        scores = m._scores(None)
        assert np.array_equal(odds.champion, np.where(scores[0, :, 0] >= scores[4, :, 0], 0, 4))


@pytest.mark.parametrize("reseed,opp", [(True, "5"), (False, "4")])
def test_semifinal_pairing_after_two_upsets_and_move_pricing(cfg, reseed, opp):
    s = _snap(16, reseed)
    season.attach_playoffs(s, cfg)
    assert s.opponent.team_id == opp
    assert view_as(s, opp).opponent.team_id == "0"
    m = season.SeasonModel(s, cfg, n_sims=50)
    override = {str(i): np.full((50, 2), val) for i, val in enumerate([105, 95, 200, 200, 100, 110, 200, 200])}
    override["0"][:, 1] = 150
    assert (m.champion(override) == (5 if reseed else 0)).all()
    engine = TitleEngine(view_as(s, "2"), cfg, n_sims=100)
    assert engine.base_playoffs == 1 and engine.base == 0 and not any(engine.week_weights.values())


def test_first_round_bye_and_no_spurious_win_tile(cfg):
    s = _snap(15)
    season.attach_playoffs(s, cfg)
    m = season.SeasonModel(s, cfg, n_sims=200)
    assert s.opponent is None and m.week_values("0")[15] == 0
    assert view_as(s, "2").opponent.team_id == "5"
    html = kpi_tiles(s, NS(season=m.odds(), win_probability=1))
    assert "Playoff bye" in html and "Win this week" not in html


def test_unknown_conflicting_or_partial_prior_result_holds_title_odds(cfg):
    for bad in [[], [_game(15, "2", "5", 0, None)], [_game(15, "2", "5", 0, float("nan"))],
                [_game(15, "2", "4", 0, 88)], [_game(15, "2", "5", 1, 3)] * 2]:
        s = _snap(16)
        s.rules["playoff_results"] = bad + s.rules["playoff_results"][1:]
        season.attach_playoffs(s, cfg)
        assert "Week 15" in s._playoff_warning
        assert season.season_odds(s, cfg, n_sims=50) is None
    s = _snap(16)
    s.rules["schedule"] = [[16, "0", "4"]]
    with pytest.raises(season.PlayoffUnavailable):
        season.SeasonModel(s, cfg)


def test_one_game_decided_this_week_other_still_live_and_future_ignored(cfg):
    s = _snap(15)
    s.rules["playoff_results"] = [dict(week=15, teams=["2", "5"], winner="5"),
                                   _game(15, "3", "4", 150, 0),  # live
                                   _game(16, "0", "5", 201, 0)]
    m = season.SeasonModel(s, cfg, n_sims=500)
    assert set(np.flatnonzero(m.odds().p_title)) == {0, 1, 3, 4, 5}
    assert m.week_values("5")[15] == 0


def test_two_leg_round_banks_first_leg_and_respects_tiebreak_and_official_winner(cfg):
    s = _snap(16)
    s.rules.update(playoff_teams=2, playoff_round_weeks=2,
                   playoff_results=[_game(15, "0", "1", 70, 100)])
    s.teams[1].points_for = 1800
    draws = {"0": np.array([[130], [131], [129]]), "1": np.full((3, 1), 100)}
    for tie, expected in [("higher seed", [0, 0, 1]), ("points", [1, 0, 1])]:
        s.rules["playoff_tiebreak"] = tie
        m = season.SeasonModel(s, cfg, n_sims=3)
        assert m.weeks == [16] and m.champion(draws).tolist() == expected
    s.rules["playoff_results"] = [dict(week=16, teams=["0", "1"], winner="1")]
    assert season.SeasonModel(s, cfg, n_sims=3).champion(draws).tolist() == [1]*3


def test_espn_winner_seeds_round_mapping_and_regular_record_freeze(cfg):
    game = dict(matchupPeriodId=15, playoffTierType="WINNERS_BRACKET", winner="AWAY",
                home=dict(teamId=1, pointsByScoringPeriod={"15": 100}), away=dict(teamId=2, pointsByScoringPeriod={"15": 89}))
    rows = [game, dict(game, playoffTierType="LOSERS_CONSOLATION_LADDER"),
            dict(game, away={}), dict(game, matchupPeriodId=17)]
    assert espn.playoff_results(rows, 14, 2, 16) == [dict(week=16, teams=["1", "2"], winner="2")]
    assert espn.playoff_results(rows, 14, 2, 15) == []
    assert espn.playoff_results([dict(game, winner="UNDECIDED")], 14, 2, 16) == [_game(15, "1", "2", 100, 89)]
    s = _snap(16)
    s.rules.update(playoff_teams=2, schedule=[[15, "1", "2"]])
    league = NS(teams=[NS(team_id=1, standing=2), NS(team_id=2, standing=1)],
                espn_request=NS(league_get=lambda params: dict(schedule=rows)))
    espn._postseason(s, league)
    assert not settle_lagging_week(s, {"1": 120, "2": 105}, 15)
    restored = LeagueSnapshot.from_dict(json.loads(s.to_json()))
    assert season.SeasonModel(restored, cfg, n_sims=10).odds().p_title[2] == 1


def test_yahoo_result_must_be_the_requested_week_and_not_a_projection(cfg):
    def html(w, a, b):
        return (f'<a href="/f1/12/matchup?week={w}&mid1=2&mid2=5">game</a>'
                f'<div class="Grid-h-mid"><a href="/f1/12/2">a</a><div class="Fz-lg">{a}</div></div>'
                f'<div class="Grid-h-mid"><a href="/f1/12/5">b</a><div class="Fz-lg">{b}</div>'
                '<div class="Fz-lg F-shade">140</div></div>')
    assert yahoo_web.playoff_results(html(15, 100, 0), "12", 15) == [_game(15, "2", "5", 100, 0)]
    for page in [html(14, 100, 88), html(15, 0, 0), html(15, 99, "-")]:
        assert not yahoo_web.playoff_results(page, "12", 15)
    rules = dict(regular_season_weeks=14)
    yahoo_web._postseason(lambda path: html(15, 20, 90), "12", 16, rules, html(16, 10, 2))
    assert rules["playoff_results"] == [_game(15, "2", "5", 20, 90)]


def test_yahoo_live_scores_wait_for_complete_slate_and_final_is_immutable(cfg, monkeypatch):
    import pandas as pd
    from streamer.league import store

    s = _snap(17)
    s.platform = "yahoo"
    s._current_scoreboard = [_game(17, "0", "4", 112, 113)]
    slate = pd.DataFrame(dict(season=2026, week=17, team=list(range(32)), team_score=10.0))
    monkeypatch.setattr(store, "games_frame", lambda cfg: slate)
    slate.loc[0, "team_score"] = np.nan
    store.apply_byes(s, cfg)
    assert len(np.flatnonzero(season.SeasonModel(s, cfg, 200).odds().p_title)) == 2
    slate.loc[0, "team_score"] = 35
    store.apply_byes(s, cfg)
    m = season.SeasonModel(s, cfg, 200)
    assert m.odds().p_title[4] == 1
    assert (m.champion({"0": m.base_scores[0] + 500}) == 4).all()
    s.rules["playoff_results"].pop()
    assert season.season_odds(s, cfg, 200) is None


def test_playoff_history_is_fixed_across_seeds_and_after_the_final(cfg):
    s = _snap(18)
    for seed in (9, 12):
        engine = TitleEngine(s, cfg, seed=seed, n_sims=20)
        assert engine.base == 0 and engine.moves() == []
        assert engine.model.odds().p_title[4] == 1
        assert not engine.model.weeks


def test_first_leg_just_completed_is_counted_only_once(cfg):
    s = _snap(15)
    s.rules.update(playoff_teams=2, playoff_round_weeks=2, playoff_week_complete=15,
                   playoff_results=[_game(15, "0", "1", 100, 101)])
    m = season.SeasonModel(s, cfg, n_sims=2)
    draws = {"0": np.array([[500, 100], [0, 101]]), "1": np.array([[50, 100], [500, 100]])}
    assert m.champion(draws).tolist() == [1, 0]


def test_last_weeks_opponent_cannot_overwrite_a_finalist_in_team_picker(cfg):
    s = _snap(16)
    s.teams[0].is_mine, s.teams[1].is_mine = False, True
    season.attach_playoffs(s, cfg)
    assert s.opponent.team_id == "4"
    s.week = 17
    s.rules["playoff_results"] = _snap(17).rules["playoff_results"]
    season.attach_playoffs(s, cfg)
    assert s.matchup is None
    assert view_as(s, "4").opponent.team_id == "0"
