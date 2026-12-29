"""Checks on the parts that would quietly ruin a backtest: charges, look-ahead
and buying more than the account can afford.

    python -m unittest
"""
import unittest

import numpy as np
import pandas as pd

from backtest import run
from data import drop_spikes
from engine import Account, trade_cost
from strategies import EtfMomentum

DATES = pd.bdate_range("2020-01-01", periods=400)


def prices(seed=1):
    rng = np.random.default_rng(seed)
    steps = rng.normal(0.0005, 0.01, (len(DATES), len(EtfMomentum.tickers)))
    return pd.DataFrame(100 * np.exp(steps.cumsum(axis=0)), index=DATES, columns=EtfMomentum.tickers)


class BotTests(unittest.TestCase):
    def test_selling_includes_the_depository_charge(self):
        self.assertGreaterEqual(trade_cost("NIFTYBEES.NS", "sell", 2000), 20)
        self.assertLess(trade_cost("NIFTYBEES.NS", "buy", 2000), 1)

    def test_signals_do_not_use_future_prices(self):
        full = prices()
        changed = full.copy()
        changed.iloc[300:] *= 5             # rewrite the future
        a, b = EtfMomentum(), EtfMomentum()
        a.prepare(full)
        b.prepare(changed)
        for i in range(300):
            self.assertEqual(a.targets(i, {}), b.targets(i, {}))

    def test_order_is_filled_on_the_day_after_the_signal(self):
        px = prices()
        _, acct = run(EtfMomentum(), px, px)
        strat = EtfMomentum()
        strat.prepare(px)
        first = next(i for i in range(len(px)) if strat.targets(i, {}))
        self.assertEqual(acct.trades[0]["date"], str(DATES[first + 1].date()))

    def test_buying_never_overspends(self):
        px = pd.Series({"NIFTYBEES.NS": 333.33})
        acct = Account(2000)
        acct.rebalance({"NIFTYBEES.NS"}, px, 0, DATES[0], 1)
        self.assertEqual(acct.positions["NIFTYBEES.NS"]["qty"], 5)
        self.assertGreaterEqual(acct.cash, 0)

    def test_bad_price_bar_is_removed(self):
        px = prices().iloc[:30, 0]
        df = pd.DataFrame({"Open": px, "Close": px})
        df.iloc[15] *= 10
        self.assertEqual(len(drop_spikes(df)), 29)


if __name__ == "__main__":
    unittest.main()
