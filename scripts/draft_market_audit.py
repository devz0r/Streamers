"""Count public Fantasy Football Calculator snake-draft ADP. No league access."""
import math
import time

import requests


def coverage(data, year):
    meta = data.get("meta") or {}
    dates = [str(meta.get(k, ""))[:10] for k in ("start_date", "end_date")]
    if not all(len(d) == 10 and d.replace("-", "").isdigit() for d in dates):
        dates = ["?", "?"]
    if any(d != "?" and not d.startswith(str(year)) for d in dates):
        return "wrong-year"
    players = data.get("players") or []
    ids = set()
    for row in players:
        try:
            adp = float(row["adp"])
        except (KeyError, ValueError, TypeError):
            continue
        if row.get("player_id") and math.isfinite(adp) and adp > 0:
            ids.add(row["player_id"])
    return f"players={len(ids)} dates={'..'.join(dates)}"


def main():
    for year in range(2016, 2027):
        for scoring, teams in (("ppr", 10), ("ppr", 14)):
            try:
                r = requests.get(f"https://fantasyfootballcalculator.com/api/v1/adp/{scoring}",
                                 params={"teams": teams, "year": year}, timeout=12)
                status = coverage(r.json(), year) if r.status_code == 200 else f"http={r.status_code}"
            except (requests.RequestException, ValueError, TypeError, AttributeError):
                status = "unavailable"
            print("::notice title=Draft market::ADP_AUDIT", year, scoring, teams, status, flush=True)
            if status == "http=429":
                return
            time.sleep(1)


if __name__ == "__main__":
    main()
