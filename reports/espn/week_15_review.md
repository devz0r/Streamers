# Week 15 review (2026)

_Generated 2026-12-22 10:03 ET._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 32 | 4.11 | 4.06 | 0.484 | 0.457 | 40% | 60% | 10.9 | 9.1 |
| K | 32 | 3.37 | 3.37 | 0.133 | 0.080 | 20% | 40% | 6.6 | 6.9 |

## D/ST: what it got wrong

Rank correlation 0.484 against a Vegas-only 0.457 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 10.9 points against a slate average of 9.1, and 40% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CIN | CAR | 7.0 | -5.0 | -12.0 |
| DAL | LA | 5.5 | -2.0 | -7.5 |
| MIN | DET | 10.2 | 4.0 | -6.2 |
| CLE | NYG | 10.2 | 5.0 | -5.2 |
| KC | NE | 15.3 | 11.0 | -4.3 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| DET | MIN | 7.7 | 27.0 | +19.3 |
| NO | TB | 7.7 | 19.0 | +11.3 |
| LAC | SF | 3.5 | 13.5 | +10.0 |
| JAX | HOU | 8.7 | 16.0 | +7.3 |
| ATL | WAS | 7.2 | 13.0 | +5.8 |

## Kicker: what it got wrong

Rank correlation 0.133 against a Vegas-only 0.080 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 6.6 points against a slate average of 6.9, and 20% of them finished startable (Vegas-only: 40%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| LAC | SF | 8.0 | 0.0 | -8.0 |
| ARI | NYJ | 7.4 | 1.0 | -6.4 |
| WAS | ATL | 8.4 | 2.0 | -6.4 |
| NYG | CLE | 8.3 | 2.0 | -6.3 |
| IND | TEN | 8.3 | 2.0 | -6.3 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NE | KC | 6.8 | 14.0 | +7.2 |
| SEA | PHI | 8.6 | 15.0 | +6.4 |
| LV | DEN | 8.5 | 14.0 | +5.5 |
| JAX | HOU | 7.4 | 12.0 | +4.6 |
| DET | MIN | 8.4 | 11.0 | +2.6 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.322 | -0.363 | -0.357 | -0.348 | -1.243 | +0.014 |
| Point spread | 0.278 | 0.276 | 0.246 | 0.277 | 1.062 | -0.024 |
| Opp points per drive | -0.221 | -0.229 | -0.198 | -0.226 | 0.111 | -0.018 |
| Opp sack rate allowed (O-line) | 0.204 | 0.196 | 0.081 | 0.199 | 0.156 | +0.003 |
| Sack opportunity (def x O-line x volume) | 0.199 | 0.162 | 0.090 | 0.175 | 0.084 | -0.001 |
| Opp pressure rate allowed | 0.186 | 0.055 | -0.051 | 0.102 | 0.144 | -0.005 |
| Game total | -0.163 | -0.235 | -0.265 | -0.209 | -0.651 | -0.010 |
| Takeaway opportunity | 0.120 | 0.101 | -0.029 | 0.108 | 0.071 | +0.000 |
| Opp INT rate | 0.109 | 0.088 | 0.104 | 0.096 | 0.058 | +0.009 |
| Defense points allowed per drive | -0.108 | -0.141 | -0.123 | -0.129 | -0.016 | -0.002 |
| Opp turnover-worthy play rate | 0.096 | 0.112 | 0.052 | 0.106 | -0.010 | +0.004 |
| Opp drives per game | 0.093 | 0.103 | 0.029 | 0.100 | 0.130 | -0.011 |

**Biggest divergences from the historical prior:**

- **Opp pressure-to-sack rate** is running stronger this season (0.209 vs 0.077 historically). Blended to 0.162, so its weight multiplier is 2.42x.
- **Opp pressure rate allowed** is running weaker this season (0.055 vs 0.186 historically). Blended to 0.102, so its weight multiplier is 1.09x.
- **Opp fumble-lost rate** is running stronger this season (0.097 vs 0.000 historically). Blended to 0.062, so its weight multiplier is 0.60x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.128 | 0.078 | 0.181 | 0.096 | 0.358 | +0.014 |
| Team implied total | 0.117 | 0.070 | 0.113 | 0.087 | 0.233 | -0.004 |
| Implied total x FG rate | 0.105 | 0.030 | 0.092 | 0.057 | -0.005 | -0.002 |
| Implied total x red-zone stall | 0.101 | 0.054 | 0.128 | 0.071 | 0.001 | -0.001 |
| Wind (mph) | -0.099 | -0.008 | -0.061 | -0.040 | -0.348 | +0.018 |
| Dome / indoors | 0.095 | -0.017 | 0.045 | 0.023 | 0.041 | +0.022 |
| Opponent implied total | -0.094 | -0.053 | -0.171 | -0.068 | 0.000 | +0.000 |
| Wind x 50+ attempt share | -0.083 | -0.003 | -0.123 | -0.031 | 0.008 | -0.001 |
| Kicker 50+ attempt share | 0.054 | 0.042 | -0.100 | 0.047 | 0.063 | +0.004 |
| Home field | 0.046 | -0.020 | 0.158 | 0.003 | -0.016 | -0.022 |
| TDs per drive | 0.037 | 0.017 | 0.059 | 0.024 | -0.007 | +0.000 |
| Red-zone trips per drive | 0.035 | -0.000 | 0.092 | 0.012 | -0.007 | -0.001 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.017 vs 0.095 historically). Blended to 0.023, so its weight multiplier is 0.50x.
- **Wind (mph)** is running stronger this season (-0.008 vs -0.099 historically). Blended to -0.040, so its weight multiplier is 0.81x.
- **FG attempts per drive** is running weaker this season (-0.064 vs 0.020 historically). Blended to -0.034, so its weight multiplier is 0.74x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 10.49 | 6.18 | 7.75 | -2.75 | 14 |
| MIA | 9.00 | 5.79 | 6.95 | -2.05 | 14 |
| DET | 7.93 | 10.54 | 9.59 | +1.66 | 14 |
| PHI | 9.45 | 7.04 | 7.91 | -1.54 | 14 |
| LA | 9.03 | 6.75 | 7.58 | -1.45 | 14 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| JAX | 23.10 | 16.64 | 18.99 | -4.11 | 14 |
| DAL | 23.57 | 29.79 | 27.53 | +3.95 | 14 |
| NO | 21.04 | 27.21 | 24.97 | +3.93 | 14 |
| MIN | 22.28 | 16.29 | 18.46 | -3.81 | 14 |
| BAL | 20.42 | 26.14 | 24.06 | +3.64 | 14 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.71 | 3.20 | +0.91 | 14 |
| MIA | 2.59 | 1.57 | 1.94 | -0.65 | 14 |
| CHI | 2.06 | 2.86 | 2.57 | +0.51 | 14 |
| LA | 2.63 | 1.86 | 2.14 | -0.49 | 14 |
| MIN | 2.70 | 3.43 | 3.16 | +0.46 | 14 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 15 | 5.31 | 0.359 | 61% |
| K | 15 | 3.70 | 0.065 | 44% |

