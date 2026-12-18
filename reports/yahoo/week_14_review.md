# Week 14 review (2026)

_Historical grades recovered from pregame commits._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 30 | 4.92 | 4.97 | 0.341 | 0.354 | 100% | 100% | 10.6 | 6.4 |
| K | 30 | 3.79 | 3.74 | 0.064 | 0.060 | 40% | 60% | 9.8 | 9.1 |

## D/ST: what it got wrong

Rank correlation 0.341 against a Vegas-only 0.354 -- essentially level with the Vegas-only ranking. The five recommended units averaged 10.6 points against a slate average of 6.4, and 100% of them finished startable (Vegas-only: 100%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| BUF | GB | 6.2 | -4.0 | -10.2 |
| NO | CAR | 5.6 | -2.0 | -7.6 |
| CHI | MIA | 12.4 | 5.0 | -7.4 |
| LV | LAC | 8.1 | 1.0 | -7.1 |
| DEN | NYJ | 8.1 | 1.0 | -7.1 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| IND | PHI | 6.8 | 21.0 | +14.2 |
| LAC | LV | 6.8 | 17.0 | +10.2 |
| CIN | KC | 5.3 | 15.0 | +9.7 |
| NE | MIN | 6.7 | 13.0 | +6.3 |
| SEA | NYG | 11.0 | 17.0 | +6.0 |

## Kicker: what it got wrong

Rank correlation 0.064 against a Vegas-only 0.060 -- slightly ahead of ranking on the Vegas number alone. The five recommended units averaged 9.8 points against a slate average of 9.1, and 40% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| PHI | IND | 8.0 | 0.0 | -8.0 |
| ATL | CLE | 7.3 | 1.0 | -6.3 |
| BUF | GB | 8.8 | 4.0 | -4.8 |
| TB | BAL | 7.7 | 3.0 | -4.7 |
| LAC | LV | 8.4 | 5.0 | -3.4 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NYJ | DEN | 7.8 | 19.0 | +11.2 |
| CIN | KC | 8.2 | 16.0 | +7.8 |
| MIA | CHI | 6.3 | 13.0 | +6.7 |
| HOU | WAS | 8.6 | 15.0 | +6.4 |
| LA | SF | 7.6 | 13.0 | +5.4 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.289 | -0.334 | -0.414 | -0.317 | -0.946 | +0.001 |
| Point spread | 0.265 | 0.271 | 0.334 | 0.269 | 0.897 | -0.015 |
| Opp points per drive | -0.185 | -0.180 | -0.207 | -0.182 | 0.120 | -0.003 |
| Opp sack rate allowed (O-line) | 0.161 | 0.144 | 0.056 | 0.150 | 0.085 | -0.002 |
| Sack opportunity (def x O-line x volume) | 0.160 | 0.110 | 0.070 | 0.128 | 0.033 | -0.008 |
| Opp pressure rate allowed | 0.152 | 0.045 | -0.023 | 0.085 | 0.087 | +0.002 |
| Game total | -0.124 | -0.196 | -0.245 | -0.169 | -0.368 | -0.020 |
| Takeaway opportunity | 0.119 | 0.086 | -0.001 | 0.098 | 0.062 | -0.004 |
| Defense points allowed per drive | -0.098 | -0.140 | -0.168 | -0.124 | -0.025 | +0.006 |
| Opp INT rate | 0.093 | 0.048 | 0.148 | 0.065 | 0.020 | -0.002 |
| Defense INT rate | 0.085 | 0.060 | -0.089 | 0.069 | 0.046 | +0.006 |
| Opp drives per game | 0.084 | 0.090 | 0.055 | 0.088 | 0.131 | +0.008 |

**Biggest divergences from the historical prior:**

- **Opp pressure rate allowed** is running weaker this season (0.045 vs 0.152 historically). Blended to 0.085, so its weight multiplier is 1.03x.
- **Opp pass rate** is running weaker this season (-0.052 vs 0.052 historically). Blended to -0.013, so its weight multiplier is 0.15x.
- **Opp pressure-to-sack rate** is running stronger this season (0.152 vs 0.053 historically). Blended to 0.114, so its weight multiplier is 1.89x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.134 | 0.070 | 0.197 | 0.094 | 0.346 | -0.005 |
| Team implied total | 0.122 | 0.078 | 0.210 | 0.094 | 0.240 | -0.006 |
| Implied total x FG rate | 0.109 | 0.040 | 0.150 | 0.066 | -0.001 | +0.004 |
| Implied total x red-zone stall | 0.106 | 0.068 | 0.173 | 0.082 | 0.003 | -0.002 |
| Opponent implied total | -0.099 | -0.033 | -0.114 | -0.058 | 0.000 | -0.000 |
| Wind (mph) | -0.097 | -0.005 | 0.013 | -0.040 | -0.338 | -0.003 |
| Dome / indoors | 0.094 | -0.022 | -0.004 | 0.022 | 0.032 | -0.019 |
| Wind x 50+ attempt share | -0.080 | -0.002 | -0.011 | -0.031 | 0.009 | -0.001 |
| Kicker 50+ attempt share | 0.058 | 0.030 | -0.031 | 0.040 | 0.059 | -0.006 |
| Home field | 0.046 | -0.015 | 0.283 | 0.008 | -0.010 | +0.040 |
| TDs per drive | 0.038 | 0.007 | 0.064 | 0.019 | -0.008 | -0.001 |
| Red-zone trips per drive | 0.037 | -0.011 | 0.038 | 0.007 | -0.006 | +0.001 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.022 vs 0.094 historically). Blended to 0.022, so its weight multiplier is 0.50x.
- **Wind (mph)** is running stronger this season (-0.005 vs -0.097 historically). Blended to -0.040, so its weight multiplier is 0.82x.
- **FG attempts per drive** is running weaker this season (-0.058 vs 0.021 historically). Blended to -0.029, so its weight multiplier is 0.70x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 8.18 | 4.54 | 5.93 | -2.25 | 13 |
| MIA | 6.89 | 4.31 | 5.29 | -1.60 | 13 |
| BUF | 7.37 | 5.31 | 6.09 | -1.28 | 13 |
| HOU | 7.84 | 6.00 | 6.70 | -1.14 | 13 |
| PHI | 7.35 | 5.54 | 6.23 | -1.12 | 13 |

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
| DST | 14 | 4.28 | 0.327 | 73% |
| K | 14 | 3.64 | 0.055 | 50% |

