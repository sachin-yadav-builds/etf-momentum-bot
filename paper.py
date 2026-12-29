"""Paper-trade the chosen strategy with virtual money from a start date.

Run once a day after 4 PM IST (market closed):
    python paper.py              update the paper account and print today's report
    python paper.py --reset      start a fresh ₹2,000 paper account from today

It uses exactly the backtest engine, but only bars on/after the start date
count, so the result is a true forward test. Orders are filled at the next
day's open price plus slippage and full charges.
"""
import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from config import BENCHMARK, ETFS, REINVEST_UNTIL, START_CAPITAL
from data import load
from engine import Account
from strategies import STRATEGIES

STRATEGY = "momentum"
DIR = Path(__file__).parent / "paper"
STATE = DIR / "state.json"
JOURNAL = DIR / "journal.csv"


def replay(start):
    strat = STRATEGIES[STRATEGY]()
    tickers = sorted(set(strat.tickers) | {BENCHMARK})
    opens, closes = load(tickers, refresh=True)
    closes = closes.dropna(subset=[BENCHMARK])
    opens = opens.reindex(closes.index)
    o, c = opens[strat.tickers], closes[strat.tickers]
    strat.prepare(c)

    acct, pending, prev = Account(START_CAPITAL), None, None
    dates = c.index
    first = dates.searchsorted(pd.Timestamp(start))
    for i in range(first, len(dates)):
        d = dates[i]
        if prev is not None:
            acct.accrue_interest((d - prev).days)
        if pending is not None:
            acct.rebalance(pending, o.iloc[i], i, d, strat.slots)
            pending = None
        pending = strat.targets(i, acct.held())
        prev = d
    last = dates[-1]
    px = c.iloc[-1].fillna(o.iloc[-1])
    bench = closes[BENCHMARK]
    bench_ret = bench.iloc[-1] / bench.iloc[min(first, len(bench) - 1)] - 1
    return acct, pending, last, px, bench_ret


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()
    DIR.mkdir(exist_ok=True)

    if args.reset or not STATE.exists():
        STATE.write_text(json.dumps({"start": str(date.today()), "strategy": STRATEGY}))
        print(f"New paper account: ₹{START_CAPITAL:,.0f} from {date.today()}")
    start = json.loads(STATE.read_text())["start"]

    acct, pending, last, px, bench_ret = replay(start)
    equity = acct.equity(px)
    ret = equity / START_CAPITAL - 1

    print(f"\nPaper account  (started {start}, data up to {last.date()})")
    print(f"  Value     ₹{equity:,.2f}   ({ret:+.2%})   Nifty same period {bench_ret:+.2%}")
    print(f"  Cash      ₹{acct.cash:,.2f}")
    for t, p in acct.positions.items():
        print(f"  Holding   {p['qty']} x {t} ({ETFS.get(t, '')}) "
              f"bought ₹{p['entry_px']:.2f}, now ₹{px[t]:.2f}")
    print(f"  Charges paid so far ₹{acct.costs_paid:,.2f}, trades {len(acct.trades)}")
    for tr in acct.trades[-5:]:
        print(f"    {tr['date']} {tr['side']:<4} {tr['qty']} x {tr['ticker']} @ ₹{tr['price']}"
              + (f"  P&L ₹{tr['pnl']:+.2f}" if tr["side"] == "SELL" else ""))

    if pending is None:
        action = "No trade tomorrow."
    else:
        sells = [t for t in acct.positions if t not in pending]
        buys = [t for t in sorted(pending) if t not in acct.positions]
        parts = [f"SELL all {t}" for t in sells] + [f"BUY {t} ({ETFS[t]})" for t in buys]
        action = "Tomorrow at open: " + (", ".join(parts) if parts else "keep holdings")
        if not pending:
            action += " -> stay in cash (nothing in an uptrend)"
    print(f"\n  {action}")
    if equity < REINVEST_UNTIL:
        print(f"  Reinvesting everything until ₹{REINVEST_UNTIL:,.0f} or one year.")

    new_file = not JOURNAL.exists()
    with JOURNAL.open("a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["run_date", "data_date", "equity", "return", "nifty_return", "holdings", "next_action"])
        w.writerow([date.today(), last.date(), round(equity, 2), round(ret, 4), round(bench_ret, 4),
                    " ".join(f"{p['qty']}x{t}" for t, p in acct.positions.items()), action])


if __name__ == "__main__":
    main()
