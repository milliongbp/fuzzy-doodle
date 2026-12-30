# Do the quant-strategies backtests beat holding SPY?

**None beat it reliably.** One, Kelly sizing, earned more, but with borrowing and bigger falls, and its lead comes from 2025.

March 2013 to 29 December 2026, after estimated costs. SPY: 14.1% a year, Sharpe 0.75, worst fall -34%.

| Strategy | Return a year | Volatility | Sharpe | Worst fall |
|---|--:|--:|--:|--:|
| Kelly sizing (up to 2x borrowed) | 15.5% | 23.6% | 0.65 | -42% |
| Variance risk premium (SPY or cash) | 12.2% | 16.5% | 0.67 | -34% |
| AQR currency carry | 3.0% | 7.0% | 0.19 | -18% |
| AQR trend, 12-month | 3.0% | 16.8% | 0.15 | -34% |
| All Weather | 2.5% | 6.1% | 0.13 | -20% |
| Pairs trading | 2.0% | 5.8% | 0.05 | -13% |
| AQR stock momentum | 1.5% | 17.2% | 0.06 | -41% |
| AQR century trend | 1.0% | 11.2% | -0.02 | -27% |
| Stat arb | 0.8% | 2.1% | -0.49 | -8% |
| Small minus large companies (ETFs) | -0.1% | 5.5% | -0.33 | -15% |
| Value minus growth (ETFs) | -0.7% | 5.9% | -0.40 | -28% |
| Turtle trading | -2.1% | 32.6% | 0.04 | -71% |
| AQR betting against beta | -2.8% | 18.1% | -0.17 | -59% |
| WorldQuant alphas (rule added here) | -16.2% | 13.7% | -1.35 | -92% |

Almgren-Chriss is left out: it is a method for splitting up large orders and has no return.

- No strategy showed a statistically reliable return beyond its exposure to SPY (monthly alpha, t-statistic above 2).
- Without any costs or trading delay, Kelly is still the only one above SPY. Turtle was not re-priced this way.
- Results over each script's own period are in `results/all_own.csv`, by year in `results/all_years.csv`.

## Kelly sizing

| | 2008 to 2026 | 2008 to 2024 |
|---|--:|--:|
| Kelly sizing | 13.7% | 11.1% |
| SPY | 11.2% | 11.0% |
| Same five ETFs in equal amounts, 2x borrowed | 14.2% | 14.1% |

It made 70% in 2025, when gold soared. The 95% range for its Sharpe ratio minus SPY's is -0.42 to 0.52, so the
difference can't be told apart from zero. Its five ETFs (SPY, QQQ, TLT, GLD, IEF) were also chosen with hindsight.

## Method

Each strategy's own script sets the weights, at default settings. They are then re-priced with one cost model:
one-day delay, 0.05% per trade, T-bill interest on cash, 0.5% a year on shorts, 1% over T-bills on loans.
Before those changes, daily returns match the author's code (correlation 1.0000) for the 12 re-priced portfolios.

Exceptions:

- **Turtle** keeps the author's engine, because its stops fill during the day. It gets interest on all capital and pays no loan or short fees.
- **WorldQuant** has signals but no trading rule. The rule here averages the daily ranks of all 86 alphas that run, $1 long and $1 short.
  It trades about 458x capital a year, so costs dominate: it made 4.9% a year with no costs or delay.
- **Currency carry** had 20 bad Yahoo prices corrected, and pays no short fee because it stands for currency forwards.
- **Pairs trading** already includes a one-day delay.

## Limits

- The stock strategies use 65 of today's large companies. That skews results, and can hurt as well as help: betting against beta
  shorts stocks such as NVIDIA that we now know did well.
- Costs are estimates, tax is ignored, and ETFs stand in for futures.
- These are the repo's versions, not the firms' own funds. The period was unusually good for US shares.

## Run it

```bash
git clone https://github.com/Carm1ne6/quant-strategies
pip install -r quant-strategies/strategies/requirements.txt
python compare_all.py quant-strategies
python kelly_check.py quant-strategies
```
