"""How long the news says a player is out: parsing, attaching, and the simulation."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from streamer.data import news
from streamer.league.model import LeagueSnapshot, PlayerRow, TeamRow
from streamer.roster.futures import GONE, simulate

NOW = datetime(2026, 10, 20, 14, 0, tzinfo=UTC)


@pytest.mark.parametrize("text,expected", [
    ("Davante Adams (knee) is expected to miss 6-10 weeks.", (6, 10)),
    ("He is out four to six weeks with a high-ankle sprain.", (4, 6)),
    ("Out 2-4 weeks with a hamstring strain", (2, 4)),
    ("Expected to be sidelined for about a month.", (4, 4)),
    ("will be out a couple of weeks", (2, 2)),
    ("Timetable of 8 weeks for recovery", (8, 8)),
    ("Will miss the rest of the season with a torn ACL.", "season"),
    ("Placed on IR; the team says he's out for the season.", "season"),
    ("He has missed the last three weeks and is week-to-week.", None),
    ("Lamb is questionable for Week 7 with a shoulder issue.", None),
    ("He practiced fully and should return after the bye in Week 9.", None),
    ("As a result, Hurts will be required to miss at least four games.", None),             # an IR floor
    ("McLaurin is slated for an MRI after what the Commanders fear was a season-ending knee injury.", None),
    ("He will be eligible to play as soon as the Packers' Week 7 game at Detroit.", None),
    ("Ekeler returns after his 2025 campaign ended with a torn Achilles.", None),            # a past injury
    ("The Colts are without a timeline for a return.", None),
    ("Hurts is expected to miss the rest of the season after new imaging.", "season"),
    ("had 12 games with 5 receptions", None),
    # Stat lines and past counts, from the first live runs:
    ("Kirk, Zay Jones and Jamal Agnew sat out a combined 19 games in 2023.", None),
    ("Shipley is averaging 3.4 yards per carry though four games this season.", None),
    ("Cameron has caught eight of 12 targets over six games.", None),
    ("Croskey-Merritt will end up missing all three Week 6 practices while recovering.", None),
    ("Kolar progressed enough to draw the questionable tag after missing the Chargers' prior two games.", None),
    ("Mason has already missed the required four games after landing on injured reserve.", None),
    ("With Bryant ruled out for the next four games, Troy Franklin steps in.", (4, 4)),
    ("The move to IR rules him out for the next four games, but he is projected to miss around 6-to-8 weeks.",
     (6, 8)),
    # A share of games, or an absence that is over: week 16 sat Josh Jacobs and RJ Harvey on these.
    ("Jacobs, who has scored 18-plus fantasy points in three out of four games, is an RB2 who should be started.", None),
    ("He has seen three-or-fewer targets in five out of his last nine games.", None),
    ("He has worked as the passing-down back in two games since returning from a knee injury.", None),
    ("The wideout's hit-or-miss production through 12 games to date limits his lineup viability.", None),
    ("Jacobs returned against the Saints after missing two games with a finger injury.", None),
    ("The high-ankle sprain that kept him out for four games is healed.", None),
    ("He is out of the lineup for three weeks.", (3, 3)),
    ("Bartholomew sustained an MCL sprain and will now miss the Vikings' next four games.", (4, 4)),
])
def test_the_timeline_is_read_from_the_report(text, expected):
    assert news.timeline(text) == expected


def _snap(status="OUT", slot="IR"):
    adams = PlayerRow(player_id="1", name="Davante Adams", position="WR", team="LA", status=status, slot=slot,
                      projection=0.0, ros_value=12.0, ros_sd=2.0)
    healthy = PlayerRow(player_id="2", name="Healthy Guy", position="WR", team="LA", status="", slot="WR",
                        projection=10.0, ros_value=10.0)
    return LeagueSnapshot(platform="espn", profile="espn", league_id="1", league_name="L", season=2026, week=7,
                          slots={"WR": 2}, bench_size=2, free_agents=[], matchup=None, synced_at="",
                          teams=[TeamRow(team_id="1", name="T", roster=[adams, healthy], is_mine=True)])


def _items(*rows):
    return [{"type": "Rotowire", "published": when, "headline": head, "story": story} for when, head, story in rows]


def test_a_reported_timeline_sets_when_he_is_back(cfg, monkeypatch):
    snap = _snap()
    monkeypatch.setattr(news, "player_items", lambda *a, **k: _items(
        ("2026-10-19T15:00:00Z", "Davante Adams (knee) expected to miss 6-10 weeks", "Adams will be out 6-10 weeks.")))
    lines = news.timelines(snap, cfg, {"davante adams": "9", "healthy guy": "8"}, allow_network=False, now=NOW)
    p = snap.teams[0].roster[0]
    assert p.reported_back == [13, 17] and p.reported_share == pytest.approx(3 / 11, abs=0.01)
    assert "6-10 weeks" in p.reported_note and lines and "back around week 13-17" in lines[0]
    assert snap.teams[0].roster[1].reported_back is None            # nothing about him


def test_an_older_report_counts_down_and_a_newer_healthy_item_cancels_it(cfg, monkeypatch):
    snap = _snap()
    monkeypatch.setattr(news, "player_items", lambda *a, **k: _items(
        ("2026-10-06T15:00:00Z", "Davante Adams out 6-10 weeks", "He will miss 6-10 weeks.")))        # two weeks ago
    news.timelines(snap, cfg, {"davante adams": "9"}, allow_network=False, now=NOW)
    assert snap.teams[0].roster[0].reported_back == [11, 15]
    monkeypatch.setattr(news, "player_items", lambda *a, **k: _items(
        ("2026-10-20T09:00:00Z", "Davante Adams practiced fully", "He is a full participant."),
        ("2026-10-06T15:00:00Z", "Davante Adams out 6-10 weeks", "He will miss 6-10 weeks.")))
    news.timelines(snap, cfg, {"davante adams": "9"}, allow_network=False, now=NOW)
    assert snap.teams[0].roster[0].reported_back is None


def test_a_season_ending_report_removes_him_for_the_year(cfg, monkeypatch):
    snap = _snap()
    monkeypatch.setattr(news, "player_items", lambda *a, **k: _items(
        ("2026-10-19T15:00:00Z", "Adams tears ACL; out for the season", "Adams is done for the season.")))
    news.timelines(snap, cfg, {"davante adams": "9"}, allow_network=False, now=NOW)
    p = snap.teams[0].roster[0]
    assert p.reported_back == [99, 99] and p.reported_share == 0.0


def _wr(pid, back=None):
    p = PlayerRow(player_id=pid, name=pid, position="WR", team="LA", status="OUT", slot="BN", projection=0.0,
                  projection_sd=5.0, outcome_sd=5.0, ros_value=12.0)
    p.reported_back = back
    return p


def test_the_simulation_sits_him_for_the_reported_weeks():
    weeks = list(range(7, 18))
    out = simulate([_wr("a", [13, 17])], weeks=weeks, byes={}, n_sims=3000, seed=2)
    played = out.played[:, 0, :]
    assert not played[:, :6].any()                       # weeks 7-12: out in every simulated season
    assert played[:, weeks.index(17)].mean() > 0.6       # back by 17 in most
    assert 0.1 < played[:, weeks.index(13)].mean() < 0.45  # back the first possible week in about a fifth


def test_the_generic_draw_without_a_report_has_him_back_much_sooner():
    weeks = list(range(7, 18))
    generic = simulate([_wr("a")], weeks=weeks, byes={}, n_sims=3000, seed=2).played[:, 0, :]
    assert generic[:, weeks.index(10)].mean() > 0.6      # a plain OUT tag: back within a few games


def test_a_season_ending_report_is_gone_and_byes_are_not_games():
    weeks = list(range(7, 18))
    gone = simulate([_wr("a", [99, 99])], weeks=weeks, byes={}, n_sims=500, seed=2)
    assert not gone.played[:, 0, :].any()
    byed = simulate([_wr("a", [12, 12])], weeks=weeks, byes={"LA": {9}}, n_sims=500, seed=2)
    assert byed.played[:, 0, weeks.index(12)].mean() > 0.9       # out_left counted five games, not six
    assert GONE > 17


def test_the_screening_value_counts_only_the_games_after_he_is_back():
    from streamer.roster.waivers import _ros

    p = _wr("a", [13, 17])
    p.reported_share = 0.2
    assert _ros(p) == pytest.approx(2.4)
    p.reported_share = None
    assert _ros(p) == pytest.approx(12.0)
    assert np.isclose(_ros(_wr("b", None)), 12.0)


def test_each_report_is_logged_once(tmp_path):
    path = tmp_path / "timeline_log.parquet"
    row = {"season": 2026, "name": "Davante Adams", "position": "WR", "reported": "2026-10-19T15:00:00+00:00",
           "weeks_low": 6, "weeks_high": 10, "season_ending": False, "back_lo": 13, "back_hi": 17, "logged_week": 7}
    assert news.record_timelines(path, [row]) == 1
    assert news.record_timelines(path, [row, dict(row, name="Other Guy")]) == 2


def test_a_timeline_in_an_article_counts_only_for_the_player_it_names():
    article = {"type": "Story", "headline": "Fantasy buzz",
               "description": "<p>The news on <a href='x'>Davante Adams</a>' injury is devastating. "
                              "Adams is expected to miss 6-10 weeks.</p><p>Evans, meanwhile, will miss 4 weeks.</p>"}
    assert news.player_timeline(article, "Adams") == ((6, 10), "Adams is expected to miss 6-10 weeks.")
    assert news.player_timeline(article, "Evans")[0] == (4, 4)
    assert news.player_timeline(article, "Kelce") is None                  # not named anywhere
    blurb = {"type": "Rotowire", "headline": "Cooper Kupp (hamstring) is out.", "story": "He should miss four weeks."}
    assert news.player_timeline(blurb, "Kupp")[0] == (4, 4)                 # "He" in a blurb about him


def test_a_list_or_another_players_injury_is_not_his_timeline():
    dump = {"type": "Story", "headline": "Dump list",
            "description": "<p>Running backs to dump: De'Von Achane, Miami Dolphins (41.4%, injured, out for the "
                           "season); Isiah Pacheco, Detroit Lions (20.1%).</p>"}
    assert news.player_timeline(dump, "Achane")[0] == "season"
    assert news.player_timeline(dump, "Pacheco") is None
    moore = {"type": "Rotowire", "headline": "Skyy Moore: In line for bigger role",
             "story": "LaFleur said Moore will be the next man up after Jayden Reed (neck) will undergo "
                      "season-ending surgery."}
    assert news.player_timeline(moore, "Moore") is None
    ekeler = {"type": "Rotowire", "headline": "Austin Ekeler: Chance at bigger role",
              "story": "With Rapoport reporting that Jonathon Brooks is scheduled to undergo surgery and is likely "
                       "to miss six weeks, the Panthers will see how Ekeler looks."}
    assert news.player_timeline(ekeler, "Ekeler") is None
    baker = {"type": "Story", "headline": "QB notes",
             "description": "<p>Shortly after Mayfield was diagnosed with the dislocated thumb, Adam Schefter "
                            "reported a loose recovery timeline in the range of 3-to-6 weeks.</p>"}
    assert news.player_timeline(baker, "Mayfield")[0] == (3, 6)
    assert news.timeline("Hurts (calf) is expected to miss the rest of the season.", "Hurts") == "season"


def test_an_article_is_used_when_the_blurbs_give_no_time(cfg, monkeypatch):
    snap = _snap()
    items = _items(("2026-10-19T15:00:00Z", "Adams sustained a ruptured hamstring", "He will have a procedure."))
    items.append({"type": "Story", "published": "2026-10-20T08:00:00Z", "headline": "Fantasy buzz",
                  "description": "<p>Adams is expected to miss 6-10 weeks.</p>"})
    monkeypatch.setattr(news, "player_items", lambda *a, **k: items)
    news.timelines(snap, cfg, {"davante adams": "9"}, allow_network=False, now=NOW)
    assert snap.teams[0].roster[0].reported_back == [13, 17]
    old = dict(items[-1], published="2026-10-05T08:00:00Z")                 # an old article is not trusted
    monkeypatch.setattr(news, "player_items", lambda *a, **k: items[:-1] + [old])
    news.timelines(snap, cfg, {"davante adams": "9"}, allow_network=False, now=NOW)
    assert snap.teams[0].roster[0].reported_back is None


def test_a_manual_timeline_sets_the_range_or_the_season(cfg):
    snap = _snap(status="", slot="WR")
    cfg.raw.setdefault("roster", {})["manual_timelines"] = {"Davante Adams": [9, 11], "Healthy Guy": "season"}
    lines = news.manual_timelines(snap, cfg)
    a, h = snap.teams[0].roster
    assert a.reported_back == [9, 11] and h.reported_back == [99, 99] and len(lines) == 2
    cfg.raw["roster"]["manual_timelines"] = {"Davante Adams": [5, 7]}           # week 7: that date has passed
    a.reported_back = None
    assert news.manual_timelines(snap, cfg) == [] and a.reported_back is None


def test_an_out_player_on_his_bye_is_still_hurt():
    weeks = list(range(10, 18))
    healthy = _wr("h"); healthy.status = ""; healthy.on_bye = True
    hurt = _wr("o"); hurt.on_bye = True; hurt.games_missed = 3
    out = simulate([healthy, hurt], weeks=weeks, byes={"LA": {10}}, n_sims=3000, seed=3)
    first = weeks.index(11)
    assert out.played[:, 0, first].mean() > 0.92          # a healthy player on bye is back next week
    assert out.played[:, 1, first].mean() < 0.75          # a hurt one, three games gone, often is not


def test_a_return_set_with_a_chance_is_back_that_often_and_otherwise_later():
    weeks = list(range(10, 18))
    p = _wr("a", [11, 11]); p.return_chance = 0.45
    q = _wr("b", [11, 11])
    out = simulate([p, q], weeks=weeks, byes={}, n_sims=4000, seed=5).played
    wk = weeks.index(11)
    assert 0.40 < out[:, 0, wk].mean() < 0.50             # 45% back in week 11
    assert out[:, 1, wk].mean() > 0.92                    # a plain reported return: back (bar new injuries)
    assert out[:, 0, weeks.index(17)].mean() > 0.55       # most of the rest are back by the end


def test_a_manual_chance_sets_the_range_and_the_chance(cfg):
    snap = _snap(status="", slot="WR")
    cfg.raw.setdefault("roster", {})["manual_timelines"] = {"Davante Adams": {"back": 11, "chance": 0.45}}
    news.manual_timelines(snap, cfg)
    a = snap.teams[0].roster[0]
    assert a.reported_back == [11, 11] and a.return_chance == 0.45 and "45%" in a.reported_note
