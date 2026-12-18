# Week 13 review (2026)

_Historical grades recovered from pregame commits._

Some or all forecasts use Git commit times as evidence of availability. Exact publication times are unknown.

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 28 | 4.44 | 4.35 | 0.451 | 0.444 | 80% | 60% | 11.3 | 7.8 |
| K | 28 | 3.48 | 3.49 | 0.155 | 0.089 | 80% | 40% | 12.2 | 8.6 |

## D/ST: what it got wrong

Rank correlation 0.451 against a Vegas-only 0.444 -- slightly ahead of ranking on the Vegas number alone. The five recommended units averaged 11.3 points against a slate average of 7.8, and 80% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| WAS | TEN | 10.5 | 1.0 | -9.5 |
| CIN | CLE | 14.1 | 5.0 | -9.1 |
| HOU | PIT | 12.5 | 4.5 | -8.0 |
| JAX | CHI | 9.0 | 1.0 | -8.0 |
| MIA | DEN | 5.0 | -3.0 | -8.0 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CLE | CIN | 7.9 | 16.5 | +8.6 |
| CHI | JAX | 10.5 | 18.5 | +8.0 |
| SEA | DAL | 8.7 | 16.0 | +7.3 |
| DET | ATL | 7.7 | 12.0 | +4.3 |
| GB | NO | 11.4 | 15.5 | +4.1 |

## Kicker: what it got wrong

Rank correlation 0.155 against a Vegas-only 0.089 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 12.2 points against a slate average of 8.6, and 80% of them finished startable (Vegas-only: 40%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| LA | KC | 8.6 | 3.0 | -5.6 |
| JAX | CHI | 8.0 | 2.5 | -5.5 |
| CAR | MIN | 8.3 | 3.0 | -5.3 |
| HOU | PIT | 7.9 | 3.0 | -4.9 |
| CIN | CLE | 8.7 | 4.0 | -4.7 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NE | BUF | 7.1 | 17.0 | +9.9 |
| GB | NO | 8.8 | 18.0 | +9.2 |
| ARI | PHI | 7.3 | 16.0 | +8.7 |
| LAC | TB | 6.9 | 15.0 | +8.1 |
| DEN | MIA | 9.0 | 14.0 | +5.0 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.322 | -0.367 | -0.471 | -0.349 | -1.262 | +0.007 |
| Point spread | 0.278 | 0.287 | 0.377 | 0.284 | 1.098 | +0.018 |
| Opp points per drive | -0.221 | -0.220 | -0.280 | -0.221 | 0.134 | +0.007 |
| Opp sack rate allowed (O-line) | 0.204 | 0.197 | 0.133 | 0.200 | 0.158 | -0.006 |
| Sack opportunity (def x O-line x volume) | 0.199 | 0.161 | 0.152 | 0.176 | 0.087 | +0.004 |
| Opp pressure rate allowed | 0.186 | 0.060 | -0.018 | 0.110 | 0.149 | +0.001 |
| Game total | -0.163 | -0.229 | -0.283 | -0.203 | -0.631 | +0.038 |
| Takeaway opportunity | 0.120 | 0.107 | 0.061 | 0.112 | 0.073 | -0.002 |
| Opp INT rate | 0.109 | 0.082 | 0.221 | 0.093 | 0.050 | +0.007 |
| Defense points allowed per drive | -0.108 | -0.140 | -0.186 | -0.128 | -0.018 | -0.013 |
| Opp turnover-worthy play rate | 0.096 | 0.116 | 0.200 | 0.108 | -0.005 | +0.002 |
| Opp drives per game | 0.093 | 0.104 | 0.046 | 0.100 | 0.129 | -0.008 |

**Biggest divergences from the historical prior:**

- **Opp pressure-to-sack rate** is running stronger this season (0.203 vs 0.077 historically). Blended to 0.153, so its weight multiplier is 2.30x.
- **Opp pressure rate allowed** is running weaker this season (0.060 vs 0.186 historically). Blended to 0.110, so its weight multiplier is 1.18x.
- **Opp fumble-lost rate** is running stronger this season (0.123 vs 0.000 historically). Blended to 0.074, so its weight multiplier is 0.60x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.128 | 0.068 | 0.142 | 0.091 | 0.349 | +0.006 |
| Team implied total | 0.117 | 0.076 | 0.175 | 0.092 | 0.242 | -0.003 |
| Implied total x FG rate | 0.105 | 0.029 | 0.104 | 0.059 | -0.007 | +0.002 |
| Implied total x red-zone stall | 0.101 | 0.063 | 0.154 | 0.078 | 0.003 | +0.005 |
| Wind (mph) | -0.099 | -0.009 | 0.044 | -0.045 | -0.360 | -0.025 |
| Dome / indoors | 0.095 | -0.019 | -0.061 | 0.025 | 0.040 | -0.024 |
| Opponent implied total | -0.094 | -0.030 | -0.055 | -0.055 | 0.000 | +0.001 |
| Wind x 50+ attempt share | -0.083 | -0.005 | 0.011 | -0.036 | 0.009 | +0.002 |
| Kicker 50+ attempt share | 0.054 | 0.042 | -0.024 | 0.047 | 0.064 | -0.013 |
| Home field | 0.046 | -0.039 | 0.190 | -0.006 | -0.035 | +0.027 |
| TDs per drive | 0.037 | -0.010 | -0.022 | 0.008 | -0.006 | +0.007 |
| Red-zone trips per drive | 0.035 | -0.040 | -0.075 | -0.010 | -0.008 | -0.002 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.019 vs 0.095 historically). Blended to 0.025, so its weight multiplier is 0.54x.
- **FG attempts per drive** is running weaker this season (-0.079 vs 0.020 historically). Blended to -0.040, so its weight multiplier is 0.86x.
- **Wind (mph)** is running stronger this season (-0.009 vs -0.099 historically). Blended to -0.045, so its weight multiplier is 0.90x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 10.49 | 6.65 | 8.12 | -2.38 | 13 |
| MIA | 9.00 | 6.04 | 7.22 | -1.78 | 12 |
| MIN | 9.69 | 12.54 | 11.40 | +1.71 | 12 |
| CHI | 8.10 | 10.67 | 9.64 | +1.54 | 12 |
| LAC | 8.53 | 6.08 | 7.06 | -1.47 | 12 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 23.57 | 29.77 | 27.41 | +3.84 | 13 |
| MIN | 22.28 | 16.00 | 18.51 | -3.77 | 12 |
| BAL | 20.42 | 26.67 | 24.17 | +3.75 | 12 |
| JAX | 23.10 | 17.83 | 19.94 | -3.16 | 12 |
| TEN | 23.69 | 28.92 | 26.82 | +3.14 | 12 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.42 | 2.97 | +0.67 | 12 |
| LAC | 2.55 | 1.50 | 1.92 | -0.63 | 12 |
| MIA | 2.59 | 1.58 | 1.98 | -0.60 | 12 |
| MIN | 2.70 | 3.67 | 3.28 | +0.58 | 12 |
| CHI | 2.06 | 2.92 | 2.57 | +0.52 | 12 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 13 | 5.38 | 0.349 | 62% |
| K | 13 | 3.72 | 0.059 | 46% |

