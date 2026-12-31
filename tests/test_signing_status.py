"""Where a current signing is listed, logged as each source shows it at the time."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pandas as pd

from streamer.league.model import PlayerRow
from streamer.roster import signing_status

NOW = datetime(2026, 12, 16, 15, tzinfo=UTC)


def _mixon(**kw):
    p = PlayerRow(player_id="1", name="Joe Mixon", position="RB", team="SEA", status="NA", slot="FA", **kw)
    p.signing_team, p.signing_odds, p.signing_seen = "SEA", 0.67, "2026-12-09T15:14:29+00:00"
    return p


def _rosters(status):
    return pd.DataFrame([dict(full_name="Joe Mixon", position="RB", team="SEA", week=w, status=status,
                              status_description_abbr="P07" if status == "DEV" else "A01") for w in (14, 15)])


def test_each_source_is_read_for_a_signing_and_only_changes_are_logged(tmp_path):
    path = tmp_path / signing_status.LOG
    sleeper = {"4018": {"full_name": "Joe Mixon", "position": "RB", "team": "SEA", "status": "Practice Squad"}}
    other = PlayerRow(player_id="2", name="Not Signed", position="RB", team="SEA", slot="FA")
    rows = signing_status.observe([_mixon(), other], 2026, "yahoo", _rosters("DEV"), sleeper, NOW)
    assert len(rows) == 1
    r = rows[0]
    assert (r["nfl_week"], r["nfl_status"], r["nfl_code"]) == (15, "DEV", "P07")
    assert (r["sleeper_team"], r["sleeper_status"]) == ("SEA", "Practice Squad")
    assert (r["platform_team"], r["platform_status"], r["platform_projects"]) == ("SEA", "NA", False)
    assert signing_status.record(path, rows) == 1
    # The same listing an hour later adds nothing; a promotion adds a dated row.
    later = signing_status.observe([_mixon()], 2026, "yahoo", _rosters("DEV"), sleeper, NOW + timedelta(hours=1))
    assert signing_status.record(path, later) == 0
    promoted = signing_status.observe([_mixon(platform_projection=6.5)], 2026, "yahoo", _rosters("ACT"), sleeper,
                                      NOW + timedelta(days=2))
    assert signing_status.record(path, promoted) == 1
    log = pd.read_parquet(path)
    assert list(log.nfl_status) == ["DEV", "ACT"] and list(log.platform_projects) == [False, True]


def test_a_missing_source_still_logs_the_others(tmp_path):
    rows = signing_status.observe([_mixon()], 2026, "espn", pd.DataFrame(), {}, NOW)
    assert rows[0]["nfl_status"] == "" and rows[0]["nfl_week"] is None and rows[0]["platform_team"] == "SEA"
    assert signing_status.record(tmp_path / signing_status.LOG, rows) == 1


def test_a_player_logged_without_a_roster_week_does_not_stop_the_log(tmp_path):
    path = tmp_path / signing_status.LOG
    unlisted = signing_status.observe([_mixon()], 2026, "yahoo", pd.DataFrame(), {}, NOW)
    assert signing_status.record(path, unlisted) == 1
    again = signing_status.observe([_mixon()], 2026, "yahoo", pd.DataFrame(), {}, NOW + timedelta(hours=1))
    assert signing_status.record(path, again) == 0
    listed = signing_status.observe([_mixon()], 2026, "yahoo", _rosters("DEV"), {}, NOW + timedelta(hours=2))
    assert signing_status.record(path, listed) == 1
