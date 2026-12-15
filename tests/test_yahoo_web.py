"""Parsing Yahoo's fantasy pages, against fixtures rebuilt from the probed markup."""

from __future__ import annotations

import pytest

from fixtures_yahoo_web import (
    LEAGUE,
    free_agent_page,
    league_page,
    league_week_page,
    matchup_page,
    settings_page,
    team_page,
)
from streamer.league.yahoo_web import (
    _describe_tables,
    matchup_pairs,
    my_team_id,
    opponent_id,
    parse_free_agents,
    parse_roster,
    parse_settings,
    parse_standings,
    scrub_title,
)


def _by_name(players):
    return {p.name: p for p in players}


def test_roster_players_slots_and_bench():
    players, slots, bench = parse_roster(team_page())
    names = _by_name(players)
    assert len(players) == 11                        # the empty RB slot is skipped
    assert slots == {"QB": 1, "WR": 2, "RB": 2, "TE": 1, "FLEX": 1, "K": 1, "DST": 1}
    assert bench == 2

    qb = names["Quinn Arrow"]
    assert (qb.position, qb.team, qb.slot) == ("QB", "LA", "QB")      # LAR -> LA
    assert qb.platform_projection == pytest.approx(17.84)
    assert qb.percent_owned == pytest.approx(97.0)
    assert qb.player_id == "101"


def test_multi_position_flex_and_defense():
    names = _by_name(parse_roster(team_page())[0])
    flex = names["Flex Man"]
    assert flex.slot == "FLEX" and flex.position == "RB" and flex.team == "WAS"
    assert {"RB", "WR", "FLEX"} <= set(flex.eligible_slots)

    dst = names["Tampa Bay"]
    assert (dst.position, dst.team, dst.slot) == ("DST", "TB", "DST")
    assert names["Kip Kick"].position == "K"


def test_injury_tags_and_ir_slot():
    names = _by_name(parse_roster(team_page())[0])
    assert names["Wade Runner"].status == "Q" and names["Wade Runner"].is_questionable
    ir = names["Ira Hurt"]
    assert ir.slot == "IR" and ir.in_ir_slot and ir.is_out
    assert ir.platform_projection is None             # "–" is no projection, not zero
    assert names["Quinn Arrow"].status == ""


def test_standings_and_league_name():
    name, teams = parse_standings(league_page(), LEAGUE)
    assert name == "Test League"
    by_id = {t["team_id"]: t for t in teams}
    assert set(by_id) == {"2", "5", "6"}
    assert by_id["2"]["name"] == "Alpha Squad"
    assert (by_id["2"]["wins"], by_id["2"]["losses"], by_id["2"]["ties"]) == (2, 0, 0)
    assert by_id["5"]["points_for"] == pytest.approx(230.1)
    # The Waiver and Moves columns: claim order and pickups so far.
    assert [by_id[t]["waiver_rank"] for t in ("2", "5", "6")] == [3, 1, 2]
    assert [by_id[t]["moves"] for t in ("2", "5", "6")] == [0, 4, 7]


def test_settings_give_the_season_structure():
    rules = parse_settings(settings_page("6 teams - Week 15, 16 and 17 (ends Monday, Jan 4)"))
    assert rules["playoff_teams"] == 6 and rules["regular_season_weeks"] == 14
    assert rules["playoff_round_weeks"] == 1
    assert rules["waiver"] == "priority" and rules["waiver_order"] == "rolling"
    assert rules["reseed"] is True and rules["median_game"] is False
    assert rules["playoff_tiebreak"] == "higher seed"
    assert rules["ir_slots"] == 2
    assert rules["trade_deadline"] == "2026-11-21"
    assert parse_settings(settings_page(positions="QB, RB, BN"))["ir_slots"] == 0
    # Two-week rounds: four teams over weeks 14-17.
    two = parse_settings(settings_page("4 teams - Week 14, 15, 16 and 17", waiver="FAAB", reseed="No"))
    assert two["regular_season_weeks"] == 13 and two["playoff_round_weeks"] == 2
    assert two["waiver"] == "faab" and two["reseed"] is False
    assert parse_settings("<html>Sign in</html>") == {}


def test_trade_deadline_dates_read_in_any_common_form():
    from streamer.league.yahoo_web import parse_date

    assert parse_date("Nov 21, 2026") == "2026-11-21"
    assert parse_date("Saturday, November 21, 2026") == "2026-11-21"
    assert parse_date("Nov 21", 2026) == "2026-11-21"
    assert parse_date("Jan 2", 2026) == "2027-01-02"
    assert parse_date("No trades") is None


def test_matchup_links_give_the_schedule():
    html = league_week_page([(5, "6", "2"), (5, "5", "9"), (5, "2", "6")])
    assert matchup_pairs(html, LEAGUE) == {(5, "2", "6"), (5, "5", "9")}
    assert matchup_pairs(html, "999") == set()


def test_probe_output_never_prints_names():
    """Workflow logs are public: table headers can be managers' names (the
    matchup table's columns are the two teams) and the league page's title
    is the league's name."""
    html = ('<table class="Tst-table"><tr><th>Devon Somebody</th><th>Category</th>'
            '<th>Pts</th></tr></table>')
    line = _describe_tables(html)[0]
    assert "Devon" not in line and "Pts" in line
    assert scrub_title("Lab Rats + Fam | Fantasy Football | Yahoo! Sports") == \
        "«t14» | Fantasy Football | Yahoo! Sports"
    assert scrub_title("Scoring &amp; Settings | Fantasy Football | Yahoo! Sports").startswith("Scoring")


def test_my_team_and_opponent_are_found_without_extra_secrets():
    assert my_team_id(league_page(), LEAGUE) == "5"
    assert opponent_id(matchup_page("5", "6"), LEAGUE, "5") == "6"
    # Ambiguous or absent: say so rather than guess.
    assert opponent_id("<html></html>", LEAGUE, "5") is None


def test_free_agent_projection_only_trusted_when_the_page_says_so():
    """A season total mistaken for a weekly projection would poison the blend."""
    projected = _by_name(parse_free_agents(free_agent_page(projected=True, week=3), 3))
    assert projected["Fay Agent"].platform_projection == pytest.approx(16.4)
    assert projected["Fay Agent"].percent_owned == pytest.approx(41.0)
    assert projected["Fay Agent"].slot == "FA" and projected["Fay Agent"].team == "MIN"

    season = _by_name(parse_free_agents(free_agent_page(projected=False, week=3), 3))
    assert season["Fay Agent"].platform_projection is None
    assert season["Walt Wire"].percent_owned == pytest.approx(12.0)


def test_logged_out_page_parses_to_nothing_rather_than_garbage():
    assert parse_roster("<html><body>Sign in</body></html>") == ([], {}, 0)
    assert parse_standings("<html></html>", LEAGUE) == ("", [])
    assert parse_free_agents("<html></html>", 3) == []


class _FakeResp:
    def __init__(self, url, text, status=200):
        self.url, self.text, self.status_code = url, text, status
        self.content = text.encode()

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _FakeSession:
    def __init__(self, pages, logged_out=False):
        self.pages, self.logged_out, self.asked = pages, logged_out, []

    def get(self, url, timeout=None):
        self.asked.append(url)
        if self.logged_out:
            return _FakeResp("https://login.yahoo.com/?done=x", "Sign in to Yahoo")
        for needle, html in self.pages:
            if needle in url:
                return _FakeResp(url, html)
        return _FakeResp(url, "<html></html>")


def _pages():
    return [
        (f"/f1/{LEAGUE}/players", free_agent_page(True, 3)),
        (f"/f1/{LEAGUE}/matchup", matchup_page("5", "6")),
        (f"/f1/{LEAGUE}/settings", settings_page()),
        (f"/f1/{LEAGUE}/5?", team_page("1")),
        (f"/f1/{LEAGUE}/6?", team_page("2")),
        (f"/f1/{LEAGUE}/2?", team_page("3")),
        (f"/f1/{LEAGUE}?matchup_week=4&", league_week_page([(4, "2", "5")])),
        (f"/f1/{LEAGUE}", league_week_page([(3, "5", "6")])),
    ]


def test_snapshot_assembles_from_the_website(monkeypatch):
    import streamer.league.yahoo_web as yw

    fake = _FakeSession(_pages())
    monkeypatch.setattr(yw, "_session", lambda cookie: fake)
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x; T=y; Y=z")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    monkeypatch.delenv("YAHOO_TEAM_ID", raising=False)

    snap = yw.fetch_snapshot(2026, 3, "yahoo", pause=0)
    assert snap.platform == "yahoo" and snap.league_name == "Test League"
    assert snap.my_team.team_id == "5" and snap.my_team.name == "My Team Name"
    assert len(snap.my_team.roster) == 11
    assert snap.opponent is not None and snap.opponent.team_id == "6"
    assert snap.opponent.name == "The Rival" and len(snap.opponent.roster) == 11
    assert snap.slots["FLEX"] == 1 and snap.bench_size == 2
    # Offense (a second page, which here repeats the first, so the list ends
    # there), K and DEF lists were each requested, and one page by overall
    # rank for the injured (IR stashes) the projection buries.
    # Then the waivers on their own (status=W, a second page repeating the
    # first ends it): the fixture's two players are on it, so both are claims.
    assert sum("players?" in u for u in fake.asked) == 7
    assert sum("status=W" in u for u in fake.asked) == 2
    assert all(p.on_waivers is True for p in snap.free_agents)
    assert sum("sort=OR" in u for u in fake.asked) == 1
    assert all("stat1=S_PW_3" in u for u in fake.asked if "players?" in u)
    assert len(snap.free_agents) == 2          # the fixture serves the same two players on every page
    # Round-trips through the same JSON the ESPN snapshots use.
    from streamer.league.model import LeagueSnapshot

    again = LeagueSnapshot.from_dict(__import__("json").loads(snap.to_json()))
    assert again.my_team.team_id == "5" and len(again.free_agents) == 2
    # Every team's roster, waiver order and pickups, for the season simulator.
    by_id = {t.team_id: t for t in snap.teams}
    assert len(by_id["2"].roster) == 11
    assert (by_id["5"].waiver_rank, by_id["5"].acquisitions) == (1, 4)
    # Settings and the rest of the regular season (weeks 3-4 of 4).
    assert snap.rules["playoff_teams"] == 4 and snap.rules["regular_season_weeks"] == 4
    assert snap.rules["schedule"] == [[3, "5", "6"], [4, "2", "5"]]
    assert again.rules["schedule"] == snap.rules["schedule"]


def test_a_known_schedule_is_not_read_again(monkeypatch):
    import streamer.league.yahoo_web as yw

    fake = _FakeSession(_pages())
    monkeypatch.setattr(yw, "_session", lambda cookie: fake)
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x; T=y; Y=z")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    snap = yw.fetch_snapshot(2026, 3, "yahoo", pause=0, known=[[4, "2", "5"]])
    assert not any("matchup_week" in u for u in fake.asked)
    assert snap.rules["schedule"] == [[3, "5", "6"], [4, "2", "5"]]


def test_an_unreadable_schedule_is_left_out(monkeypatch):
    """A schedule with a week missing would hand out too few wins; the
    season odds wait until it can be read whole."""
    import streamer.league.yahoo_web as yw

    pages = [p for p in _pages() if "matchup_week" not in p[0]]
    monkeypatch.setattr(yw, "_session", lambda cookie: _FakeSession(pages))
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x; T=y; Y=z")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    snap = yw.fetch_snapshot(2026, 3, "yahoo", pause=0)
    assert "schedule" not in snap.rules and snap.rules["playoff_teams"] == 4


def test_expired_cookie_fails_loudly_with_the_fix(monkeypatch):
    import streamer.league.yahoo_web as yw

    monkeypatch.setattr(yw, "_session", lambda cookie: _FakeSession([], logged_out=True))
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    with pytest.raises(RuntimeError, match="YAHOO_COOKIE"):
        yw.fetch_snapshot(2026, 3, "yahoo", pause=0)



def test_pup_tag_is_not_read_as_team_and_position():
    """Live regression: 'PUP-R' parsed as team PUP, position R."""
    from fixtures_yahoo_web import _roster_row, _roster_table

    html = "<html><body>" + _roster_table(
        "statTable0", "Offense",
        _roster_row("IR", "777", "Zed Stash", "Sea", "RB", "0", injury="PUP-R")) + "</body></html>"
    players, _slots, _bench = parse_roster(html)
    zed = players[0]
    assert (zed.position, zed.team) == ("RB", "SEA")
    assert zed.status == "PUP-R" and zed.is_long_term_out and zed.in_ir_slot


def test_free_agents_survive_the_projected_column_rename():
    """Live regression: asking for projections renames 'Fan Pts' to 'Proj Pts',
    and keying the table on 'Fan Pts' dropped every free agent."""
    renamed = _by_name(parse_free_agents(
        free_agent_page(projected=True, week=3, points_label="Proj Pts"), 3))
    assert set(renamed) == {"Fay Agent", "Walt Wire"}
    assert renamed["Fay Agent"].platform_projection == pytest.approx(16.4)

    # A column literally labelled as a projection is trusted even without the selector.
    no_selector = free_agent_page(projected=False, week=3, points_label="Proj Pts")
    assert _by_name(parse_free_agents(no_selector, 3))["Fay Agent"].platform_projection == pytest.approx(16.4)


def test_empty_free_agent_page_logs_its_shape(caplog):
    import logging

    with caplog.at_level(logging.WARNING):
        assert parse_free_agents("<html><table><tr><th>Rank</th></tr></table></html>", 3) == []
    assert "parsed to no players" in caplog.text


def test_a_bye_row_has_no_projection_and_keeps_its_rostered_share():
    """Live regression: a player on bye has one spanned "Bye" cell where the
    points columns would be, so counting raw cells read % Rostered as his
    projection (Justin Jefferson 100, a defence 95)."""
    from fixtures_yahoo_web import _player_cell, _roster_table

    bye_row = f"""
    <tr>
      <td class="Alt Ta-c pos headcol"><div><span class="pos-label" data-pos="WR">WR</span></div></td>
      <td class="Ta-start edit Js-hidden Bdrstart"><div></div></td>
      {_player_cell("901", "Jay Bye", "Min", "WR", "", False)}
      <td class="Ta-end Bdrstart"><div>6</div></td>
      <td class="Alt Ta-end Nowrap" colspan="3"><div>Bye</div></td>
      <td class="Ta-end Nowrap"><div>100%</div></td>
      <td class="Alt Ta-end"><div>–</div></td>
      <td class="No-p Spacer"><div></div></td>
    </tr>"""
    html = "<html><body>" + _roster_table("statTable0", "Offense", bye_row) + "</body></html>"
    players, _slots, _bench = parse_roster(html)
    jay = players[0]
    assert jay.platform_projection is None
    assert jay.percent_owned == pytest.approx(100.0)


def test_a_platform_projection_is_ignored_on_a_bye_or_when_implausible(cfg):
    from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow
    from streamer.roster import projections

    bye = PlayerRow(player_id="d1", name="Vikings", position="DST", team="MIN", slot="DST",
                    platform_projection=95.0, on_bye=True)
    silly = PlayerRow(player_id="k1", name="Kicker", position="K", team="CIN", slot="K",
                      platform_projection=73.0)
    snap = LeagueSnapshot(platform="yahoo", profile="yahoo", league_id="1", league_name="t", season=2025,
                          week=9, slots={"DST": 1, "K": 1}, bench_size=0,
                          teams=[TeamRow(team_id="1", name="me", roster=[bye, silly], is_mine=True)],
                          free_agents=[], matchup=None, synced_at="")
    import pandas as pd

    empty = pd.DataFrame(columns=["player_id", "player_display_name", "position", "season", "week", "team",
                                  "fantasy_points_ppr", "total_fantasy_points_exp"])
    projections.project_snapshot(snap, cfg, rankings=None, allow_network=False, history=empty)
    assert bye.ros_value is not None and bye.ros_value < 20
    assert silly.ros_value is not None and silly.ros_value < 20


def test_the_free_agent_list_is_read_down_to_its_end(monkeypatch):
    """Offense is read 25 a page, best projection first, until a page has nobody new."""
    import streamer.league.yahoo_web as yw

    def page(first_pid, n):
        html = free_agent_page(True, 3)
        # the fixture's two players, renamed per page so each page has different people
        return html.replace("901", str(first_pid)).replace("902", str(first_pid + 1)) if n == 2 else html

    class Paged(_FakeSession):
        def get(self, url, timeout=None):
            self.asked.append(url)
            if "/players?" in url and "pos=O" in url and "sort=PTS" in url:
                offset = int(url.rsplit("count=", 1)[1])
                if offset in (0, 25, 50):
                    return _FakeResp(url, page(1000 + offset, 2))
                return _FakeResp(url, "<html></html>")             # the list has ended
            return super().get(url, timeout)

    fake = Paged(_pages())
    monkeypatch.setattr(yw, "_session", lambda cookie: fake)
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x; T=y; Y=z")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    monkeypatch.delenv("YAHOO_TEAM_ID", raising=False)

    snap = yw.fetch_snapshot(2026, 3, "yahoo", pause=0)
    offense = [u for u in fake.asked if "pos=O" in u and "sort=PTS" in u and "status=A" in u]
    assert [int(u.rsplit("count=", 1)[1]) for u in offense] == [0, 25, 50, 75]          # stops at the first empty page
    assert len({p.player_id for p in snap.free_agents}) == len(snap.free_agents) >= 6


def test_the_opponent_comes_from_the_schedule_when_the_matchup_page_names_none():
    from streamer.league.yahoo_web import scheduled_opponent

    schedule = [[6, "1", "12"], [6, "5", "11"], [7, "11", "5"], [7, "2", "6"]]
    assert scheduled_opponent(schedule, 6, "5") == "11"
    assert scheduled_opponent(schedule, 7, "5") == "11"
    assert scheduled_opponent(schedule, 8, "5") is None


def test_a_live_matchup_page_with_every_team_falls_back_to_the_schedule(monkeypatch):
    """Sunday afternoon: the matchup page links the whole scoreboard."""
    import streamer.league.yahoo_web as yw

    pages = [(u, (league_week_page([(3, "5", "6"), (3, "2", "7")]) if "/matchup" in u else h)) for u, h in _pages()]
    fake = _FakeSession(pages)
    monkeypatch.setattr(yw, "_session", lambda cookie: fake)
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x; T=y; Y=z")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    monkeypatch.delenv("YAHOO_TEAM_ID", raising=False)
    snap = yw.fetch_snapshot(2026, 3, "yahoo", pause=0)
    assert snap.matchup is not None and snap.matchup.opponent_team_id == "6"


def test_the_owner_column_says_free_agent_or_waivers():
    from streamer.league.yahoo_web import waiver_status

    assert waiver_status("FA") is False
    assert waiver_status("W (Oct 27)") is True
    assert waiver_status("") is None


def test_an_empty_player_list_is_the_end_of_the_list_not_a_fault(caplog):
    import logging
    import re

    page = re.sub(r"<tbody>.*</tbody>", "<tbody></tbody>", free_agent_page(projected=True, week=3), flags=re.S)
    caplog.set_level(logging.INFO)
    assert parse_free_agents(page, 3) == []
    assert "end of the list" in caplog.text and "parsed to no players" not in caplog.text
    caplog.clear()
    assert parse_free_agents("<html><table><tr><td>x</td></tr></table></html>", 3) == []
    assert "parsed to no players" in caplog.text


def test_in_the_playoffs_the_standings_come_from_the_standings_tab(monkeypatch):
    """The league page shows the bracket once the playoffs start; the
    standings tab (``?lhst=stand``) still has the table."""
    import streamer.league.yahoo_web as yw

    pages = _pages()
    home = dict(pages)[f"/f1/{LEAGUE}"]
    bracket = home.replace('id="standingstable"', 'id="playoffbracket"')
    assert bracket != home
    pages = [(f"/f1/{LEAGUE}?lhst=stand", home)] + [(k, bracket if k == f"/f1/{LEAGUE}" else v) for k, v in pages]
    fake = _FakeSession(pages)
    monkeypatch.setattr(yw, "_session", lambda cookie: fake)
    monkeypatch.setenv("YAHOO_COOKIE", "A1=x; T=y; Y=z")
    monkeypatch.setenv("YAHOO_LEAGUE_ID", LEAGUE)
    monkeypatch.delenv("YAHOO_TEAM_ID", raising=False)
    snap = yw.fetch_snapshot(2026, 3, "yahoo", pause=0)
    assert len(snap.teams) > 1 and snap.my_team.name == "My Team Name"
    assert any("lhst=stand" in u for u in fake.asked)
