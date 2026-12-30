"""Stress-test the one strategy that out-earned SPY. Run: python kelly_check.py quant-strategies"""
import pandas as pd

import compare_all as c
from trend_test import OUT, bootstrap, simulate, stats


def main():
    q = c.long_history()
    rf0 = (q["^IRX"].ffill() / 100 / 252).shift(1).fillna(0)
    px, books, _ = c.capture("thorp-kelly-sizing")
    w = books[0][1]
    px = px[w.columns]
    rf = rf0.reindex(px.index).ffill().fillna(0)
    m = c.module("thorp-kelly-sizing", "strategy.py")
    r = px.pct_change(fill_method=None)

    def fixed(**d):
        t = pd.DataFrame({k: d.get(k, 0.0) for k in px}, index=w.index)
        return simulate(px, rf, t, w.index[0], **c.REAL)

    def kelly(cols, fraction=.5, window=252):
        t = pd.DataFrame({d: m.kelly_weights(r.loc[:d, cols], rf.loc[:d], fraction, 2.0, window) for d in w.index}).T
        return simulate(px[cols], rf, t, w.index[0], **c.REAL)

    al = list(px)
    rows = {"Kelly, default": simulate(px, rf, w, w.index[0], **c.REAL), "SPY": fixed(SPY=1.0), "SPY, 1.5x borrowed": fixed(SPY=1.5),
            "Same 5 ETFs equally, 1x": fixed(**{k: .2 for k in al}), "Same 5 ETFs equally, 2x": fixed(**{k: .4 for k in al}),
            "QQQ": fixed(QQQ=1.0), "Kelly without gold": kelly([k for k in al if k != "GLD"]),
            "Kelly without QQQ": kelly([k for k in al if k != "QQQ"]), "Kelly on SPY only": kelly(["SPY"]),
            "Kelly, 6-month window": kelly(al, window=126)}
    for a, z in (("2008", "2026"), ("2008", "2024"), ("2013-03", "2026"), ("2013-03", "2024")):
        t = pd.DataFrame({k: stats(v[a:z], rf0) for k, v in rows.items()}).T.astype(float).round(2)
        print(f"\n## {a} to {z}\n{t.to_string()}")
        t.to_csv(OUT / f"kelly_{a}_{z}.csv")
    f = rf.reindex(rows["SPY"].index)
    _, d = bootstrap((rows["Kelly, default"] - f).values, (rows["SPY"] - f).values)
    lo, hi = pd.Series(d).quantile([.025, .975])
    print(f"\nSharpe gap, Kelly minus SPY: 95% range {lo:.2f} to {hi:.2f}")


if __name__ == "__main__":
    main()
