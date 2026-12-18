# Week 7 review (2026)

_Historical grades recovered from pregame commits._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 28 | 6.33 | 6.38 | 0.148 | 0.059 | 60% | 40% | 7.3 | 6.0 |
| K | 28 | 3.51 | 3.49 | 0.150 | 0.390 | 80% | 60% | 9.9 | 7.1 |

## D/ST: what it got wrong

Rank correlation 0.148 against a Vegas-only 0.059 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 7.3 points against a slate average of 6.0, and 60% of them finished startable (Vegas-only: 40%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CAR | TB | 11.1 | -4.0 | -15.1 |
| PHI | DAL | 7.5 | -5.0 | -12.5 |
| HOU | NYG | 15.2 | 4.0 | -11.2 |
| TEN | CLE | 13.8 | 3.5 | -10.3 |
| KC | SEA | 10.6 | 0.5 | -10.1 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| TB | CAR | 9.0 | 32.0 | +23.0 |
| ATL | SF | 6.1 | 11.0 | +4.9 |
| MIN | IND | 13.6 | 15.5 | +1.9 |
| CIN | BAL | 11.0 | 12.5 | +1.5 |
| IND | MIN | 9.7 | 11.0 | +1.3 |

## Kicker: what it got wrong

Rank correlation 0.150 against a Vegas-only 0.390 -- behind the Vegas-only ranking, which is a bad week. The five recommended units averaged 9.9 points against a slate average of 7.1, and 80% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CAR | TB | 8.4 | 0.5 | -7.9 |
| SF | ATL | 9.0 | 1.5 | -7.5 |
| NYG | HOU | 7.7 | 1.0 | -6.7 |
| IND | MIN | 8.6 | 3.0 | -5.6 |
| NO | PIT | 8.6 | 3.0 | -5.6 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CHI | NE | 8.1 | 14.0 | +5.9 |
| DAL | PHI | 8.4 | 14.0 | +5.6 |
| DEN | ARI | 9.2 | 14.0 | +4.8 |
| TB | CAR | 8.0 | 12.0 | +4.0 |
| ARI | DEN | 7.4 | 11.0 | +3.6 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.316 | -0.280 | -0.271 | -0.300 | -1.285 | +0.009 |
| Point spread | 0.273 | 0.165 | 0.133 | 0.223 | 1.082 | +0.002 |
| Opp points per drive | -0.219 | -0.165 | -0.158 | -0.194 | 0.136 | +0.003 |
| Opp sack rate allowed (O-line) | 0.210 | 0.152 | 0.160 | 0.183 | 0.167 | +0.002 |
| Sack opportunity (def x O-line x volume) | 0.204 | 0.155 | 0.157 | 0.181 | 0.151 | +0.001 |
| Opp pressure rate allowed | 0.191 | 0.047 | 0.136 | 0.124 | 0.209 | -0.001 |
| Game total | -0.161 | -0.238 | -0.252 | -0.196 | -0.696 | +0.018 |
| Takeaway opportunity | 0.119 | 0.058 | 0.015 | 0.091 | 0.076 | +0.000 |
| Opp INT rate | 0.109 | -0.009 | -0.015 | 0.054 | 0.011 | -0.016 |
| Defense points allowed per drive | -0.108 | -0.107 | -0.066 | -0.108 | -0.020 | +0.004 |
| Opp turnover-worthy play rate | 0.096 | 0.042 | 0.054 | 0.071 | -0.029 | -0.010 |
| Opp drives per game | 0.092 | 0.140 | 0.057 | 0.114 | 0.149 | +0.002 |

**Biggest divergences from the historical prior:**

- **Opp pressure rate allowed** is running weaker this season (0.047 vs 0.191 historically). Blended to 0.124, so its weight multiplier is 1.31x.
- **Opp pass rate** is running weaker this season (-0.094 vs 0.037 historically). Blended to -0.023, so its weight multiplier is 0.24x.
- **Opp fumble-lost rate** is running stronger this season (0.129 vs 0.000 historically). Blended to 0.059, so its weight multiplier is 0.59x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.128 | 0.010 | 0.091 | 0.073 | 0.369 | +0.015 |
| Team implied total | 0.117 | 0.006 | 0.047 | 0.066 | 0.229 | +0.011 |
| Implied total x FG rate | 0.105 | -0.030 | 0.026 | 0.043 | -0.004 | -0.002 |
| Implied total x red-zone stall | 0.101 | -0.005 | 0.073 | 0.052 | 0.001 | +0.002 |
| Wind (mph) | -0.099 | -0.008 | -0.078 | -0.057 | -0.386 | +0.031 |
| Dome / indoors | 0.095 | -0.038 | -0.007 | 0.033 | 0.080 | +0.015 |
| Opponent implied total | -0.094 | -0.009 | -0.086 | -0.054 | -0.000 | +0.001 |
| Wind x 50+ attempt share | -0.083 | 0.011 | -0.062 | -0.040 | 0.009 | +0.000 |
| Kicker 50+ attempt share | 0.054 | 0.069 | 0.043 | 0.061 | 0.064 | -0.004 |
| Home field | 0.046 | -0.131 | -0.098 | -0.036 | -0.080 | +0.007 |
| TDs per drive | 0.037 | -0.016 | -0.060 | 0.012 | -0.003 | -0.002 |
| Red-zone trips per drive | 0.035 | -0.040 | -0.078 | 0.000 | -0.004 | -0.001 |

**Biggest divergences from the historical prior:**

- **Home field** is running weaker this season (-0.131 vs 0.046 historically). Blended to -0.036, so its weight multiplier is 0.82x.
- **Implied total x FG rate** is running weaker this season (-0.030 vs 0.105 historically). Blended to 0.043, so its weight multiplier is 0.81x.
- **Dome / indoors** is running weaker this season (-0.038 vs 0.095 historically). Blended to 0.033, so its weight multiplier is 0.70x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 11.80 | 4.57 | 8.43 | -3.37 | 7 |
| PHI | 10.81 | 4.21 | 7.73 | -3.08 | 7 |
| MIA | 10.29 | 4.50 | 7.81 | -2.48 | 6 |
| LA | 10.34 | 5.64 | 8.15 | -2.19 | 7 |
| IND | 10.26 | 5.93 | 8.24 | -2.02 | 7 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| MIN | 22.28 | 12.33 | 18.01 | -4.26 | 6 |
| BUF | 20.01 | 28.50 | 23.65 | +3.64 | 6 |
| NO | 21.04 | 27.71 | 24.15 | +3.12 | 7 |
| JAX | 23.10 | 17.33 | 20.63 | -2.47 | 6 |
| ARI | 25.24 | 29.71 | 27.33 | +2.09 | 7 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| PHI | 2.72 | 1.14 | 1.98 | -0.73 | 7 |
| MIA | 2.59 | 1.00 | 1.91 | -0.68 | 6 |
| LA | 2.63 | 1.43 | 2.07 | -0.56 | 7 |
| DAL | 2.61 | 1.43 | 2.06 | -0.55 | 7 |
| CIN | 2.23 | 3.50 | 2.77 | +0.54 | 6 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 7 | 5.66 | 0.256 | 51% |
| K | 7 | 3.81 | 0.043 | 34% |

