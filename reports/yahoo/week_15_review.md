# Week 15 review (2026)

_Generated 2026-12-22 10:03 ET._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 32 | 3.63 | 3.59 | 0.361 | 0.397 | 60% | 80% | 7.4 | 7.0 |
| K | 32 | 3.23 | 3.22 | 0.127 | 0.093 | 40% | 40% | 7.2 | 7.2 |

## D/ST: what it got wrong

Rank correlation 0.361 against a Vegas-only 0.397 -- behind the Vegas-only ranking, which is a bad week. The five recommended units averaged 7.4 points against a slate average of 7.0, and 60% of them finished startable (Vegas-only: 80%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CIN | CAR | 5.9 | -3.0 | -8.9 |
| MIN | DET | 8.1 | 1.0 | -7.1 |
| HOU | JAX | 8.8 | 4.0 | -4.8 |
| KC | NE | 11.7 | 7.0 | -4.7 |
| DAL | LA | 4.5 | 0.0 | -4.5 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| DET | MIN | 5.9 | 17.0 | +11.1 |
| LAC | SF | 3.1 | 13.0 | +9.9 |
| NO | TB | 5.7 | 15.0 | +9.3 |
| JAX | HOU | 7.0 | 14.0 | +7.0 |
| WAS | ATL | 8.2 | 15.0 | +6.8 |

## Kicker: what it got wrong

Rank correlation 0.127 against a Vegas-only 0.093 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 7.2 points against a slate average of 7.2, and 40% of them finished startable (Vegas-only: 40%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| LAC | SF | 8.3 | 1.0 | -7.3 |
| IND | TEN | 8.7 | 2.0 | -6.7 |
| MIA | GB | 7.4 | 1.0 | -6.4 |
| ARI | NYJ | 7.7 | 2.0 | -5.7 |
| WAS | ATL | 8.7 | 3.0 | -5.7 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NE | KC | 7.1 | 14.0 | +6.9 |
| SEA | PHI | 8.9 | 15.0 | +6.1 |
| LV | DEN | 8.7 | 14.0 | +5.3 |
| JAX | HOU | 7.8 | 12.0 | +4.2 |
| DET | MIN | 8.8 | 11.0 | +2.2 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.289 | -0.330 | -0.339 | -0.315 | -0.936 | +0.010 |
| Point spread | 0.265 | 0.261 | 0.230 | 0.263 | 0.876 | -0.021 |
| Opp points per drive | -0.185 | -0.195 | -0.210 | -0.191 | 0.101 | -0.019 |
| Opp sack rate allowed (O-line) | 0.161 | 0.149 | 0.025 | 0.153 | 0.087 | +0.002 |
| Sack opportunity (def x O-line x volume) | 0.160 | 0.112 | 0.045 | 0.129 | 0.031 | -0.002 |
| Opp pressure rate allowed | 0.152 | 0.037 | -0.088 | 0.078 | 0.077 | -0.010 |
| Game total | -0.124 | -0.202 | -0.255 | -0.174 | -0.380 | -0.012 |
| Takeaway opportunity | 0.119 | 0.086 | -0.014 | 0.098 | 0.063 | +0.000 |
| Defense points allowed per drive | -0.098 | -0.135 | -0.137 | -0.122 | -0.021 | +0.003 |
| Opp INT rate | 0.093 | 0.062 | 0.096 | 0.073 | 0.031 | +0.011 |
| Defense INT rate | 0.085 | 0.054 | -0.061 | 0.065 | 0.042 | -0.004 |
| Opp drives per game | 0.084 | 0.089 | 0.030 | 0.087 | 0.122 | -0.009 |

**Biggest divergences from the historical prior:**

- **Opp pressure rate allowed** is running weaker this season (0.037 vs 0.152 historically). Blended to 0.078, so its weight multiplier is 0.94x.
- **Opp pressure-to-sack rate** is running stronger this season (0.166 vs 0.053 historically). Blended to 0.126, so its weight multiplier is 2.17x.
- **Opp pass rate** is running weaker this season (-0.048 vs 0.052 historically). Blended to -0.012, so its weight multiplier is 0.14x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.134 | 0.077 | 0.198 | 0.098 | 0.360 | +0.014 |
| Team implied total | 0.122 | 0.072 | 0.137 | 0.090 | 0.237 | -0.003 |
| Implied total x FG rate | 0.109 | 0.036 | 0.115 | 0.062 | -0.003 | -0.002 |
| Implied total x red-zone stall | 0.106 | 0.057 | 0.142 | 0.075 | 0.002 | -0.001 |
| Opponent implied total | -0.099 | -0.049 | -0.175 | -0.067 | 0.000 | +0.000 |
| Wind (mph) | -0.097 | -0.006 | -0.057 | -0.039 | -0.319 | +0.019 |
| Dome / indoors | 0.094 | -0.014 | 0.046 | 0.025 | 0.054 | +0.023 |
| Wind x 50+ attempt share | -0.080 | -0.003 | -0.122 | -0.030 | 0.008 | -0.001 |
| Kicker 50+ attempt share | 0.058 | 0.039 | -0.104 | 0.046 | 0.064 | +0.005 |
| Home field | 0.046 | -0.026 | 0.160 | -0.000 | -0.031 | -0.022 |
| TDs per drive | 0.038 | 0.023 | 0.080 | 0.029 | -0.008 | +0.001 |
| Red-zone trips per drive | 0.037 | 0.007 | 0.112 | 0.018 | -0.009 | -0.003 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.014 vs 0.094 historically). Blended to 0.025, so its weight multiplier is 0.53x.
- **Wind (mph)** is running stronger this season (-0.006 vs -0.097 historically). Blended to -0.039, so its weight multiplier is 0.80x.
- **Wind x 50+ attempt share** is running stronger this season (-0.003 vs -0.080 historically). Blended to -0.030, so its weight multiplier is 0.76x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 8.18 | 4.29 | 5.70 | -2.48 | 14 |
| MIA | 6.89 | 4.14 | 5.14 | -1.75 | 14 |
| PHI | 7.35 | 5.29 | 6.04 | -1.31 | 14 |
| HOU | 7.84 | 5.79 | 6.53 | -1.30 | 14 |
| BUF | 7.37 | 5.36 | 6.09 | -1.28 | 14 |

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
| DST | 15 | 4.23 | 0.329 | 72% |
| K | 15 | 3.61 | 0.060 | 49% |

