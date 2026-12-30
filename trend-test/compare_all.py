"""Compare the strategies in Carm1ne6/quant-strategies with holding SPY, on equal terms.

Each strategy's own script decides the weights, with its default settings. This file then
re-prices those weights with one shared cost model (see simulate() in trend_test.py):
one-day delay, 5bp per trade, T-bill interest on cash, 0.5% a year on shorts, 1% over
T-bills on loans. Research only: nothing here places orders.

    git clone https://github.com/Carm1ne6/quant-strategies
    pip install -r quant-strategies/strategies/requirements.txt
    python compare_all.py quant-strategies
"""
import contextlib
import importlib.util
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from trend_test import OUT, load, simulate, stats

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "quant-strategies").resolve() / "strategies"
sys.path.insert(0, str(SRC))
COMMON = "2013-03-01"  # every strategy is live by then
REAL = dict(cost_bps=5, short_fee=0.005, loan_spread=0.01, delay=1)
FREE = dict(cost_bps=0, short_fee=0, loan_spread=0, delay=0)
# folder: labels of the portfolios it builds, in the order it builds them
JOBS = {
    "thorp-kelly-sizing": ["Kelly sizing (up to 2x borrowed)"],
    "bollerslev-variance-risk-premium": ["Variance risk premium (SPY or cash)"],
    "bridgewater-all-weather": ["All Weather"],
    "aqr-tsmom": ["AQR trend, 12-month"],
    "aqr-century-trend": ["AQR century trend"],
    "aqr-momentum-rank": ["AQR stock momentum"],
    "aqr-betting-against-beta": ["AQR betting against beta"],
    "aqr-carry-currency": ["AQR currency carry"],
    "pairs-trading-gatev": ["Pairs trading"],
    "avellaneda-lee-stat-arb": ["Stat arb"],
    "fama-french-factors": ["Small minus large (ETFs)", "Value minus growth (ETFs)"],
    "turtle-trading": ["Turtle trading"],
    "worldquant-101-alphas": ["WorldQuant alphas (my rule)"],
}


class Done(Exception):
    pass


def module(folder, file):
    sys.path.insert(0, str(SRC / folder))
    spec = importlib.util.spec_from_file_location(folder.replace("-", "_"), SRC / folder / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def capture(folder):
    """Run a strategy's own main() and record the weights it hands to the backtester."""
    from _lib import bt, data
    seen, books, shown = [], [], {}
    prices, weekly, daily = data.prices, bt.run_weights, bt.run_daily

    def rec_prices(*a, **k):
        d = prices(*a, **k)
        cut = lambda x: x[x.index < pd.Timestamp.today().normalize()]  # today's bar may be incomplete
        d = {f: cut(x) for f, x in d.items()} if isinstance(d, dict) else cut(d)
        seen.append((d["close"] if isinstance(d, dict) else d).copy())
        return d

    def rec(fn, every_day):
        def f(rets, w, cost_bps=5.0):
            out = fn(rets, w, cost_bps)
            books.append((rets.copy(), w.copy(), every_day, out[0]))
            if len(books) == len(JOBS[folder]):
                raise Done
            return out
        return f

    def rec_show(res, notes=None):
        shown.update(res)
        raise Done

    data.prices, bt.run_weights, bt.run_daily, bt.show = rec_prices, rec(weekly, False), rec(daily, True), rec_show
    sys.argv = [folder]
    with contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(Done):
        module(folder, "strategy.py").main()
    return pd.concat(seen, axis=1).loc[:, lambda x: ~x.columns.duplicated()], books, shown


def worldquant():
    """Equal-weight average of every alpha's daily rank, $1 long and $1 short. This rule is ours."""
    from _lib import data
    from _lib.universes import SECTOR_OF, SP65
    A = module("worldquant-101-alphas", "alphas.py")
    d = data.prices(SP65, "2011-01-01", ohlcv=True)
    d = {k: v[v.index < pd.Timestamp.today().normalize()] for k, v in d.items()}
    cols = d["close"].columns[d["close"].notna().mean() > .9]
    d = {k: v[cols].ffill(limit=3) for k, v in d.items()}
    vwap = (d["high"] + d["low"] + d["close"]) / 3
    tot, n = 0, 0
    for i in sorted(A.FORMULAS):
        with contextlib.suppress(A.Skip):
            r = A.evaluate(i, d, pd.Series({c: SECTOR_OF[c] for c in cols}), vwap).rank(axis=1, pct=True)
            tot, n = tot + r.sub(r.mean(axis=1), axis=0).fillna(0), n + 1
    w = tot.sub(tot.mean(axis=1), axis=0)
    w = w.div(w.clip(lower=0).sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    return d["close"], w[w.index >= "2013-01-01"], n


def drop_bad_ticks(r):
    """Yahoo's exchange rates contain one-day jumps that mostly reverse the next day.

    Where a move over 4% is followed by an opposite move at least half as big, book the
    two-day net move on the second day and nothing on the first.
    """
    r, n = r.copy(), 0
    for c in r:
        v = r[c].to_numpy(copy=True)
        for i in range(len(v) - 1):
            if abs(v[i]) > .04 and v[i] * v[i + 1] < 0 and abs(v[i + 1]) > abs(v[i]) / 2:
                v[i], v[i + 1], n = 0, (1 + v[i]) * (1 + v[i + 1]) - 1, n + 1
        r[c] = v
    return r, n


def on_days(s, days):
    """Restate returns on SPY's trading days, so nothing earned on other days is lost."""
    eq = (1 + s).cumprod()
    out = eq.reindex(eq.index.union(days)).ffill().reindex(days[days >= s.index[0]]).pct_change()
    out = out.fillna(0)
    out.attrs = s.attrs
    return out


def run(folder):
    rf0 = (long_history()["^IRX"].ffill() / 100 / 252).shift(1).fillna(0)
    rfx = lambda ix: rf0.reindex(ix.union(rf0.index)).ffill().reindex(ix).fillna(0)
    rows = []
    if folder == "worldquant-101-alphas":
        px, w, n = worldquant()
        real = simulate(px, rfx(px.index), w, w.index[0], **REAL)
        free = simulate(px, rfx(px.index), w, w.index[0], **FREE)
        return [(JOBS[folder][0], real, free, f"{n} alphas")]
    px, books, shown = capture(folder)
    if folder == "turtle-trading":  # its engine fills stops intraday, so keep its own returns
        r = shown["Systems 1 + 2, half each"]
        s = r[0] + rfx(r[0].index)  # generous: interest on all capital, no loan or short fees
        s.attrs = {"turnover": r[1], "gross": np.nan}
        return [(JOBS[folder][0], s, s, "author's engine")]
    for name, (rets, w, every_day, theirs) in zip(JOBS[folder], books):
        w = w.fillna(0).astype(float)
        w = w.loc[(w != 0).any(axis=1).idxmax():]
        k = dict(REAL)
        synthetic = (1 + rets.fillna(0)).cumprod()
        same = simulate(synthetic, rfx(rets.index), w, w.index[0], cash=False)
        j = pd.concat([same, theirs], axis=1).dropna().iloc[1:]
        check = "daily match %.4f" % j.corr().iloc[0, 1]
        if folder == "pairs-trading-gatev":
            k["delay"] = 0  # its weights are already lagged a day
        if folder == "aqr-carry-currency":
            clean, n = drop_bad_ticks(rets.fillna(0))
            check += f", {n} bad prices removed"
            k["short_fee"], p = 0, (1 + clean).cumprod()  # forwards: interest gap is in the returns
        else:
            p = px[w.columns]
        r = rfx(p.index)
        rows.append((name, on_days(simulate(p, r, w, w.index[0], **k), spy_days()),
                     on_days(simulate(p, r, w, w.index[0], **FREE), spy_days()), check))
    return rows


def line(s, free, spy, rf):
    ix = s.index.intersection(spy.index)
    s, b, f = s[ix], spy[ix], rf[ix]
    a, m = stats(s, rf), stats(b, rf)
    mon = lambda x: (1 + x).resample("ME").prod() - 1
    y, x = mon(s) - mon(f), mon(b) - mon(f)
    X = np.column_stack([np.ones(len(x)), x])
    co = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ co
    se = np.sqrt(e @ e / (len(y) - 2) * np.linalg.inv(X.T @ X)[0, 0])
    return {"from": str(ix[0].date()), "CAGR": a["CAGR %"], "SPY CAGR": m["CAGR %"], "vol": a["Vol %"],
            "Sharpe": a["Sharpe"], "SPY Sharpe": m["Sharpe"], "worst": a["Worst fall %"], "SPY worst": m["Worst fall %"],
            "corr": y.corr(x), "beta": co[1], "alpha %/yr": 1200 * co[0], "alpha t": co[0] / se,
            "no-cost CAGR": stats(free[free.index.isin(ix)], rf)["CAGR %"]}


def long_history():
    f = Path(__file__).parent / ".cache" / f"long_{pd.Timestamp.today().date()}.csv"
    if not f.exists():
        import yfinance as yf
        yf.download(["SPY", "^IRX"], start="2002-01-01", end=str(pd.Timestamp.today().date()),
                    auto_adjust=True, progress=False)["Close"].to_csv(f)
    return pd.read_csv(f, index_col=0, parse_dates=True).dropna(subset=["SPY"])


def spy_days():
    return long_history().index


def main():
    pd.set_option("display.width", 250, "display.max_columns", 30)
    load()  # download once, before the workers start
    q = long_history()
    spy, rf = q["SPY"].pct_change().fillna(0), (q["^IRX"].ffill() / 100 / 252).shift(1).fillna(0)
    with ProcessPoolExecutor(4) as ex:
        res = [r for rows in ex.map(run, JOBS) for r in rows]
    print("Checks:", *(f"  {n}: {c}, turnover {s.attrs['turnover']:.0f}x, gross {s.attrs['gross']:.1f}x, "
                       f"largest day {s.abs().max():.1%}" for n, s, _, c in res), sep="\n")
    own = pd.DataFrame({n: line(s, fr, spy, rf) for n, s, fr, _ in res}).T
    com = pd.DataFrame({n: line(s[COMMON:], fr[COMMON:], spy, rf) for n, s, fr, _ in res}).T
    for title, t, name in (("Common period", com, "all_common"), ("Each script's own period", own, "all_own")):
        t = t.sort_values("Sharpe", ascending=False)
        n = t.columns.drop("from")
        t[n] = t[n].astype(float).round(2)
        print(f"\n## {title}\n{t.to_string()}")
        t.to_csv(OUT / f"{name}.csv")
    pd.DataFrame({n: s for n, s, *_ in res} | {"SPY": spy}).loc["2003":].groupby(lambda d: d.year).apply(
        lambda x: ((1 + x).prod(min_count=1) - 1) * 100).round(1).to_csv(OUT / "all_years.csv")


if __name__ == "__main__":
    main()
