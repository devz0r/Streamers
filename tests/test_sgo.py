"""SportsGameOdds: a second props feed, parsed into the same consensus."""

from __future__ import annotations

import pandas as pd

from streamer.data import sgo
from streamer.data.props import consensus, implied_means, to_fantasy_points


def _book(odds, line=None, available=True):
    b = {"odds": odds, "available": available}
    if line is not None:
        b["overUnder"] = line
    return b


def _event():
    pid = "PATRICK_MAHOMES_1_NFL"
    wr = "RASHEE_RICE_1_NFL"
    return {
        "eventID": "ev1", "leagueID": "NFL",
        "status": {"started": False},
        "players": {pid: {"name": "Patrick Mahomes"}, wr: {"firstName": "Rashee", "lastName": "Rice"}},
        "odds": {
            f"passing_yards-{pid}-game-ou-over": {"byBookmaker": {"pinnacle": _book("-110", "265.5"),
                                                                   "fanduel": _book("-115", "264.5")}},
            f"passing_yards-{pid}-game-ou-under": {"byBookmaker": {"pinnacle": _book("-110", "265.5"),
                                                                    "fanduel": _book("-105", "264.5")}},
            f"receiving_receptions-{wr}-game-ou-over": {"byBookmaker": {"draftkings": _book("+105", "5.5")}},
            f"receiving_receptions-{wr}-game-ou-under": {"byBookmaker": {"draftkings": _book("-125", "5.5")}},
            # The same book's touchdown as over 0.5 too: one opinion, kept once.
            f"touchdowns-{wr}-game-ou-over": {"byBookmaker": {"draftkings": _book("+145", "0.5"),
                                                               "fanduel": _book("+140", "0.5")}},
            f"touchdowns-{wr}-game-ou-under": {"byBookmaker": {"draftkings": _book("-185", "0.5"),
                                                                "fanduel": _book("-175", "0.5")}},
            f"touchdowns-{wr}-game-yn-yes": {"byBookmaker": {"draftkings": _book("+150")}},
            f"touchdowns-{wr}-game-yn-no": {"byBookmaker": {"draftkings": _book("-190")}},
            # Ignored: first half, a closed market, a team market.
            f"passing_yards-{pid}-1h-ou-over": {"byBookmaker": {"pinnacle": _book("-110", "130.5")}},
            f"receptions-{wr}-game-ou-over-x": {"byBookmaker": {}},
            "points-home-game-ml-home": {"byBookmaker": {"pinnacle": _book("-150")}},
        },
    }


def test_player_markets_become_rows_like_the_first_feeds(cfg):
    f = sgo.parse([_event()])
    assert set(f.columns) == set(sgo.COLUMNS)
    py = f[f.stat == "passing_yards"]
    assert sorted(py.bookmaker) == ["fanduel", "pinnacle"] and set(py.player) == {"Patrick Mahomes"}
    assert py.set_index("bookmaker").loc["pinnacle", "line"] == 265.5
    assert set(f[f.stat == "receptions"].bookmaker) == {"draftkings"}
    tds = f[f.stat == "anytime_td"]
    assert sorted(tds.bookmaker) == ["draftkings", "fanduel"]           # yes/no dropped for draftkings
    td = tds.set_index("bookmaker").loc["draftkings"]
    assert td.player == "Rashee Rice" and td.kind == "poisson" and td.line == 0.5
    assert td.over_price == 145.0 and td.under_price == -185.0
    # Through the same pipeline as The Odds API's rows.
    pts = to_fantasy_points(consensus(implied_means(f, cfg), cfg), cfg.for_profile("espn"))
    assert set(pts.player) == {"Patrick Mahomes", "Rashee Rice"}
    assert (pts.vegas_points > 0).all()


def test_a_price_the_first_feed_has_counts_once_and_pickem_sites_are_left_out(cfg):
    extra = sgo.parse([_event()])
    extra = pd.concat([extra, extra.iloc[[0]].assign(bookmaker="prizepicks")], ignore_index=True)
    primary = extra[extra.bookmaker == "pinnacle"].assign(player="Patrick Mahomes")
    merged = sgo.merge(primary, extra, cfg)
    assert (merged.bookmaker == "pinnacle").sum() == 1            # not twice
    assert "prizepicks" not in set(merged.bookmaker)
    assert {"fanduel", "draftkings"} <= set(merged.bookmaker)
    assert len(sgo.merge(primary.iloc[:0], extra, cfg)) == len(extra) - 1


def test_without_a_key_it_says_so_and_returns_nothing(cfg, monkeypatch, tmp_path):
    monkeypatch.delenv("SPORTSGAMEODDS_API_KEY", raising=False)
    monkeypatch.setattr(sgo, "_cache", lambda c: tmp_path / "events.json")
    frame, note = sgo.props_frame(cfg)
    assert frame.empty and "SPORTSGAMEODDS_API_KEY" in note
    assert sgo.probe(cfg) == ["SPORTSGAMEODDS_API_KEY is not set"]


def test_only_this_weeks_games_are_asked_for_and_the_month_is_tallied(cfg, monkeypatch, tmp_path):
    from datetime import UTC, datetime, timedelta

    import requests

    monkeypatch.setitem(cfg.raw["odds"]["props"]["sportsgameodds"], "early", False)
    monkeypatch.setenv("SPORTSGAMEODDS_API_KEY", "k")
    monkeypatch.setattr(sgo, "_cache", lambda c: tmp_path / "events.json")
    soon = (datetime.now(UTC) + timedelta(hours=20)).isoformat()
    later = (datetime.now(UTC) + timedelta(days=12)).isoformat()
    asked = []

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [_event() | {"status": {"startsAt": soon}},
                             _event() | {"eventID": "ev2", "status": {"startsAt": later}}]}

    def fake_get(url, params=None, headers=None, timeout=None):
        asked.append(params)
        return Resp()

    monkeypatch.setattr(requests, "get", fake_get)
    evs, note = sgo.events(cfg)
    assert "startsBefore" in asked[0] and "startsAfter" in asked[0]
    assert [e["eventID"] for e in evs] == ["ev1"]                  # the far game is dropped
    assert sgo.used_this_month(cfg) == 2                           # but both were counted
    import json

    cached = json.loads((tmp_path / "events.json").read_text())
    cached["events"].append(_event() | {"eventID": "ev3", "status": {"startsAt": later}})
    (tmp_path / "events.json").write_text(json.dumps(cached))
    assert [e["eventID"] for e in sgo.events(cfg)[0]] == ["ev1"]   # the cache is windowed too
    # Over the month's budget: nothing is fetched.
    (tmp_path / "events.json").unlink()
    monkeypatch.setitem(cfg.raw["odds"]["props"].setdefault("sportsgameodds", {}), "monthly_budget", 2)
    evs, note = sgo.events(cfg)
    assert evs == [] and "budget" in note and len(asked) == 1


def test_when_both_feeds_have_a_book_the_price_read_more_recently_counts(cfg):
    """The first feed is bought a few times a week and reused in between: its
    Friday price must not stand in for a book the second feed read an hour ago."""
    row = {"event_id": "e1", "market": "m", "stat": "receiving_yards", "kind": "normal", "player": "Wide Out",
           "line": 54.5, "over_price": -110, "under_price": -110, "yes_price": None}
    primary = pd.DataFrame([{**row, "bookmaker": "fanduel", "quoted_at": "2026-11-06T12:00:00+00:00"},
                            {**row, "bookmaker": "pinnacle", "quoted_at": "2026-11-08T12:00:00+00:00"}])
    extra = pd.DataFrame([{**row, "bookmaker": "fanduel", "line": 58.5, "quoted_at": "2026-11-08T11:00:00+00:00"},
                          {**row, "bookmaker": "pinnacle", "line": 50.5, "quoted_at": "2026-11-08T09:00:00+00:00"}])
    merged = sgo.merge(primary, extra, cfg).set_index("bookmaker")
    assert len(merged) == 2
    assert merged.loc["fanduel", "line"] == 58.5              # the second feed's, read later
    assert merged.loc["pinnacle", "line"] == 54.5             # the first feed's, read later


def test_games_about_to_start_are_re_read_on_their_own_and_stamped_with_their_own_time(cfg, monkeypatch, tmp_path):
    """A pull six hours old still stands for the slate, but the game kicking off in two hours is re-read
    (only it is asked for and counted), and each game keeps the time its own prices were read."""
    import json
    from datetime import UTC, datetime, timedelta

    import requests

    monkeypatch.setitem(cfg.raw["odds"]["props"]["sportsgameodds"], "early", False)
    monkeypatch.setenv("SPORTSGAMEODDS_API_KEY", "k")
    monkeypatch.setattr(sgo, "_cache", lambda c: tmp_path / "events.json")
    now = datetime.now(UTC)
    iso = lambda h: (now + timedelta(hours=h)).isoformat()          # noqa: E731
    stale = (now - timedelta(minutes=80)).isoformat()
    cached = {"fetched_at": stale, "event_times": {},
              "events": [_event() | {"eventID": "soon", "status": {"startsAt": iso(2)}},
                         _event() | {"eventID": "later", "status": {"startsAt": iso(30)}}]}
    (tmp_path / "events.json").write_text(json.dumps(cached))
    asked = []

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [_event() | {"eventID": "soon", "status": {"startsAt": iso(2)}, "marker": "fresh"}]}

    monkeypatch.setattr(requests, "get", lambda url, params=None, headers=None, timeout=None: asked.append(params) or Resp())
    evs, note = sgo.events(cfg)
    assert len(asked) == 1 and "re-read" in note and sgo.used_this_month(cfg) == 1
    assert {e["eventID"]: e.get("marker") for e in evs} == {"soon": "fresh", "later": None}
    assert sgo.EVENT_FETCHED["soon"] > datetime.fromisoformat(stale) and sgo.EVENT_FETCHED["later"] == datetime.fromisoformat(stale)
    stamps = sgo.quote_stamps(pd.Series(["soon", "later", "unknown"]))
    assert stamps.iloc[0] > stamps.iloc[1]
    # Straight away again: its read is a minute old, so nothing more is asked.
    sgo.events(cfg)
    assert len(asked) == 1
    # Over 85% of the month's budget: the re-read waits for the six-hour pull.
    monkeypatch.setitem(cfg.raw["odds"]["props"].setdefault("sportsgameodds", {}), "monthly_budget", 1)
    data = json.loads((tmp_path / "events.json").read_text())
    data["event_times"]["soon"] = stale
    (tmp_path / "events.json").write_text(json.dumps(data))
    sgo.events(cfg)
    assert len(asked) == 1


def test_the_fast_re_read_is_off_when_nothing_is_about_to_start():
    from datetime import UTC, datetime, timedelta

    now = datetime.now(UTC)
    blob = {"fetched_at": (now - timedelta(hours=3)).isoformat(), "event_times": {}}
    far = [{"eventID": "a", "status": {"startsAt": (now + timedelta(hours=20)).isoformat()}}]
    near = [{"eventID": "a", "status": {"startsAt": (now + timedelta(hours=3)).isoformat()}}]
    assert not sgo.fast_due(blob, far, now, {}) and sgo.fast_due(blob, near, now, {})
    assert not sgo.fast_due(blob, near, now, {"fast_hours": 0})


def test_the_week_ends_after_monday_night():
    from datetime import UTC, datetime

    at = lambda *a: datetime(2026, 12, *a, tzinfo=UTC)  # noqa: E731
    assert sgo.week_end(at(29, 4, 28)) == at(29, 5)                                   # Monday night, Eastern
    assert sgo.week_end(at(29, 7, 38)) == datetime(2027, 1, 5, 5, tzinfo=UTC)         # Tuesday, after it
    on = {"early": True}
    assert sgo.horizon(at(29, 20), on) == datetime(2027, 1, 5, 5, tzinfo=UTC)         # all of this week's games
    assert sgo.horizon(at(27, 15), on) == at(31, 15)                                  # Sunday: never deep into next week
    assert sgo.horizon(at(29, 20), {}) == datetime(2027, 1, 2, 20, tzinfo=UTC)


def test_early_games_are_asked_for_once_the_week_turns_over_and_marked(cfg, monkeypatch, tmp_path):
    """A pull from before the turnover does not stand in for this week's Sunday games, the early ones are named,
    and they are the first to go when the month's budget runs short."""
    import requests
    import time_machine

    monkeypatch.setenv("SPORTSGAMEODDS_API_KEY", "k")
    monkeypatch.setattr(sgo, "_cache", lambda _cfg: tmp_path / "events.json")
    conf = cfg.raw["odds"]["props"].setdefault("sportsgameodds", {})
    monkeypatch.setitem(conf, "early", True)
    thursday = _event() | {"eventID": "thu", "status": {"startsAt": "2027-01-01T01:15:00Z"}}
    sunday = _event() | {"eventID": "sun", "status": {"startsAt": "2027-01-03T18:00:00Z"}}
    asked = []

    class Resp:
        def __init__(self, until):
            self.until = until

        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [e for e in (thursday, sunday) if e["status"]["startsAt"] < self.until]}

    def get(url, params=None, headers=None, timeout=None):
        asked.append(params["startsBefore"])
        return Resp(params["startsBefore"])

    monkeypatch.setattr(requests, "get", get)
    with time_machine.travel("2026-12-29T04:00:00+00:00", tick=False):
        assert [e["eventID"] for e in sgo.events(cfg)[0]] == ["thu"] and not sgo.EARLY
    with time_machine.travel("2026-12-29T07:00:00+00:00", tick=False):
        assert [e["eventID"] for e in sgo.events(cfg)[0]] == ["thu", "sun"]           # three hours later: asked again
        assert sgo.EARLY == {"sun"} and asked[-1] == "2027-01-05T05:00:00Z"
        frame = sgo.props_frame(cfg)[0]
        assert set(frame["event_id"]) == {"thu", "sun"} and set(sgo.without_early(frame)["event_id"]) == {"thu"}
    with time_machine.travel("2026-12-29T09:00:00+00:00", tick=False):
        sgo.events(cfg)
        assert len(asked) == 2 and sgo.EARLY == {"sun"}                               # that pull still stands
    with time_machine.travel("2026-12-30T20:00:00+00:00", tick=False):
        sgo.events(cfg)
        assert not sgo.EARLY                                                          # inside the window now
    monkeypatch.setitem(conf, "fast_share", 0.0)                                      # past the share of the budget
    (tmp_path / "events.json").unlink()
    with time_machine.travel("2026-12-29T09:00:00+00:00", tick=False):
        assert [e["eventID"] for e in sgo.events(cfg)[0]] == ["thu"]
    sgo.EARLY.clear()
