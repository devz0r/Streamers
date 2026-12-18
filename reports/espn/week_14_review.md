# Week 14 review (2026)

_Historical grades recovered from pregame commits._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 30 | 5.73 | 5.74 | 0.361 | 0.344 | 80% | 80% | 13.1 | 8.1 |
| K | 30 | 3.92 | 3.87 | 0.074 | 0.053 | 40% | 60% | 9.3 | 8.7 |

## D/ST: what it got wrong

Rank correlation 0.361 against a Vegas-only 0.344 -- slightly ahead of ranking on the Vegas number alone. The five recommended units averaged 13.1 points against a slate average of 8.1, and 80% of them finished startable (Vegas-only: 80%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CHI | MIA | 16.1 | 2.0 | -14.1 |
| BUF | GB | 7.6 | -5.0 | -12.6 |
| NO | CAR | 7.3 | -4.0 | -11.3 |
| ATL | CLE | 11.3 | 2.0 | -9.3 |
| NYG | SEA | 7.9 | 0.0 | -7.9 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| IND | PHI | 9.0 | 21.5 | +12.5 |
| CIN | KC | 6.2 | 18.0 | +11.8 |
| SEA | NYG | 14.3 | 24.0 | +9.7 |
| LAC | LV | 8.9 | 18.0 | +9.1 |
| SF | LA | 9.8 | 17.0 | +7.2 |

## Kicker: what it got wrong

Rank correlation 0.074 against a Vegas-only 0.053 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 9.3 points against a slate average of 8.7, and 40% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| PHI | IND | 7.6 | 0.0 | -7.6 |
| ATL | CLE | 7.0 | -0.5 | -7.5 |
| BUF | GB | 8.5 | 3.0 | -5.5 |
| TB | BAL | 7.3 | 2.5 | -4.8 |
| NYG | SEA | 6.9 | 3.0 | -3.9 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NYJ | DEN | 7.4 | 18.0 | +10.6 |
| CIN | KC | 7.9 | 16.0 | +8.1 |
| MIA | CHI | 6.1 | 13.0 | +6.9 |
| HOU | WAS | 8.2 | 15.0 | +6.8 |
| LA | SF | 7.2 | 13.0 | +5.8 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.322 | -0.366 | -0.427 | -0.349 | -1.257 | +0.005 |
| Point spread | 0.278 | 0.284 | 0.349 | 0.282 | 1.086 | -0.013 |
| Opp points per drive | -0.221 | -0.217 | -0.214 | -0.218 | 0.129 | -0.005 |
| Opp sack rate allowed (O-line) | 0.204 | 0.186 | 0.102 | 0.193 | 0.153 | -0.005 |
| Sack opportunity (def x O-line x volume) | 0.199 | 0.155 | 0.118 | 0.171 | 0.086 | -0.001 |
| Opp pressure rate allowed | 0.186 | 0.054 | -0.023 | 0.104 | 0.149 | -0.000 |
| Game total | -0.163 | -0.230 | -0.247 | -0.205 | -0.641 | -0.010 |
| Takeaway opportunity | 0.120 | 0.098 | -0.033 | 0.107 | 0.070 | -0.002 |
| Opp INT rate | 0.109 | 0.077 | 0.162 | 0.089 | 0.049 | -0.001 |
| Defense points allowed per drive | -0.108 | -0.139 | -0.130 | -0.127 | -0.014 | +0.004 |
| Opp turnover-worthy play rate | 0.096 | 0.102 | 0.115 | 0.100 | -0.014 | -0.009 |
| Opp drives per game | 0.093 | 0.106 | 0.049 | 0.101 | 0.141 | +0.012 |

**Biggest divergences from the historical prior:**

- **Opp pressure rate allowed** is running weaker this season (0.054 vs 0.186 historically). Blended to 0.104, so its weight multiplier is 1.12x.
- **Opp pressure-to-sack rate** is running stronger this season (0.197 vs 0.077 historically). Blended to 0.152, so its weight multiplier is 2.25x.
- **Opp fumble-lost rate** is running stronger this season (0.097 vs 0.000 historically). Blended to 0.061, so its weight multiplier is 0.60x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.128 | 0.073 | 0.190 | 0.093 | 0.344 | -0.004 |
| Team implied total | 0.117 | 0.076 | 0.197 | 0.092 | 0.236 | -0.006 |
| Implied total x FG rate | 0.105 | 0.034 | 0.132 | 0.061 | -0.004 | +0.003 |
| Implied total x red-zone stall | 0.101 | 0.064 | 0.164 | 0.078 | 0.002 | -0.002 |
| Wind (mph) | -0.099 | -0.007 | 0.008 | -0.042 | -0.367 | -0.006 |
| Dome / indoors | 0.095 | -0.025 | 0.003 | 0.020 | 0.019 | -0.020 |
| Opponent implied total | -0.094 | -0.038 | -0.117 | -0.059 | 0.000 | -0.000 |
| Wind x 50+ attempt share | -0.083 | -0.003 | -0.015 | -0.033 | 0.009 | -0.000 |
| Kicker 50+ attempt share | 0.054 | 0.033 | -0.032 | 0.041 | 0.059 | -0.005 |
| Home field | 0.046 | -0.009 | 0.283 | 0.011 | 0.007 | +0.041 |
| TDs per drive | 0.037 | 0.003 | 0.051 | 0.016 | -0.007 | -0.002 |
| Red-zone trips per drive | 0.035 | -0.017 | 0.027 | 0.002 | -0.006 | +0.002 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.025 vs 0.095 historically). Blended to 0.020, so its weight multiplier is 0.50x.
- **Wind (mph)** is running stronger this season (-0.007 vs -0.099 historically). Blended to -0.042, so its weight multiplier is 0.84x.
- **FG attempts per drive** is running weaker this season (-0.068 vs 0.020 historically). Blended to -0.035, so its weight multiplier is 0.80x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 10.49 | 6.65 | 8.12 | -2.38 | 13 |
| MIA | 9.00 | 5.92 | 7.10 | -1.90 | 13 |
| MIN | 9.69 | 12.42 | 11.38 | +1.69 | 13 |
| LA | 9.03 | 6.65 | 7.56 | -1.47 | 13 |
| PHI | 9.45 | 7.27 | 8.10 | -1.35 | 13 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| MIN | 22.28 | 15.46 | 18.06 | -4.22 | 13 |
| NO | 21.04 | 27.77 | 25.20 | +4.17 | 13 |
| BAL | 20.42 | 27.15 | 24.59 | +4.17 | 13 |
| DAL | 23.57 | 29.77 | 27.41 | +3.84 | 13 |
| JAX | 23.10 | 17.15 | 19.42 | -3.68 | 13 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.46 | 3.02 | +0.72 | 13 |
| MIA | 2.59 | 1.54 | 1.94 | -0.65 | 13 |
| MIN | 2.70 | 3.62 | 3.27 | +0.57 | 13 |
| LA | 2.63 | 1.77 | 2.10 | -0.53 | 13 |
| TB | 2.57 | 1.77 | 2.07 | -0.50 | 13 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 14 | 5.40 | 0.350 | 63% |
| K | 14 | 3.73 | 0.060 | 46% |

