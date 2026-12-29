# Week 16 review (2026)

_Generated 2026-12-29 10:50 ET._

MAE uses the last forecast before each scheduled kickoff. Ranks and top five use one complete slate before the first kickoff. Kicker outcomes combine all kicks by the team, including games without attempts.

## How the model did

| Position | n | MAE | Vegas-only MAE | Rank corr | Vegas-only rank corr | Top-5 hit rate | Vegas-only top-5 | Top-5 avg pts | Slate avg |
|---|---|---|---|---|---|---|---|---|---|
| DST | 32 | 5.17 | 5.17 | 0.377 | 0.389 | 60% | 60% | 14.1 | 10.2 |
| K | 32 | 3.77 | 3.69 | 0.230 | 0.123 | 60% | 60% | 9.2 | 8.4 |

## D/ST: what it got wrong

Rank correlation 0.377 against a Vegas-only 0.389 -- essentially level with the Vegas-only ranking. The five recommended units averaged 14.1 points against a slate average of 10.2, and 60% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| NE | NYJ | 9.5 | 0.0 | -9.5 |
| ATL | TB | 9.4 | 1.0 | -8.4 |
| PHI | HOU | 9.2 | 1.0 | -8.2 |
| BUF | DEN | 6.6 | -1.0 | -7.6 |
| LA | SEA | 9.9 | 3.0 | -6.9 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| CLE | BAL | 8.6 | 25.5 | +16.9 |
| KC | SF | 6.6 | 18.0 | +11.4 |
| CAR | PIT | 10.1 | 20.5 | +10.4 |
| LV | TEN | 7.3 | 17.5 | +10.2 |
| NYJ | NE | 11.5 | 19.0 | +7.5 |

## Kicker: what it got wrong

Rank correlation 0.230 against a Vegas-only 0.123 -- clearly better than ranking on the Vegas number alone. The five recommended units averaged 9.2 points against a slate average of 8.4, and 60% of them finished startable (Vegas-only: 60%).

**Biggest overshoots** (projected high, scored low):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| PIT | CAR | 7.2 | -1.0 | -8.2 |
| NE | NYJ | 7.4 | 0.0 | -7.4 |
| DET | NYG | 9.0 | 4.0 | -5.0 |
| CAR | PIT | 8.0 | 3.5 | -4.5 |
| CHI | GB | 7.4 | 3.0 | -4.4 |

**Biggest undershoots** (projected low, scored high):

| Unit | Opp | Projected | Actual | Miss |
|---|---|---|---|---|
| JAX | DAL | 8.7 | 18.0 | +9.3 |
| TB | ATL | 8.7 | 16.0 | +7.3 |
| ARI | NO | 7.9 | 15.0 | +7.1 |
| BAL | CLE | 7.8 | 14.0 | +6.2 |
| ATL | TB | 7.6 | 13.0 | +5.4 |

## Factor ledger: which weights moved and why

Each factor's correlation with actual fantasy points, over the full historical window, the current season to date, and the trailing four weeks. The model weight is derived from a shrinkage blend of the historical and current-season numbers -- the historical prior's pull decays automatically as the season's sample grows.

### D/ST

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Opponent implied total | -0.322 | -0.360 | -0.351 | -0.347 | -1.239 | +0.005 |
| Point spread | 0.278 | 0.283 | 0.329 | 0.281 | 1.082 | +0.020 |
| Opp points per drive | -0.221 | -0.227 | -0.169 | -0.225 | 0.109 | -0.002 |
| Opp sack rate allowed (O-line) | 0.204 | 0.192 | 0.132 | 0.196 | 0.156 | +0.000 |
| Sack opportunity (def x O-line x volume) | 0.199 | 0.164 | 0.163 | 0.176 | 0.087 | +0.003 |
| Opp pressure rate allowed | 0.186 | 0.060 | 0.064 | 0.103 | 0.151 | +0.007 |
| Game total | -0.163 | -0.223 | -0.157 | -0.203 | -0.615 | +0.036 |
| Takeaway opportunity | 0.120 | 0.105 | 0.088 | 0.110 | 0.068 | -0.003 |
| Opp INT rate | 0.109 | 0.088 | 0.090 | 0.095 | 0.056 | -0.002 |
| Defense points allowed per drive | -0.108 | -0.142 | -0.171 | -0.130 | -0.019 | -0.003 |
| Opp turnover-worthy play rate | 0.096 | 0.118 | 0.086 | 0.110 | -0.001 | +0.010 |
| Opp drives per game | 0.093 | 0.103 | -0.006 | 0.099 | 0.133 | +0.003 |

**Biggest divergences from the historical prior:**

- **Opp pressure rate allowed** is running weaker this season (0.060 vs 0.186 historically). Blended to 0.103, so its weight multiplier is 1.11x.
- **Opp pressure-to-sack rate** is running stronger this season (0.199 vs 0.077 historically). Blended to 0.157, so its weight multiplier is 2.33x.
- **Opp fumble-lost rate** is running stronger this season (0.111 vs 0.000 historically). Blended to 0.073, so its weight multiplier is 0.60x.

### Kicker

| Factor | Historical r | Season r | Last 4wk r | Blended r | Weight | Moved |
|---|---|---|---|---|---|---|
| Point spread | 0.128 | 0.082 | 0.165 | 0.098 | 0.362 | +0.004 |
| Team implied total | 0.117 | 0.076 | 0.085 | 0.090 | 0.237 | +0.005 |
| Implied total x FG rate | 0.105 | 0.030 | 0.038 | 0.056 | -0.007 | -0.001 |
| Implied total x red-zone stall | 0.101 | 0.062 | 0.130 | 0.075 | 0.001 | +0.000 |
| Wind (mph) | -0.099 | -0.021 | -0.075 | -0.048 | -0.352 | -0.004 |
| Dome / indoors | 0.095 | -0.002 | 0.047 | 0.032 | 0.054 | +0.013 |
| Opponent implied total | -0.094 | -0.051 | -0.164 | -0.066 | 0.001 | +0.000 |
| Wind x 50+ attempt share | -0.083 | -0.015 | -0.121 | -0.038 | 0.010 | +0.002 |
| Kicker 50+ attempt share | 0.054 | 0.035 | -0.125 | 0.042 | 0.058 | -0.005 |
| Home field | 0.046 | -0.025 | 0.095 | -0.000 | -0.026 | -0.011 |
| TDs per drive | 0.037 | 0.016 | -0.003 | 0.023 | -0.007 | -0.000 |
| Red-zone trips per drive | 0.035 | 0.001 | 0.037 | 0.013 | -0.007 | -0.000 |

**Biggest divergences from the historical prior:**

- **Dome / indoors** is running weaker this season (-0.002 vs 0.095 historically). Blended to 0.032, so its weight multiplier is 0.66x.
- **FG attempts per drive** is running weaker this season (-0.076 vs 0.020 historically). Blended to -0.043, so its weight multiplier is 0.79x.
- **Wind (mph)** is running stronger this season (-0.021 vs -0.099 historically). Blended to -0.048, so its weight multiplier is 0.96x.

## Per-team in-season adjustments

Season-to-date form blended against each team's own multi-season prior. A team only earns a large adjustment once it has the games to back it up.

**Big Play Points**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 10.49 | 6.20 | 7.69 | -2.80 | 15 |
| MIA | 9.00 | 5.80 | 6.91 | -2.09 | 15 |
| PHI | 9.45 | 6.43 | 7.48 | -1.97 | 15 |
| LA | 9.03 | 6.43 | 7.34 | -1.69 | 15 |
| BUF | 9.41 | 6.93 | 7.79 | -1.62 | 15 |

**Points Allowed**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DAL | 23.57 | 29.80 | 27.63 | +4.06 | 15 |
| JAX | 23.10 | 17.13 | 19.21 | -3.89 | 15 |
| MIN | 22.28 | 16.33 | 18.40 | -3.88 | 15 |
| ARI | 25.24 | 30.93 | 28.95 | +3.71 | 15 |
| NO | 21.04 | 26.47 | 24.58 | +3.54 | 15 |

**Sack Rate**

| Team | Prior | Season | Posterior | Move | Games |
|---|---|---|---|---|---|
| DET | 2.29 | 3.60 | 3.15 | +0.85 | 15 |
| MIA | 2.59 | 1.67 | 1.99 | -0.60 | 15 |
| LA | 2.63 | 1.80 | 2.09 | -0.54 | 15 |
| MIN | 2.70 | 3.47 | 3.20 | +0.50 | 15 |
| CHI | 2.06 | 2.80 | 2.54 | +0.48 | 15 |

## Season-to-date calibration

| Position | Weeks | MAE | Rank corr | Top-5 hit rate |
|---|---|---|---|---|
| DST | 16 | 5.30 | 0.360 | 61% |
| K | 16 | 3.71 | 0.075 | 45% |

