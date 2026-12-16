"""Player news: a free agent the news has close to a team is priced, not zeroed."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from streamer.data import news

NOW = datetime(2026, 10, 8, 12, tzinfo=UTC)


def _item(headline, when="2026-10-05T14:53:50Z", story="", kind="Rotowire"):
    return {"type": kind, "published": when, "headline": headline, "story": story}


HILL = [
    _item("Is Tyreek Hill relevant in fantasy football?", kind="Media"),
    _item("Hill's (knee) agent said he plans to begin negotiating with multiple teams Monday.",
          story="Schefter notes that the Chiefs are among the teams interested."),
    _item("The Chiefs reached out to Hill's (knee) agent Sunday.", when="2026-10-05T01:47:59Z"),
    _item("Hill (knee) has been advised to delay his comeback.", when="2026-09-09T18:33:30Z"),
    _item("Tyreek Hill's wife cross-examined during Day 2 of trial", when="2026-10-08T00:38:11Z",
          kind="HeadlineNews"),
]


def test_talks_with_one_team_named_and_a_legal_case_flagged():
    s = news.read(HILL, "Tyreek Hill", NOW)
    assert s.stage == "talks" and s.team == "KC" and s.legal
    assert "negotiating" in s.headline or "reached out" in s.headline


def test_the_most_advanced_stage_wins_and_only_a_headline_with_a_team_is_a_signing():
    close = HILL + [_item("Hill is expected to sign with the Chiefs this week.", when="2026-10-07T10:00:00Z")]
    assert news.read(close, "Tyreek Hill", NOW).stage == "close"
    signed = close + [_item("Hill signs one-year deal with Chiefs", when="2026-10-08T09:00:00Z")]
    s = news.read(signed, "Tyreek Hill", NOW)
    assert s.stage == "signed" and s.team == "KC"
    # A past signing mentioned in a story is not news of one.
    old = [_item("Hill (knee) is not yet 100 percent.", story="Hill signed with Miami in 2022.")]
    assert news.read(old, "Tyreek Hill", NOW) is None


def test_old_news_and_columns_do_not_count():
    assert news.read(HILL[3:4], "Tyreek Hill", NOW) is None                  # September: stale
    assert news.read([_item("Is Hill worth a visit to your waiver wire?", kind="Story")],
                     "Tyreek Hill", NOW) is None


def test_the_expected_share_follows_the_odds_and_the_calendar():
    full = news.expected_share(1.0, 0, 12)
    assert 0.6 < full < 1.0                                  # the measured wait for a first game
    assert news.expected_share(0.5, 0, 12) == pytest.approx(full / 2)
    assert news.expected_share(1.0, 2, 12) < full
    assert news.expected_share(1.0, 0, 1) < full


def _league(cfg):
    from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow

    hill = PlayerRow(player_id="3116406", name="Tyreek Hill", position="WR", team=None, status="OUT")
    rival = TeamRow(team_id="2", name="Rival", roster=[hill])
    me = TeamRow(team_id="1", name="Me", roster=[], is_mine=True)
    stray = PlayerRow(player_id="9", name="Nobody Owns", position="WR", team=None, slot="FA")
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026, week=6,
                          slots={"WR": 2}, bench_size=5, teams=[me, rival], free_agents=[stray],
                          matchup=None, synced_at="")


def test_a_rostered_free_agent_is_marked_with_odds_timing_and_the_news(cfg, monkeypatch):
    monkeypatch.setattr(news, "player_items", lambda c, espn_id, allow_network=True: HILL[:4])
    monkeypatch.setattr(news, "league_items", lambda c, allow_network=True: HILL[4:])
    monkeypatch.setattr(news, "trending_adds", lambda c, allow_network=True: [])
    snap = _league(cfg)
    lines = news.attach(snap, cfg.for_profile("espn"), {"tyreek hill": "3116406"}, allow_network=False, now=NOW)
    hill, stray = snap.teams[1].roster[0], snap.free_agents[0]
    assert len(lines) == 1 and "talks with KC" in lines[0]
    assert hill.signing_team == "KC" and hill.signing_wait == 2
    assert hill.signing_odds == pytest.approx(0.5 * 13 / 17, abs=1e-3)
    assert 0 < hill.signing_share < hill.signing_odds
    assert hill.news.startswith("news Oct 05") and "legal case" in hill.news
    assert stray.signing_odds is None                      # not rostered, owned or trending: not asked about


def test_the_simulation_plays_him_only_if_he_signs_and_after_the_wait():
    from streamer.league.model import PlayerRow
    from streamer.roster.futures import GONE, _initial_absence

    p = PlayerRow(player_id="h", name="H", position="WR", status="OUT", signing_odds=0.4, signing_wait=2)
    out = _initial_absence(p, 20000, np.random.default_rng(1), {})
    assert (out == GONE).mean() == pytest.approx(0.6, abs=0.02)
    assert out[out != GONE].min() >= 2


def test_the_screens_count_him_for_the_share_he_plays():
    from streamer.league.model import PlayerRow
    from streamer.roster.waivers import _ros

    p = PlayerRow(player_id="h", name="H", position="WR", status="OUT", ros_value=11.0, signing_share=0.25)
    assert _ros(p) == pytest.approx(2.75)


def test_the_projection_prices_a_signing_free_agent_and_zeroes_this_week(cfg, monkeypatch):
    import streamer.roster.projections as pj
    from test_roster_projections import _stale_history, _stale_snapshot

    def project(odds):
        snap = _stale_snapshot("OUT", None, None)
        ghost = snap.free_agents[0]
        if odds:
            ghost.signing_odds, ghost.signing_team, ghost.signing_share = odds, "KC", 0.3
            ghost.news = "news Oct 05: the Chiefs reached out to his agent"
        monkeypatch.setattr(pj, "_implied_scale", lambda *a, **k: ({}, "test"))
        monkeypatch.setattr(pj, "match_players",
                            lambda rows, index: type("M", (), {"mapping": {"g1": "nfl-g1"}, "unmatched": []})())
        pj.project_snapshot(snap, cfg.for_profile("espn"), rankings=None, allow_network=False,
                            history=_stale_history())
        return ghost

    quiet, talks = project(None), project(0.38)
    assert quiet.ros_value == 0.0                                  # no news: nothing until he signs
    assert talks.ros_value > 5.0 and talks.projection == 0.0
    assert talks.signals[0].startswith("news Oct 05") and "for KC when he plays" in talks.signals[0]
    assert not any("no value until" in s for s in talks.signals)


# -- breaking news, for everyone ---------------------------------------------
def _matchup_league():
    from streamer.league.model import LeagueSnapshot, Matchup, PlayerRow, TeamRow

    mine = TeamRow(team_id="1", name="Me", is_mine=True, roster=[
        PlayerRow(player_id="e1", name="Justin Jefferson", position="WR", team="MIN", status="QUESTIONABLE")])
    opp = TeamRow(team_id="2", name="Them", roster=[
        PlayerRow(player_id="e2", name="Bijan Robinson", position="RB", team="ATL")])
    other = TeamRow(team_id="3", name="Else", roster=[
        PlayerRow(player_id="e3", name="Ladd McConkey", position="WR", team="LAC")])
    fa = [PlayerRow(player_id="e4", name="Keon Coleman", position="WR", team="BUF", slot="FA"),
          PlayerRow(player_id="e5", name="Quiet Guy", position="TE", team="NYG", slot="FA")]
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026, week=6,
                          slots={"WR": 2}, bench_size=5, teams=[mine, opp, other], free_agents=fa,
                          matchup=Matchup(week=6, my_team_id="1", opponent_team_id="2"), synced_at="")


ESPN = {
    "e1": [_item("Jefferson (ankle) ruled out for Sunday", when="2026-10-09T20:00:00Z")],
    "e2": [_item("Robinson (knee) practiced fully Thursday", when="2026-10-09T18:00:00Z")],
    "e3": [_item("McConkey (hamstring) won't return Sunday", when="2026-10-09T17:00:00Z"),
           _item("McConkey (hamstring) did not practice", when="2026-10-01T17:00:00Z")],
    "e4": [],
}
FP = [{"player_id": "fp4", "created": "2026-10-09 21:00:00", "link": "https://example.test/coleman"},
      {"player_id": "fp3", "created": "2026-10-09 17:30:00", "link": "https://example.test/mcconkey"}]


def _breaking(cfg, monkeypatch):
    asked = []
    monkeypatch.setattr(news, "fp_feed", lambda c, allow_network=True: FP)

    def items(c, espn_id, allow_network=True, newer_than=None):
        asked.append(espn_id)
        return ESPN.get(espn_id, [])

    monkeypatch.setattr(news, "player_items", items)
    snap = _matchup_league()
    ids = {"justin jefferson": "e1", "bijan robinson": "e2", "ladd mcconkey": "e3", "keon coleman": "e4",
           "quiet guy": "e5"}
    got = news.breaking(snap, cfg, ids, {"fp4": "Keon Coleman", "fp3": "Ladd McConkey"}, allow_network=False,
                        now=datetime(2026, 10, 10, 12, tzinfo=UTC))
    return snap, got, asked


def test_news_for_everyone_yours_first_and_only_who_has_news_is_asked(cfg, monkeypatch):
    snap, got, asked = _breaking(cfg, monkeypatch)
    assert [n.whose for n in got] == ["yours", "opponent", "rostered", "free agent"]
    assert sorted(asked) == ["e1", "e2", "e3", "e4"]          # the quiet free agent is never asked about
    tags = {n.name: n.tag for n in got}
    assert tags["Justin Jefferson"] == "out" and tags["Bijan Robinson"] == "healthy"
    coleman = next(n for n in got if n.name == "Keon Coleman")
    assert coleman.source == "FantasyPros" and coleman.headline == "news at FantasyPros"   # its text is never shown
    assert [n.headline for n in got if n.name == "Ladd McConkey"] == ["McConkey (hamstring) won't return Sunday"]


def test_ruled_out_this_week_sets_him_out_but_an_in_game_injury_does_not(cfg, monkeypatch):
    snap, got, _asked = _breaking(cfg, monkeypatch)
    jj = snap.my_team.roster[0]
    assert jj.status == "OUT"
    assert next(n for n in got if n.name == "Justin Jefferson").acted.startswith("set out for this week")
    assert snap.teams[2].roster[0].status == ""                              # "won't return": last game


def test_the_hub_lists_the_news(cfg, monkeypatch):
    from streamer.roster.page import _news

    snap, got, _asked = _breaking(cfg, monkeypatch)
    snap._news = got
    html = _news(snap, now=datetime(2026, 10, 10, 12, tzinfo=UTC))
    assert "Breaking news" in html and html.count("<li>") == 4
    assert "t-out" in html and "set out for this week" in html and "16h ago" in html
    assert _news(_matchup_league()) == ""


def test_each_player_shows_once_before_anyone_repeats():
    from streamer.roster.page import NEWS_SHOWN, _news

    snap = _matchup_league()
    t = datetime(2026, 10, 10, 11, tzinfo=UTC)
    busy = [news.NewsItem("Busy Guy", "WR", "MIN", t, f"Guy item {i}", "", "ESPN", "injury", "yours") for i in range(15)]
    other = news.NewsItem("Other Guy", "RB", "ATL", t, "Guy other", "", "ESPN", "", "rostered")
    snap._news = busy + [other]
    html = _news(snap, now=datetime(2026, 10, 10, 12, tzinfo=UTC))
    top = html.split("<details>")[0]
    assert top.count("Busy Guy") == NEWS_SHOWN - 1 and "Other Guy" in top


def test_sightings_are_logged_once_and_resolved_signed_or_not(tmp_path):
    from datetime import timedelta

    path = tmp_path / "signing_log.parquet"
    news.record_signings(path, [("Tyreek Hill", "WR", "talks", "KC"), ("Old Vet", "RB", "talks", None)], {}, NOW)
    news.record_signings(path, [("Tyreek Hill", "WR", "talks", "KC")], {}, NOW + timedelta(days=1))
    later = NOW + timedelta(days=30)
    news.record_signings(path, [], {("tyreek hill", "WR"): "KC"}, later)
    d = news._read_log(path).set_index("name")
    assert len(d) == 2                                                  # one row per player and stage
    assert d.loc["Tyreek Hill", "signed"] == 1.0 and d.loc["Tyreek Hill", "signed_team"] == "KC"
    assert d.loc["Old Vet", "signed"] == 0.0                            # unsigned four weeks on


def test_stage_odds_move_to_what_the_sightings_did_once_there_are_enough(tmp_path):
    path = tmp_path / "signing_log.parquet"
    rows = [(f"P{i}", "WR", "talks", None) for i in range(10)]
    news.record_signings(path, rows, {(f"p{i}", "WR"): "KC" for i in range(8)}, NOW)
    assert news.fitted_stage_odds(path, {"talks": 0.5})["talks"][1] == 8      # two still open
    from datetime import timedelta

    news.record_signings(path, [], {}, NOW + timedelta(days=29))
    got = news.fitted_stage_odds(path, {"talks": 0.5, "close": 0.8}, k=10, need=5)
    assert got["talks"] == (pytest.approx((8 + 10 * 0.5) / 20), 10)
    assert got["close"] == (0.8, 0)                                     # nothing logged: the judgment stands


@pytest.mark.parametrize("head,last,tag", [
    # The good news about him, a teammate's out tag: not his.
    ("Marks is lined up to start at running back against the Giants on Sunday with David Montgomery (groin) "
     "ruled out.", "Marks", "role up"),
    ("Wilson will be the lead back for Sunday's game against the Chiefs after Zach Charbonnet (knee) was "
     "ruled out ahead of that contest.", "Wilson", "role up"),
    ("Montgomery (groin) was ruled out for Sunday's game against the Texans.", "Montgomery", "out"),
    ("Jefferson (hamstring) has been ruled out for Sunday's game.", "Jefferson", "out"),
])
def test_a_teammates_out_tag_is_not_his(head, last, tag):
    assert news.tag_of(head, last) == tag


def test_an_out_said_of_the_name_just_before_it_is_that_players():
    from streamer.data.news import tag_of

    # Week 13: "with Skattebo ruled out" set Devin Singletary out ahead of the platform.
    assert tag_of("Singletary figures to handle large workload with Skattebo ruled out", "Singletary") != "out"
    assert tag_of("Singletary in line for big workload after Cam Skattebo was ruled out", "Singletary") != "out"
    assert tag_of("Singletary ruled out for Sunday", "Singletary") == "out"
    assert tag_of("Singletary officially ruled out", "Singletary") == "out"
    assert tag_of("Singletary (ankle) ruled out Sunday", "Singletary") == "out"
    assert tag_of("Singletary is ruled out against 49ers", "Singletary") == "out"


def test_legacy_log_migrates_first_sightings_by_franchise_season_and_spell(tmp_path):
    from datetime import timedelta

    import pandas as pd

    path = tmp_path / "log.parquet"
    pd.DataFrame([dict(name="A. Vet", position="RB", stage="signed", team=None, signed_team="OAK",
                       seen=NOW.isoformat(), signed=1., resolved=NOW.isoformat())]).to_parquet(path)
    sighting = ("A Vet", "RB", "signed", "LV")
    at = NOW + timedelta(days=1)
    news.record_signings(path, [sighting, sighting, ("A Vet", "RB", "talks", None)], {}, at)
    key = news.signing_key(*sighting, 2026)
    assert news.signed_dates(path, at) == {key: NOW}
    for offset, team in [(2, "SEA"), (3, "LV"), (4, "LV")]:
        news.record_signings(path, [(*sighting[:3], team)], {}, NOW + timedelta(days=offset))
    assert news.signed_dates(path, NOW + timedelta(days=4))[key] == NOW + timedelta(days=3)
    again = NOW + timedelta(days=6)
    for day in (6, 7):
        news.record_signings(path, [sighting], {}, NOW + timedelta(days=day), repeats={key: again})
    assert news.signed_dates(path, again)[key] == again
    next_year = NOW.replace(year=2027)
    news.record_signings(path, [sighting], {}, next_year)
    assert news.signed_dates(path, next_year) == {news.signing_key(*sighting, 2027): next_year}
    assert len(pd.read_parquet(path)) == 6


def test_signing_clock_requires_completed_regular_games_after_sighting(monkeypatch):
    import pandas as pd

    from streamer.data import nflverse

    at = datetime(2026, 12, 9, 15, 14, tzinfo=UTC)
    now = datetime(2026, 12, 16, 7, 46, tzinfo=UTC)
    base = dict(season=2026, game_type="REG", home_team="SEA", away_team="NYG",
                gameday="2026-12-13", gametime="16:25", home_score=38, away_score=10, week=14)
    d = pd.DataFrame([base, dict(base, week=13, gameday="2026-12-09", gametime="10:00"),
                      dict(base, week=15, gameday="2026-12-20"), dict(base, week=16, status="live"),
                      dict(base, week=17, home_score=None), dict(base, week=18, game_type="POST")]).fillna(
                          {"status": ""})
    monkeypatch.setattr(nflverse, "load_schedules", lambda cfg: d)
    schedule = news.signing_schedule(None, "SEA", 2026)
    assert news.weeks_since(at, now, schedule) == 1
    assert news.weeks_since(at, datetime(2026, 12, 13, 22, tzinfo=UTC), schedule) == 0
    assert news.weeks_since(at, now, schedule[schedule.week != 14]) == 0
    assert news.weeks_since(at, now.replace(day=19), schedule) == 1


@pytest.mark.parametrize("profile", ["espn", "yahoo"])
def test_mixon_one_game_before_seven_days_on_both_feeds(tmp_cfg, monkeypatch, profile):
    import pandas as pd

    cfg = tmp_cfg.for_profile(profile)
    at = datetime(2026, 12, 9, 15, 14, tzinfo=UTC)
    now = datetime(2026, 12, 16, 7, 46, tzinfo=UTC)
    snap = _league(cfg)
    snap.week = 15
    p = snap.teams[1].roster[0]
    p.name, p.position = "Joe Mixon", "RB"
    if profile == "yahoo":
        p.team, p.status = "SEA", "NA"
    news.record_signings(news.signing_log_path(cfg), [(p.name, "RB", "signed", "SEA")], {}, at)
    monkeypatch.setattr(news, "league_items", lambda *a: [
        _item("Seahawks signed Joe Mixon", when=at.isoformat())])
    monkeypatch.setattr(news, "trending_adds", lambda *a: [])
    monkeypatch.setattr(news, "signing_schedule", lambda *a: pd.DataFrame([
        dict(week=14, gameday="2026-12-13", gametime="16:25", home_score=38, away_score=10)]))
    for _ in range(2):
        news.attach(snap, cfg, {}, allow_network=False, now=now)
        assert p.signing_seen == at.isoformat() and p.signing_weeks == 1
        assert p.signing_odds == pytest.approx(8/12, abs=.001)


def test_idle_debut_and_end_of_season(tmp_cfg, monkeypatch):
    import pandas as pd

    snap = _league(tmp_cfg)
    p = snap.teams[1].roster[0]
    snap.week = 18
    now = datetime(2027, 1, 13, tzinfo=UTC)
    monkeypatch.setattr(news, "signing_schedule", lambda *a: pd.DataFrame([
        dict(week=18, gameday="2027-01-10", gametime="13:00", home_score=7, away_score=17)]))
    news.price_signing(p, snap, tmp_cfg, "SEA", NOW, now)
    assert p.signing_odds == p.signing_share == 0
    game = pd.DataFrame([dict(week=18, season=2026, team="SEA", fantasy_points_ppr=0)])
    assert news.has_debuted(p, snap, tmp_cfg, game, now)
    p.signing_seen = now.isoformat()
    assert not news.has_debuted(p, snap, tmp_cfg, game, now)


def test_a_known_signed_stage_does_not_require_another_platform_confirmation(tmp_path):
    path = tmp_path / "signing_log.parquet"
    news.record_signings(path, [("A Vet", "RB", "signed", "SEA")], {}, NOW)
    assert news._read_log(path).iloc[0].signed == 1


def test_a_talks_sighting_resolved_onto_a_club_starts_that_clubs_signing_clock(tmp_path):
    """Brandon Aiyuk: talks resolved onto Washington on 25 Nov, but his first
    "signed" row for Washington was logged on 16 Dec; the clock starts on 25 Nov."""
    from datetime import timedelta

    import pandas as pd

    path = tmp_path / "log.parquet"
    talks_at, resolved_at = NOW, NOW + timedelta(days=1)
    signed_at = NOW + timedelta(days=21)
    pd.DataFrame([
        dict(name="Brandon Aiyuk", position="WR", stage="signed", team="SF", season=2026.0,
             seen=(NOW - timedelta(days=1)).isoformat(), signed=1.0, signed_team="SF",
             resolved=(NOW - timedelta(days=1)).isoformat()),
        dict(name="Brandon Aiyuk", position="WR", stage="talks", team="", season=2026.0, seen=talks_at.isoformat(),
             signed=1.0, signed_team="WAS", resolved=resolved_at.isoformat()),
        dict(name="Brandon Aiyuk", position="WR", stage="signed", team="WAS", season=2026.0,
             seen=signed_at.isoformat(), signed=1.0, signed_team="WAS", resolved=signed_at.isoformat()),
    ]).to_parquet(path)
    key = news.signing_key("Brandon Aiyuk", "WR", "signed", "WAS", 2026)
    got = news.signed_dates(path, signed_at)
    assert got[key] == resolved_at
    assert news.signing_key("Brandon Aiyuk", "WR", "signed", "SF", 2026) not in got   # the club he left


def test_a_resolution_never_reaches_back_across_another_clubs_signing(tmp_path):
    from datetime import timedelta

    import pandas as pd

    path = tmp_path / "log.parquet"
    rows = [
        dict(name="A Vet", position="RB", stage="talks", team="", season=2026.0, seen=NOW.isoformat(),
             signed=1.0, signed_team="DAL", resolved=(NOW + timedelta(days=1)).isoformat()),
        dict(name="A Vet", position="RB", stage="signed", team="NO", season=2026.0,
             seen=(NOW + timedelta(days=5)).isoformat(), signed=1.0, signed_team="NO",
             resolved=(NOW + timedelta(days=5)).isoformat()),
        dict(name="A Vet", position="RB", stage="signed", team="DAL", season=2026.0,
             seen=(NOW + timedelta(days=20)).isoformat(), signed=1.0, signed_team="DAL",
             resolved=(NOW + timedelta(days=20)).isoformat()),
    ]
    pd.DataFrame(rows).to_parquet(path)
    key = news.signing_key("A Vet", "RB", "signed", "DAL", 2026)
    assert news.signed_dates(path, NOW + timedelta(days=20))[key] == NOW + timedelta(days=20)


def test_a_live_practice_squad_listing_prices_him_from_the_landing_curve(tmp_cfg, monkeypatch):
    import pandas as pd

    from streamer.roster import signing_landing, signing_status

    snap = _league(tmp_cfg)
    p = snap.teams[1].roster[0]
    snap.week = 15
    now = datetime(2026, 12, 16, 15, tzinfo=UTC)
    at = datetime(2026, 12, 9, 15, tzinfo=UTC)
    games = [dict(week=w, gameday=d, gametime="16:25", home_score=s, away_score=s)
             for w, d, s in ((14, "2026-12-13", 20), (15, "2026-12-20", None), (16, "2026-12-27", None),
                             (17, "2027-01-03", None), (18, "2027-01-10", None))]
    monkeypatch.setattr(news, "signing_schedule", lambda *a: pd.DataFrame(games))
    monkeypatch.setattr(signing_landing, "curve", lambda cfg, landing, k, left:
                        (0.16, [0.4, 0.4, 0.2] + [0.0] * 15) if landing == "DEV" else None)
    monkeypatch.setattr(signing_status, "live_landing", lambda *a: None)
    news.price_signing(p, snap, tmp_cfg, "SEA", at, now)
    legacy_odds, legacy_share = p.signing_odds, p.signing_share
    assert p.signing_live is None and legacy_odds == pytest.approx(8 / 12, abs=.001)
    monkeypatch.setattr(signing_status, "live_landing", lambda *a: "DEV")
    news.price_signing(p, snap, tmp_cfg, "SEA", at, now)
    assert p.signing_live == "DEV" and p.signing_odds == pytest.approx(0.16)
    assert p.signing_pmf[:3] == [0.4, 0.4, 0.2] and p.signing_share < legacy_share
    news.clear_signing(p)
    assert p.signing_live is None and p.signing_pmf is None
