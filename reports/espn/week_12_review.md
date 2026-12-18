# Week 12 review (2026)

_Historical grades recovered from pregame commits._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 32 | 5.66 | 5.61 | 0.200 | 0.254 | 40% | 40% | 11.5 | 10.2 |
| K | 32 | 3.31 | 3.30 | 0.149 | 0.262 | 60% | 40% | 10.4 | 8.4 |

## D/ST: what it got wrong

Rank correlation 0.200 against a Vegas-only 0.254 -- behind the Vegas-only ranking, which is a bad week. The five recommended units averaged 11.5 points against a slate average of 10.2, and 40% of them finished startable (Vegas-only: 40%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| TB | CAR | 11.0 | 0.0 | -11.0 |
| HOU | BAL | 10.6 | 1.0 | -9.6 |
| CHI | DET | 6.6 | -2.5 | -9.1 |
| JAX | TEN | 12.1 | 5.0 | -7.1 |
| LAC | NE | 11.0 | 4.5 | -6.5 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| PIT | DEN | 8.1 | 31.0 | +22.9 |
| SF | SEA | 9.6 | 26.0 | +16.4 |
| WAS | ARI | 11.8 | 24.0 | +12.2 |
| MIN | ATL | 11.5 | 21.5 | +10.0 |
| BAL | HOU | 5.6 | 15.0 | +9.4 |

## Kicker: what it got wrong

Rank correlation 0.149 against a Vegas-only 0.262 -- behind the Vegas-only ranking, which is a bad week. The five recommended units averaged 10.4 points against a slate average of 8.4, and 60% of them finished startable (Vegas-only: 40%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| TB | CAR | 8.5 | 0.0 | -8.5 |
| ATL | MIN | 8.4 | 2.0 | -6.4 |
| MIN | ATL | 9.6 | 4.0 | -5.6 |
| KC | BUF | 8.4 | 3.0 | -5.4 |
| DEN | PIT | 8.2 | 3.0 | -5.2 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| LA | GB | 8.6 | 17.0 | +8.4 |
| HOU | BAL | 9.0 | 17.0 | +8.0 |
| JAX | TEN | 8.9 | 15.0 | +6.1 |
| LV | CLE | 7.1 | 13.0 | +5.9 |
| IND | NYG | 8.5 | 14.0 | +5.5 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.322 | -0.365 | -0.493 | -0.347 | -1.269 | -0.007 |
| Point spread | 0.278 | 0.268 | 0.388 | 0.272 | 1.080 | -0.033 |
| Opp points per drive | -0.221 | -0.245 | -0.394 | -0.235 | 0.127 | -0.013 |
| Opp sack rate allowed (O-line) | 0.204 | 0.210 | 0.268 | 0.208 | 0.163 | +0.000 |
| Sack opportunity (def x O-line x volume) | 0.199 | 0.164 | 0.196 | 0.178 | 0.082 | -0.007 |
| Opp pressure rate allowed | 0.186 | 0.059 | 0.036 | 0.111 | 0.148 | -0.018 |
| Game total | -0.163 | -0.249 | -0.305 | -0.214 | -0.669 | -0.060 |
| Takeaway opportunity | 0.120 | 0.110 | 0.114 | 0.114 | 0.075 | -0.021 |
| Opp INT rate | 0.109 | 0.087 | 0.231 | 0.096 | 0.043 | +0.015 |
| Defense points allowed per drive | -0.108 | -0.132 | -0.208 | -0.122 | -0.006 | +0.003 |
| Opp turnover-worthy play rate | 0.096 | 0.129 | 0.236 | 0.115 | -0.007 | +0.005 |
| Opp drives per game | 0.093 | 0.133 | 0.129 | 0.116 | 0.137 | +0.010 |

**Biggest divergences from the historical prior:**

- **Opp pressure-to-sack rate** is running stronger this season (0.221 vs 0.077 historically). Blended to 0.162, so its weight multiplier is 2.46x.
- **Opp fumble-lost rate** is running stronger this season (0.142 vs 0.000 historically). Blended to 0.084, so its weight multiplier is 0.60x.
- **Opp pressure rate allowed** is running weaker this season (0.059 vs 0.186 historically). Blended to 0.111, so its weight multiplier is 1.20x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.128 | 0.054 | 0.114 | 0.085 | 0.343 | +0.001 |
| Team implied total | 0.117 | 0.073 | 0.166 | 0.091 | 0.246 | +0.008 |
| Implied total x FG rate | 0.105 | 0.027 | 0.121 | 0.059 | -0.009 | -0.001 |
| Implied total x red-zone stall | 0.101 | 0.038 | 0.092 | 0.064 | -0.002 | -0.002 |
| Wind (mph) | -0.099 | -0.002 | 0.025 | -0.042 | -0.335 | +0.009 |
| Dome / indoors | 0.095 | -0.017 | -0.001 | 0.029 | 0.064 | +0.019 |
| Opponent implied total | -0.094 | -0.012 | -0.017 | -0.046 | -0.001 | -0.000 |
| Wind x 50+ attempt share | -0.083 | 0.014 | 0.037 | -0.026 | 0.008 | +0.001 |
| Kicker 50+ attempt share | 0.054 | 0.075 | 0.105 | 0.066 | 0.077 | +0.001 |
| Home field | 0.046 | -0.062 | -0.015 | -0.018 | -0.062 | +0.012 |
| TDs per drive | 0.037 | 0.023 | 0.095 | 0.029 | -0.012 | -0.005 |
| Red-zone trips per drive | 0.035 | -0.009 | 0.044 | 0.009 | -0.006 | -0.000 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.017 vs 0.095 historically). Blended to 0.029, so its weight multiplier is 0.61x.
- **Home field** is running weaker this season (-0.062 vs 0.046 historically). Blended to -0.018, so its weight multiplier is 0.39x.
- **Wind (mph)** is running stronger this season (-0.002 vs -0.099 historically). Blended to -0.042, so its weight multiplier is 0.85x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 10.49 | 7.04 | 8.42 | -2.07 | 12 |
| MIN | 9.69 | 13.14 | 11.69 | +2.00 | 11 |
| PHI | 9.45 | 6.36 | 7.66 | -1.79 | 11 |
| MIA | 9.00 | 6.41 | 7.50 | -1.50 | 11 |
| IND | 9.07 | 6.83 | 7.73 | -1.34 | 12 |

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
| DST | 12 | 5.45 | 0.341 | 60% |
| K | 12 | 3.73 | 0.051 | 43% |

