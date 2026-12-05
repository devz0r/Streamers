"""The Sleeper league archive: discovery, filters, tables, and no names kept."""

from __future__ import annotations

from streamer.data import sleeper_archive as sa


def _league(lid, status="complete", n=10, kind=0, slots=("QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN")):
    return {"league_id": lid, "status": status, "total_rosters": n, "settings": {"type": kind, "playoff_teams": 4,
            "playoff_week_start": 15, "waiver_type": 2, "waiver_budget": 100, "last_scored_leg": 2},
            "scoring_settings": {"rec": 1, "pass_td": 4}, "roster_positions": list(slots), "draft_id": f"d{lid}"}


class Fake:
    """A tiny Sleeper: two users, three leagues in 2024 (one kept, one dynasty, one IDP)."""

    calls = errors = 0

    def __init__(self):
        self.data = {
            "/user/alice": {"user_id": "u1", "username": "alice", "display_name": "Alice"},
            "/user/u1/leagues/nfl/2024": [_league("L1"), _league("L2", kind=2)],
            "/user/u2/leagues/nfl/2024": [_league("L1"), _league("L3", slots=("QB", "DL", "BN"))],
            "/league/L1/users": [{"user_id": "u1", "display_name": "Alice"}, {"user_id": "u2", "display_name": "Bob"}],
            "/league/L2/users": [], "/league/L3/users": [],
            "/league/L1/rosters": [
                {"roster_id": 1, "owner_id": "u1", "players": ["p1", "p2"], "settings": {"wins": 9, "losses": 5, "fpts": 1500, "fpts_decimal": 25}},
                {"roster_id": 2, "owner_id": "u2", "players": ["p3"], "settings": {"wins": 5, "losses": 9, "fpts": 1300}}],
            "/league/L1/matchups/1": [{"roster_id": 1, "matchup_id": 1, "points": 101.5, "starters": ["p1"], "players": ["p1", "p2"]},
                                      {"roster_id": 2, "matchup_id": 1, "points": 90.0, "starters": ["p3"], "players": ["p3"]}],
            "/league/L1/matchups/2": [],
            "/league/L1/transactions/1": [{"status": "complete", "type": "waiver", "adds": {"p9": 1}, "drops": {"p2": 1},
                                           "settings": {"waiver_bid": 12}, "created": 1, "transaction_id": "t1"},
                                          {"status": "failed", "type": "waiver", "adds": {"p8": 2}}],
            "/league/L1/transactions/2": [],
            "/league/L1/winners_bracket": [{"r": 3, "m": 1, "t1": 1, "t2": 2, "w": 1, "l": 2, "p": 1}],
            "/draft/dL1/picks": [{"pick_no": 1, "round": 1, "roster_id": 1, "player_id": "p1"}],
        }

    def get(self, path):
        self.calls += 1
        return self.data.get(path)


def test_keeps_finished_redraft_leagues_without_defensive_players():
    assert sa.keep(_league("a")) is None
    assert sa.keep(_league("a", status="in_season")) == "not finished"
    assert sa.keep(_league("a", kind=2)) == "keeper or dynasty"
    assert sa.keep(_league("a", n=16)) == "size"
    assert sa.keep(_league("a", slots=("QB", "LB"))) == "defensive players"
    no_playoffs = _league("a")
    no_playoffs["settings"]["playoff_week_start"] = 0
    assert sa.keep(no_playoffs) == "no playoffs"


def test_a_crawl_walks_out_from_the_seed_and_keeps_no_names():
    c = sa.Crawl(Fake(), [2024], max_leagues=5, salt="s")
    found = c.run("alice")
    f = c.frames()
    assert found == {2024: 1} and c.why["kept"] == 1 and c.why["keeper or dynasty"] == 1
    assert c.why["defensive players"] == 1                               # found through Bob, the second manager
    teams = f["teams"].set_index("roster_id")
    assert teams.loc[1, "fpts"] == 1500.25 and teams.loc[1, "finish"] == 1 and teams.loc[2, "finish"] == 2
    assert teams.loc[1, "manager"] == c.manager("u1") != "u1"
    assert list(f["moves"]["kind"]) == ["add", "drop"] and f["moves"]["bid"].iloc[0] == 12   # the failed claim is not kept
    assert f["weeks"]["points"].tolist() == [101.5, 90.0] and f["drafts"]["player"].tolist() == ["p1"]
    text = " ".join(str(v) for df in f.values() for v in df.astype(str).values.ravel())
    assert "Alice" not in text and "alice" not in text and "Bob" not in text and "u1" not in text.split()
    assert "L1" not in text.split() and "t1" not in text.split() and f["leagues"]["league"].iloc[0] == c.key("league", "L1")


def test_the_report_is_aggregates_only():
    c = sa.Crawl(Fake(), [2024], max_leagues=5, salt="s")
    found = c.run("alice")
    lines = sa.report(c.frames(), found, c.why, 10, 0)
    assert any(l.startswith("2024: 1 leagues kept") for l in lines)
    assert "alice" not in " ".join(lines).lower()


def test_a_seed_with_only_this_seasons_leagues_still_reaches_past_seasons():
    f = Fake()
    f.data["/user/new"] = {"user_id": "u0"}
    f.data["/user/u0/leagues/nfl/2025"] = [_league("L9", status="in_season") | {"previous_league_id": "L1"}]
    f.data["/league/L9/users"] = [{"user_id": "u0"}]
    c = sa.Crawl(f, [2024], max_leagues=5, salt="s")
    assert c.run("new") == {2024: 1}                                    # via last season's league L1, through u1 and u2


def test_a_seed_whose_last_league_was_years_ago_still_leads_in():
    f = Fake()
    f.data["/user/old"] = {"user_id": "u0"}
    f.data["/user/u0/leagues/nfl/2019"] = [_league("L0")]
    f.data["/league/L0/users"] = [{"user_id": "u0"}, {"user_id": "u1"}]
    c = sa.Crawl(f, [2024], max_leagues=5, salt="s")
    assert c.run("old") == {2024: 1}                                    # u1 from 2019 still plays in 2024
