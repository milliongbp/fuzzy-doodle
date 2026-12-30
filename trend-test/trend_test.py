"""Test AQR-style time series momentum on ETFs against holding the S&P 500 (SPY).

Rules follow Moskowitz, Ooi, Pedersen (2012) as implemented in Carm1ne6/quant-strategies
(MIT): each month go long what rose over 12 months and short what fell, size each position
to 40% volatility, give each ETF an equal share.

This version adds interest on cash, borrowing costs, a trading delay, sub-periods and a
bootstrap. Research only: nothing here places orders.

    pip install -r requirements.txt
    python trend_test.py
"""
import argparse
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ETFS = ["SPY", "EFA", "EEM", "IWM", "TLT", "IEF", "GLD", "SLV", "USO", "UNG", "DBA",
        "FXE", "FXY", "FXB", "FXA", "FXC"]
RF = "^IRX"  # 13-week Treasury bill yield, percent a year
CACHE = Path(__file__).parent / ".cache"
OUT = Path(__file__).parent / "results"


def load():
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f"prices_{date.today()}.csv"
    if not f.exists():
        import yfinance as yf
        # today's bar may be incomplete, and yfinance's `end` is exclusive
        px = yf.download(ETFS + [RF], start="2006-01-01", end=str(date.today()),
                         auto_adjust=True, progress=False)["Close"]
        missing = [t for t in ETFS + [RF] if t not in px or px[t].dropna().empty]
        if missing:
            raise SystemExit(f"no data for {missing}")
        px.to_csv(f)
    px = pd.read_csv(f, index_col=0, parse_dates=True)
    px = px[px["SPY"].notna()]
    rf = (px.pop(RF).ffill() / 100 / 252).shift(1).fillna(0)
    return px[ETFS], rf


def targets(px, lookback=12, vol_target=0.40, cap=10.0):
    """Month-end target weights, using only prices up to that date."""
    rets = px.pct_change(fill_method=None)
    vol = np.sqrt(rets.ewm(com=60, min_periods=60).var(bias=True) * 261)
    s = pd.Series(px.index, index=px.index)
    ends = pd.DatetimeIndex(s.groupby([px.index.year, px.index.month]).last())
    past = px.reindex(ends - pd.DateOffset(months=lookback), method="pad").values
    w = np.sign(px.loc[ends] / past - 1) * (vol_target / vol.loc[ends]).clip(upper=cap)
    return w.div(w.notna().sum(axis=1).replace(0, np.nan), axis=0).fillna(0)


def simulate(px, rf, tg, start, cost_bps=5, short_fee=0.0, loan_spread=0.0, cash=True, delay=0):
    """Daily net returns. Weights drift between rebalances; trades happen at the close."""
    rets = px.pct_change(fill_method=None).fillna(0)
    pos = rets.index.get_indexer(tg.index)
    book = {p + delay: w for p, w, d in zip(pos, tg.values, tg.index)
            if d >= pd.Timestamp(start) and p + delay < len(rets)}
    R, r = rets.values, rf.values
    w, out, traded, gross = np.zeros(R.shape[1]), np.zeros(len(R)), 0.0, []
    first = min(book)
    for i in range(first, len(R)):
        if i > first:
            day = w @ R[i]
            if cash:
                bal = 1 - w.sum()  # idle cash plus short-sale proceeds, or a loan if negative
                day += bal * r[i] - max(-bal, 0) * loan_spread / 252
                day -= -w[w < 0].sum() * short_fee / 252
            out[i] = day
            w = w * (1 + R[i]) / (1 + day)
        if i in book:
            t = np.abs(book[i] - w).sum()
            out[i] -= t * cost_bps / 1e4
            traded += t
            w = book[i].copy()
        gross.append(np.abs(w).sum())
    s = pd.Series(out, index=rets.index).iloc[first:]
    s.attrs = {"turnover": traded / (len(s) / 252), "gross": float(np.mean(gross))}
    return s


def stats(s, rf):
    eq = (1 + s).cumprod()
    ex = s - rf.reindex(s.index)
    eq0 = pd.concat([pd.Series([1.0]), eq])
    return {"CAGR %": 100 * (eq.iloc[-1] ** (252 / len(s)) - 1),
            "Vol %": 100 * s.std() * 252 ** .5,
            "Sharpe": ex.mean() / s.std() * 252 ** .5,
            "Worst fall %": 100 * (eq0 / eq0.cummax() - 1).min(),
            "10k becomes": 10_000 * eq.iloc[-1]}


def bootstrap(a, b, n=5000, block=63, seed=1):
    """Resample paired quarter-long blocks. a, b: daily excess returns."""
    rng = np.random.default_rng(seed)
    x, T = np.column_stack([a, b]), len(a)
    k = int(np.ceil(T / block))
    d, sa = [], []
    for _ in range(n):
        i = ((rng.integers(0, T, k)[:, None] + np.arange(block)) % T).ravel()[:T]
        sh = x[i].mean(0) / x[i].std(0) * 252 ** .5
        sa.append(sh[0]); d.append(sh[0] - sh[1])
    return np.array(sa), np.array(d)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default="2008-01-01")
    ap.add_argument("--short-fee", type=float, default=0.005, help="yearly fee on shorts")
    ap.add_argument("--loan-spread", type=float, default=0.01, help="yearly margin over T-bills on loans")
    a = ap.parse_args()
    pd.set_option("display.width", 160)
    OUT.mkdir(exist_ok=True)
    px, rf = load()
    tg = targets(px)
    real = dict(short_fee=a.short_fee, loan_spread=a.loan_spread, delay=1)
    hold = pd.DataFrame(0.0, index=tg.index, columns=px.columns); hold["SPY"] = 1.0

    def run(start=a.start, tg=tg, **k):
        return simulate(px, rf, tg, start, **{**real, **k})

    def show(title, rows, name):
        t = pd.DataFrame({k: stats(v, rf) for k, v in rows.items()}).T
        print(f"\n## {title}\n{t.round(2).to_string()}")
        t.round(4).to_csv(OUT / f"{name}.csv")

    print(f"data {px.index[0].date()} to {px.index[-1].date()}")
    print("first price:", {t: str(px[t].first_valid_index().date()) for t in ETFS})
    big = px.pct_change(fill_method=None).abs().max().sort_values(ascending=False).head(4)
    print("largest one-day moves:", big.round(3).to_dict())
    orig = simulate(px, rf, tg, "2009-01-01", cash=False)
    show("Check: the author's setup (no cash interest, no borrowing cost, 2009 on)", {"original": orig}, "original")

    T, B = run(), simulate(px, rf, hold, a.start, delay=1)
    f = rf.reindex(T.index)
    lever = B.std() / T.std()
    show("Main result", {"Trend": T, "SPY hold": B, "Cash (T-bills)": f + 0,
                         "SPY cut to trend's risk": f + (B - f) / lever,
                         "80% SPY + 20% trend": .8 * B + .2 * T}, "main")
    print("trend: average gross exposure %.2fx, turnover %.1fx a year" % (T.attrs["gross"], T.attrs["turnover"]))
    print("monthly correlation with SPY: %.2f" % (1 + T).resample("ME").prod().corr((1 + B).resample("ME").prod()))
    sa, d = bootstrap((T - f).values, (B - f).values)
    print("Sharpe 95%% range, trend: %.2f to %.2f" % tuple(np.percentile(sa, [2.5, 97.5])))
    print("Sharpe gap, trend minus SPY: 95%% range %.2f to %.2f; trend ahead in %.0f%% of resamples"
          % (*np.percentile(d, [2.5, 97.5]), 100 * (d > 0).mean()))

    per = {}
    for s, e in [("2008", "2008"), ("2009", "2014"), ("2015", "2020"), ("2021", str(px.index[-1].year))]:
        per[f"Trend {s}-{e}"], per[f"SPY {s}-{e}"] = T[s:e], B[s:e]
    show("By period", per, "periods")
    show("Look-back sensitivity (12 is the paper's)", {f"{m} months": run(tg=targets(px, m)) for m in (3, 6, 9, 12, 15)}, "lookback")
    show("Cost sensitivity", {
        "no costs at all": run(cost_bps=0, short_fee=0, loan_spread=0),
        "base: 5bp trades": T, "10bp trades": run(cost_bps=10), "20bp trades": run(cost_bps=20),
        "no one-day delay": run(delay=0), "start 2009": run(start="2009-01-01")}, "costs")
    y = pd.DataFrame({"Trend %": T, "SPY %": B}).groupby(lambda x: x.year).apply(lambda x: ((1 + x).prod() - 1) * 100)
    print("\n## Calendar years\n" + y.round(1).to_string())
    y.round(2).to_csv(OUT / "years.csv")


if __name__ == "__main__":
    main()
