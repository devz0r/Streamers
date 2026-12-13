"""Counting a finished week the platform's standings have not counted yet."""

from __future__ import annotations

from types import SimpleNamespace as NS

from streamer.league.model import LeagueSnapshot, TeamRow, settle_lagging_week


def _snap(record=(6, 6), week=14, median=False):
    teams = [TeamRow(team_id=str(i), name=f"T{i}", roster=[], wins=record[0], losses=record[1], points_for=1000.0 + i)
             for i in range(1, 5)]
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026, week=week,
                          slots={}, bench_size=0, teams=teams, free_agents=[], matchup=None, synced_at="",
                          rules={"median_game": median, "schedule": [[13, "1", "2"], [13, "3", "4"], [14, "1", "3"], [14, "2", "4"]]})


def test_a_week_the_standings_lag_is_counted_from_the_scoreboard():
    s = _snap()
    assert settle_lagging_week(s, {"1": 120.5, "2": 99.0, "3": 101.0, "4": 101.0}, 13)
    t = {x.team_id: x for x in s.teams}
    assert (t["1"].wins, t["1"].losses, t["2"].losses) == (7, 6, 7)
    assert (t["3"].ties, t["4"].ties) == (1, 1)                       # level scores: a tie on both
    assert t["1"].points_for == 1121.5 and t["4"].points_for == 1105.0
    assert s.rules["settled_week"] == 13


def test_nothing_is_counted_twice_or_half_known():
    s = _snap(record=(7, 6))                                          # the standings already count week 13
    assert not settle_lagging_week(s, {"1": 1, "2": 2, "3": 3, "4": 4}, 13)
    s = _snap()
    assert not settle_lagging_week(s, {"1": 120.5, "2": 99.0, "3": 101.0}, 13)      # a game without its score
    assert all(t.wins == 6 for t in s.teams)
    assert not settle_lagging_week(_snap(median=True), {"1": 1, "2": 2, "3": 3, "4": 4}, 13)


def test_espn_box_scores_give_each_teams_points_and_the_schedule_gives_the_opponent():
    from streamer.league.espn import scheduled_opponent_id, settle_from_box_scores, week_scores

    box = [NS(home_team=NS(team_id=1), away_team=NS(team_id=2), home_score=120.5, away_score=99.0),
           NS(home_team=NS(team_id=3), away_team=NS(team_id=4), home_score=88.0, away_score=101.0)]
    assert week_scores(box) == {"1": 120.5, "2": 99.0, "3": 88.0, "4": 101.0}
    assert scheduled_opponent_id({"schedule": [[14, "1", "3"], [14, "2", "4"]]}, 14, "3") == "1"
    s = _snap()
    league = NS(box_scores=lambda w: (_ for _ in ()).throw(AssertionError("already held")))
    assert settle_from_box_scores(s, league, 14, last_week_box=box)          # the stale pull is last week's scoreboard
    assert {t.team_id: t.wins for t in s.teams} == {"1": 7, "2": 6, "3": 6, "4": 7}


def test_yahoo_league_page_scores():
    from streamer.league.yahoo_web import league_week_scores

    def row(a, sa, pa, b, sb, pb):
        return (f'<li><div class="Grid-h-mid Nowrap Ta-start"><a href="/f1/123456/{a}">Team {a}</a>'
                f'<div class="Grid-u-1-4"><div class="Ta-end Pend-lg"><div class="Fz-lg Fw-b">{sa}</div>'
                f'<div class="F-shade">{pa}</div></div></div></div><div class="Grid-h-mid Nowrap Ta-end">'
                f'<div class="Grid-u-1-4"><div class="Pstart-lg Ta-start"><div class="Fz-lg">{sb}</div>'
                f'<div class="F-shade">{pb}</div></div></div><a href="/f1/123456/{b}">Team {b}</a></div>'
                f'<a href="/f1/123456/matchup?week=13&mid1={a}&mid2={b}">View</a></li>')

    html = "<ul>" + row(5, "160.08", "152.84", 14, "148.68", "135.49") + row(1, "142.32", "136.60", 9, "102.42", "124.31") + "</ul>"
    assert league_week_scores(html, "123456") == {"5": 160.08, "14": 148.68, "1": 142.32, "9": 102.42}
    assert league_week_scores("<div class='Grid-h-mid'>nothing</div>", "123456") == {}
