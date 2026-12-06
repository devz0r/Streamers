"""Print the weather forecast as issued for every outdoor game, 2022-2025, as CSV.

    python scripts/fetch_weather_forecasts.py

For ``fit_weather_factors.py --forecast``: Open-Meteo's archive of forecasts
as issued (the same fetch as ``grade_weather_skill.forecasts``: precipitation
summed and wind and temperature averaged over the kickoff hours), one line per
game between ``--- CSV`` and ``--- END``, so the table can be read from the run
log (the sandbox reaches neither Open-Meteo nor run artifacts). Weather only.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> int:
    import grade_weather_skill as gws
    from streamer.config import get_config
    from streamer.data.nflverse import games_frame

    g = games_frame(get_config())
    g = g[(g["game_type"] == "REG") & g["season"].isin(gws.SEASONS)].drop_duplicates("game_id")
    out = g[g["is_dome"].fillna(0).astype(int).eq(0)]
    wx = gws.forecasts(out)
    print(f"{len(wx)} of {len(out)} outdoor games with an archived forecast", flush=True)
    print("--- CSV")
    print("game_id,wind,precip,temp")
    for r in wx.itertuples():
        print(f"{r.game_id},{r.fc_wind:.2f},{r.precip:.2f},{r.fc_temp:.1f}")
    print("--- END")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
