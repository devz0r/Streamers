# Week 12 review (2026)

_Generated 2026-12-02 04:34 UTC._

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 32 | 4.90 | 4.85 | 0.319 | 0.351 | 60% | 60% | 10.8 | 7.9 |
| K | 32 | 3.29 | 3.31 | 0.333 | 0.279 | 80% | 60% | 11.4 | 8.8 |

## D/ST: what it got wrong

Rank correlation 0.319 against a Vegas-only 0.351 -- behind the Vegas-only ranking, which is a bad week. The five recommended units averaged 10.8 points against a slate average of 7.9, and 60% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| TB | CAR | 8.7 | 0.0 | -8.7 |
| LAC | NE | 8.2 | 0.0 | -8.2 |
| HOU | BAL | 8.3 | 2.0 | -6.3 |
| TEN | JAX | 3.1 | -3.0 | -6.1 |
| CHI | DET | 5.5 | 0.0 | -5.5 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| PIT | DEN | 7.0 | 29.0 | +22.0 |
| MIN | ATL | 9.0 | 20.0 | +11.0 |
| WAS | ARI | 9.2 | 20.0 | +10.8 |
| SF | SEA | 7.5 | 15.0 | +7.5 |
| PHI | DAL | 3.7 | 10.0 | +6.3 |

## Kicker: what it got wrong

Rank correlation 0.333 against a Vegas-only 0.279 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 11.4 points against a slate average of 8.8, and 80% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| C.McLaughlin | CAR | 8.9 | 2.0 | -6.9 |
| J.Moody | MIN | 8.7 | 2.0 | -6.7 |
| W.Reichard | ATL | 9.8 | 4.0 | -5.8 |
| C.Smyth | CIN | 7.9 | 3.0 | -4.9 |
| C.Dicker | NE | 8.6 | 4.0 | -4.6 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| K.Fairbairn | BAL | 9.2 | 18.0 | +8.8 |
| B.McManus | GB | 8.7 | 17.0 | +8.3 |
| C.Little | TEN | 9.2 | 15.0 | +5.8 |
| M.Gay | CLE | 7.5 | 13.0 | +5.5 |
| S.Shrader | NYG | 8.9 | 14.0 | +5.1 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.289 | -0.334 | -0.492 | -0.316 | -0.955 | -0.015 |
| Point spread | 0.265 | 0.266 | 0.417 | 0.266 | 0.907 | -0.009 |
| Opp points per drive | -0.185 | -0.202 | -0.380 | -0.195 | 0.120 | -0.013 |
| Opp sack rate allowed (O-line) | 0.161 | 0.167 | 0.230 | 0.164 | 0.096 | -0.005 |
| Sack opportunity (def x O-line x volume) | 0.160 | 0.122 | 0.139 | 0.137 | 0.035 | +0.001 |
| Opp pressure rate allowed | 0.152 | 0.045 | 0.007 | 0.089 | 0.082 | -0.020 |
| Game total | -0.124 | -0.203 | -0.264 | -0.170 | -0.368 | -0.039 |
| Takeaway opportunity | 0.119 | 0.095 | 0.112 | 0.105 | 0.069 | -0.011 |
| Defense points allowed per drive | -0.098 | -0.132 | -0.223 | -0.118 | -0.014 | -0.006 |
| Opp INT rate | 0.093 | 0.054 | 0.202 | 0.070 | 0.016 | +0.008 |
| Defense INT rate | 0.085 | 0.059 | -0.005 | 0.069 | 0.045 | -0.019 |
| Opp drives per game | 0.084 | 0.115 | 0.111 | 0.102 | 0.132 | +0.008 |

**Biggest divergences from the historical prior:**

- **Opp pass rate** is running weaker this season (-0.077 vs 0.052 historically). Blended to -0.024, so its weight multiplier is 0.26x.
- **Opp pressure-to-sack rate** is running stronger this season (0.177 vs 0.053 historically). Blended to 0.126, so its weight multiplier is 2.14x.
- **Opp fumble-lost rate** is running stronger this season (0.111 vs -0.006 historically). Blended to 0.063, so its weight multiplier is 0.60x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.134 | 0.049 | 0.112 | 0.084 | 0.345 | +0.003 |
| Team implied total | 0.122 | 0.071 | 0.168 | 0.092 | 0.248 | +0.010 |
| Implied total x FG rate | 0.109 | 0.030 | 0.127 | 0.063 | -0.006 | -0.001 |
| Implied total x red-zone stall | 0.106 | 0.039 | 0.094 | 0.067 | 0.000 | -0.002 |
| Opponent implied total | -0.099 | -0.006 | -0.013 | -0.044 | -0.001 | -0.000 |
| Wind (mph) | -0.097 | -0.001 | 0.029 | -0.040 | -0.311 | +0.008 |
| Dome / indoors | 0.094 | -0.015 | -0.006 | 0.030 | 0.072 | +0.015 |
| Wind x 50+ attempt share | -0.080 | 0.014 | 0.042 | -0.025 | 0.008 | +0.001 |
| Kicker 50+ attempt share | 0.058 | 0.072 | 0.117 | 0.066 | 0.078 | +0.001 |
| Home field | 0.046 | -0.069 | -0.012 | -0.022 | -0.077 | +0.012 |
| TDs per drive | 0.038 | 0.026 | 0.097 | 0.031 | -0.013 | -0.005 |
| Red-zone trips per drive | 0.037 | -0.004 | 0.044 | 0.013 | -0.008 | -0.003 |

**Biggest divergences from the historical prior:**

- **Home field** is running weaker this season (-0.069 vs 0.046 historically). Blended to -0.022, so its weight multiplier is 0.46x.
- **Dome / indoors** is running weaker this season (-0.015 vs 0.094 historically). Blended to 0.030, so its weight multiplier is 0.63x.
- **Wind (mph)** is running stronger this season (-0.001 vs -0.097 historically). Blended to -0.040, so its weight multiplier is 0.83x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 8.18 | 4.83 | 6.17 | -2.01 | 12 |
| PHI | 7.35 | 4.73 | 5.83 | -1.52 | 11 |
| MIA | 6.89 | 4.55 | 5.53 | -1.35 | 11 |
| SEA | 7.60 | 5.27 | 6.25 | -1.34 | 11 |
| MIN | 7.48 | 9.55 | 8.68 | +1.19 | 11 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| BAL | 20.42 | 26.67 | 24.17 | +3.75 | 12 |
| MIN | 22.28 | 15.91 | 18.59 | -3.69 | 11 |
| JAX | 23.10 | 17.00 | 19.57 | -3.53 | 11 |
| TEN | 23.69 | 29.73 | 27.18 | +3.50 | 11 |
| DAL | 23.57 | 29.25 | 26.98 | +3.41 | 12 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.64 | 3.07 | +0.78 | 11 |
| MIN | 2.70 | 3.73 | 3.30 | +0.59 | 11 |
| MIA | 2.59 | 1.64 | 2.04 | -0.55 | 11 |
| CHI | 2.06 | 3.00 | 2.60 | +0.55 | 11 |
| LAC | 2.55 | 1.64 | 2.02 | -0.53 | 11 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 12 | 4.26 | 0.343 | 70% |
| K | 12 | 3.68 | 0.054 | 52% |

