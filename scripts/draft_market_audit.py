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
        return "wrong-year", {}
    players = data.get("players") or []
    ids = {}
    for row in players:
        try:
            adp = float(row["adp"])
        except (KeyError, ValueError, TypeError):
            continue
        if row.get("player_id") and math.isfinite(adp) and adp > 0:
            ids[row["player_id"]] = adp
    return f"players={len(ids)} dates={'..'.join(dates)}", ids


def main():
    report = []
    for year in range(2016, 2027):
        boards, counts = [], []
        for teams in (10, 14):
            ids = {}
            try:
                r = requests.get("https://fantasyfootballcalculator.com/api/v1/adp/ppr",
                                 params={"teams": teams, "year": year}, timeout=12)
                status = f"http={r.status_code}"
                if r.status_code == 200:
                    status, ids = coverage(r.json(), year)
            except (requests.RequestException, ValueError, TypeError, AttributeError):
                status = "unavailable"
            counts.append(f"{teams}t {status}")
            boards.append(ids)
            if status == "http=429":
                print("::notice title=Draft market::Rate limited")
                return
            time.sleep(1)
        a, b = boards
        shared = a.keys() & b.keys()
        different = sum(a[k] != b[k] for k in shared)
        report.append(f"{year} {' '.join(counts)} changed={different}/{len(shared)}")
    # GitHub caps separate annotations per step.
    print("::notice title=Draft market::" + " | ".join(report))


if __name__ == "__main__":
    main()
