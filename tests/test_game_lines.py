"""Game lines: parsing the feed, pricing numbers on the margin distribution, sure bets, settling."""

import numpy as np
import pandas as pd
import pytest

from streamer.config import get_config
from streamer.data import game_lines as G

STARTS = "2026-11-09T18:00:00Z"
NOW = pd.Timestamp("2026-11-08T12:00:00Z")


@pytest.fixture(autouse=True)
def _margin_history(monkeypatch):
    """The games the margin model prices against, made here: ``data/raw/schedules.parquet`` is
    not in git, so a clean checkout (or a parallel first run that has to fetch it) failed these tests."""
    rng = np.random.default_rng(5)
    n = 6000
    spread = rng.uniform(-14, 14, n).round(1)
    total_line = rng.normal(45, 4.5, n).round(1)
    result = (spread + rng.normal(0, 13.2, n)).round()
    for key, share in ((3, 1.2), (7, 0.5)):                  # football's key numbers: margins pile up on 3 and 7
        pull = share * np.exp(-(((np.abs(result) - key) / 2.5) ** 2))
        result = np.where(rng.random(n) < pull, np.sign(result) * key, result)
    frame = pd.DataFrame({"season": rng.integers(2006, 2026, n), "spread_line": spread, "total_line": total_line,
                          "result": result, "total": (total_line + rng.normal(0, 9.5, n)).round()})
    monkeypatch.setattr(G, "_games", lambda raw_dir: frame)
    G._dist.cache_clear()
    yield
    G._dist.cache_clear()


def _event(books: dict) -> dict:
    """books: name -> (home ml, away ml, home spread, home sp price, away sp price, total, over, under)."""
    odds = {}
    for book, (hml, aml, sp, hsp, asp, tot, ov, un) in books.items():
        def put(key, side_price, book=book, **extra):
            odds.setdefault(key, {"byBookmaker": {}})["byBookmaker"][book] = {"odds": str(side_price), **extra}
        put("points-home-game-ml-home", hml)
        put("points-away-game-ml-away", aml)
        put("points-home-game-sp-home", hsp, spread=str(sp))
        put("points-away-game-sp-away", asp, spread=str(-sp))
        put("points-all-game-ou-over", ov, overUnder=str(tot))
        put("points-all-game-ou-under", un, overUnder=str(tot))
        put("points-home-game-ou-over", -110, overUnder="24.5")        # a team total: not the game's
        put("points-home-game-ou-under", -110, overUnder="24.5")
    return {"eventID": "g1", "status": {"startsAt": STARTS},
            "teams": {"home": {"names": {"long": "Buffalo Bills"}}, "away": {"names": {"long": "Miami Dolphins"}}},
            "odds": odds}


def test_the_feed_is_read_into_one_row_per_book_and_market():
    f = G.parse([_event({"draftkings": (-160, 135, -3.0, -110, -110, 46.5, -110, -110)})])
    assert set(f.market) == {"moneyline", "spread", "total"}
    sp = f[f.market == "spread"].iloc[0]
    assert (sp.home, sp.away, sp.line) == ("BUF", "MIA", -3.0)
    assert f[f.market == "total"].iloc[0].line == 46.5                # the game total, not the home team's


def test_a_book_still_at_minus_two_and_a_half_is_flagged_against_minus_three_and_a_half(tmp_path, monkeypatch):
    cfg = get_config()
    books = {b: (-180, 150, -3.5, -110, -110, 46.5, -110, -110) for b in ("draftkings", "fanduel", "caesars")}
    books["betmgm"] = (-180, 150, -2.5, -110, -110, 46.5, -110, -110)       # a stale half point through 3
    f = G.parse([_event(books)]).assign(logged_at="2026-11-08T11:00:00+00:00")
    b = G.board(cfg, f, now=NOW)
    top = b.iloc[0]
    assert (top.market, top.book, top.side) == ("spread", "betmgm", "a") and top.ev > 0.05
    assert G.side_text(top) == "BUF -2.5"


def test_a_sure_bet_on_the_moneyline():
    cfg = get_config()
    books = {"draftkings": (-120, 110, -1.5, -110, -110, 46.5, -110, -110),
             "fanduel": (-105, -105, -1.5, -110, -110, 46.5, -110, -110),
             "caesars": (-130, 125, -1.5, -110, -110, 46.5, -110, -110)}
    f = G.parse([_event(books)]).assign(logged_at="2026-11-08T11:00:00+00:00")
    arbs = [a for a in G.hedges(cfg, f, now=NOW)["arbs"] if a["market"] == "moneyline"]
    assert arbs and arbs[0]["book_a"] == "fanduel" and arbs[0]["book_b"] == "caesars" and arbs[0]["profit"] > 0


def test_a_long_shot_moneyline_is_not_flagged():
    """Scaling two prices to one overstates a long shot (8.9% won against 12.0% read, 2006-2025)."""
    cfg = get_config()
    books = {b: (-900, 600, -13.5, -110, -110, 46.5, -110, -110) for b in ("draftkings", "fanduel", "caesars")}
    books["betmgm"] = (-900, 800, -13.5, -110, -110, 46.5, -110, -110)      # the best price on the long shot
    f = G.parse([_event(books)]).assign(logged_at="2026-11-08T11:00:00+00:00")
    b = G.board(cfg, f, now=NOW)
    ml = b[b.market == "moneyline"]
    assert "b" not in set(ml.side)                                          # the away long shot is left out
    assert "a" in set(ml.side)


def test_a_sure_bet_needs_both_game_prices_read_close_together():
    cfg = get_config()
    books = {"draftkings": (-120, 110, -1.5, -110, -110, 46.5, -110, -110),
             "fanduel": (-105, -105, -1.5, -110, -110, 46.5, -110, -110),
             "caesars": (-130, 125, -1.5, -110, -110, 46.5, -110, -110)}
    f = G.parse([_event(books)]).assign(logged_at="2026-11-08T11:00:00+00:00")
    f.loc[f.bookmaker == "caesars", "logged_at"] = "2026-11-08T10:00:00+00:00"      # read an hour earlier
    arbs = [a for a in G.hedges(cfg, f, now=NOW)["arbs"] if a["market"] == "moneyline"]
    assert not any("caesars" in (a["book_a"], a["book_b"]) for a in arbs)


def test_wind_unders_are_logged_once_and_graded_against_the_close(tmp_path, monkeypatch):
    cfg = get_config()
    monkeypatch.setattr(G, "wind_log_path", lambda c: tmp_path / "wind_under_log.parquet")
    books = {b: (-180, 150, -3.5, -110, -110, 44.5, -110, -110) for b in ("draftkings", "fanduel", "caesars")}
    f = G.parse([_event(books)]).assign(logged_at="2026-11-08T11:00:00+00:00")
    b = G.board(cfg, f, now=NOW)
    assert G.flag_wind(b, {("BUF", "MIA"): 8.0}, cfg) == 0                    # calm: nothing
    assert G.flag_wind(b, {("BUF", "MIA"): 22.0}, cfg) == 0                   # 20+ is priced in full
    assert G.flag_wind(b, {("BUF", "MIA"): 14.0}, cfg) == 1
    assert G.flag_wind(b, {("BUF", "MIA"): 14.0}, cfg) == 0                   # once a game
    logged = pd.read_parquet(tmp_path / "wind_under_log.parquet")
    assert list(logged.side) == ["b"] and logged.iloc[0].line == 44.5 and logged.iloc[0].wind == 14.0
    # The total closes at 43.5 (toward the under) and the game lands on 41: a win that beat the close.
    close = f[f.market == "total"].assign(line=43.5, logged_at="2026-11-09T17:30:00+00:00")
    monkeypatch.setattr(G, "settle", lambda c, p=None: logged.assign(result="win"))
    rec = G.wind_record(cfg, pd.concat([f, close]))
    assert rec["wins"] == 1 and rec["toward"] == 1.0 and rec["clv_n"] == 1


def test_the_wind_trial_section_renders():
    from streamer.data.betting_page import _wind_html

    html = _wind_html({"rows": [{"home": "BUF", "away": "MIA", "wind": 14.2, "line": 44.5, "price": -108, "book": "fanduel"}],
                       "record": {"settled": 3, "wins": 2, "losses": 1, "profit": 0.8, "toward": 0.67},
                       "low": 10.0, "high": 20.0}, lambda r: f"{r['away']} @ {r['home']}")
    assert "Wind unders: on trial" in html and "Under 44.5" in html and "2-1" in html and "67%" in html


def test_a_game_bet_found_again_at_another_price_counts_once():
    import pandas as pd

    from streamer.data import game_lines

    rows = pd.DataFrame([dict(event_id="e", market="total", side="a", price=-110.0, ev=0.03, result="win",
                              logged_at="2026-12-01T12:00"),
                         dict(event_id="e", market="total", side="a", price=120.0, ev=0.05, result="win",
                              logged_at="2026-12-02T12:00"),
                         dict(event_id="e", market="total", side="b", price=-110.0, ev=0.02, result="loss",
                              logged_at="2026-12-01T12:00")])
    got = game_lines.summary(rows.iloc[::-1])
    assert (got["flagged"], got["wins"], got["losses"]) == (2, 1, 1)
    assert abs(got["profit"] - (100 / 110 - 1.0)) < 1e-9                        # the first price, not the later one
