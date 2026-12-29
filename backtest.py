"""Backtest the strategies on real NSE history with costs.

    python backtest.py               all strategies, full history
    python backtest.py --refresh     re-download prices first
"""
import argparse
import sys

import pandas as pd

from config import BENCHMARK, START_CAPITAL
from data import load
from engine import Account
from strategies import STRATEGIES

# Rules were written before looking at results. 2020 onward is the untouched test.
SPLIT = "2020-01-01"


def run(strategy, opens, closes, capital=START_CAPITAL):
    strategy.prepare(closes)
    acct = Account(capital)
    curve, pending = [], None
    dates = closes.index
    for i, date in enumerate(dates):
        if i:
            acct.accrue_interest((date - dates[i - 1]).days)
        if pending is not None:
            acct.rebalance(pending, opens.iloc[i], i, date, strategy.slots)
            pending = None
        px = closes.iloc[i].fillna(opens.iloc[i])
        curve.append(acct.equity(px))
        pending = strategy.targets(i, acct.held())
    return pd.Series(curve, index=dates), acct


def stats(curve):
    years = (curve.index[-1] - curve.index[0]).days / 365.25
    cagr = (curve.iloc[-1] / curve.iloc[0]) ** (1 / years) - 1
    max_dd = (curve / curve.cummax() - 1).min()
    two_month = curve.pct_change(42).dropna()
    return dict(
        final=curve.iloc[-1], cagr=cagr, max_dd=max_dd,
        m2_median=two_month.median(), m2_worst=two_month.min(), m2_best=two_month.max(),
        hit_5x=(two_month >= 4).mean(),
    )


def show(label, s, trades=None, costs=None):
    extra = f"  trades {trades:4d}  costs ₹{costs:,.0f}" if trades is not None else ""
    print(f"  {label:<26} ₹{START_CAPITAL:,.0f} -> ₹{s['final']:>9,.0f}  "
          f"CAGR {s['cagr']:6.1%}  worst fall {s['max_dd']:6.1%}{extra}")
    print(f"  {'':<26} any 2 months: median {s['m2_median']:+.1%}, "
          f"worst {s['m2_worst']:+.1%}, best {s['m2_best']:+.1%}, "
          f"reached 5x: {s['hit_5x']:.0%}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    for key, make in STRATEGIES.items():
        strat = make()
        tickers = sorted(set(strat.tickers) | {BENCHMARK})
        opens, closes = load(tickers, refresh=args.refresh)
        closes = closes.dropna(subset=[BENCHMARK])
        opens = opens.reindex(closes.index)
        print(f"\n== {strat.name} ({key}) ==")
        for label, sl in [("in-sample  (to 2019)", slice(None, SPLIT)),
                          ("out-of-sample (2020+)", slice(SPLIT, None))]:
            o, c = opens.loc[sl], closes.loc[sl]
            curve, acct = run(make(), o[strat.tickers], c[strat.tickers])
            curve = curve[c[strat.tickers].notna().any(axis=1).idxmax():]
            curve = curve / curve.iloc[0] * START_CAPITAL
            show(label, stats(curve), len(acct.trades), acct.costs_paid)
            bench = c[BENCHMARK].loc[curve.index[0]:]
            show("  Nifty buy & hold", stats(bench / bench.iloc[0] * START_CAPITAL))


if __name__ == "__main__":
    main()
