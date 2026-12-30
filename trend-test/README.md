# Does AQR-style trend following beat holding the S&P 500?

**Not in this test.** From February 2008 to 29 December 2026, after estimated costs:

| | Return a year | Volatility | Sharpe | Worst fall | $10,000 became |
|---|--:|--:|--:|--:|--:|
| Trend strategy | 2.0% | 17.6% | 0.12 | -34% | $14,572 |
| Holding SPY | 11.2% | 19.7% | 0.57 | -51% | $74,446 |
| Cash (T-bills) | 1.4% | 0.1% | 0 | 0% | $13,080 |
| 80% SPY + 20% trend | 10.0% | 15.9% | 0.59 | -40% | $60,149 |

- It helped when shares crashed: +14.5% in 2008 (from February) and +26.1% in 2022, against -33.8% and -18.2% for SPY.
- It lagged SPY in 15 of the 19 calendar years.
- The Sharpe ratio's 95% range is -0.30 to 0.54, so the strategy's edge can't be told apart from zero.
- Look-backs of 3, 6, 9, 12 and 15 months all trailed SPY (-1.4% to 3.8% a year). So did a run with no costs (3.8%).

See [COMPARISON.md](COMPARISON.md) for the other strategies in the same repo.

## Rules and assumptions

Each month: long what rose over 12 months, short what fell, each position sized to 40% volatility,
equal shares across 16 ETFs. Rules come from [Moskowitz, Ooi and Pedersen (2012)](https://www.aqr.com/library/journal-articles/time-series-momentum),
as implemented in [Carm1ne6/quant-strategies](https://github.com/Carm1ne6/quant-strategies) (MIT).
With that repo's settings this code gives the same result as its script (2.6% a year, -33.5% worst fall).

Added here: trades one day after the signal, 0.05% per trade, T-bill interest on cash and short-sale
proceeds, a 0.5% yearly fee on shorts and 1% over T-bills on loans. The fee levels are assumptions.

## Limits

- 16 ETFs stand in for the paper's 58 futures. This is not a test of AQR's own funds.
- Positions average 3.2x capital with shorts, which many retail accounts can't hold.
- Prices are from Yahoo Finance, in US dollars. Tax is ignored, as is the cost of rebalancing the 80/20 mix.
- 2008 to 2026 was a strong period for US shares.

## Run it

```bash
pip install -r requirements.txt
python trend_test.py
```

Tables are written to `results/`. Research only: nothing here places orders.
