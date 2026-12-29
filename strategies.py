"""Trading rules. Each strategy looks only at data up to today's close and says
which tickers to hold from tomorrow's open. Returning None means "no change"."""
import pandas as pd

from config import ETFS, STOCKS


def rsi(closes, n):
    delta = closes.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    down = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / down)


class EtfMomentum:
    """Once a month, hold the ETF(s) with the best 6-month return, but only if
    it is above its 200-day average. Otherwise sit in cash. Very few trades."""

    name = "ETF momentum"
    tickers = list(ETFS)

    def __init__(self, top_n=1, lookback=126):
        self.slots = top_n
        self.lookback = lookback

    def prepare(self, closes):
        self.closes = closes
        self.score = closes / closes.shift(self.lookback) - 1
        self.trend_ok = closes > closes.rolling(200, min_periods=200).mean()
        # last trading day of each month = rebalance day. For the newest bar
        # there is no next row yet, so use the next weekday instead.
        dates = closes.index
        nxt = pd.Series(dates, index=dates).shift(-1)
        nxt.iloc[-1] = dates[-1] + pd.offsets.BDay(1)
        self.rebalance = pd.Series(nxt.dt.month.values != dates.month, index=dates)

    def targets(self, i, held):
        if not self.rebalance.iloc[i]:
            return None
        score = self.score.iloc[i][self.trend_ok.iloc[i]].dropna()
        score = score[score > 0].sort_values(ascending=False)
        return set(score.index[: self.slots])


class StockRsi2:
    """Swing trade: buy a large cap in an uptrend (above 200-day average) after a
    sharp 2-3 day dip (RSI-2 below 10). Sell when it bounces above its 5-day
    average, or after 10 trading days, or on an 8% stop-loss."""

    name = "Stock RSI-2 dip buying"
    tickers = STOCKS

    def __init__(self, slots=2, entry_rsi=10, max_days=10, stop=0.08):
        self.slots = slots
        self.entry_rsi = entry_rsi
        self.max_days = max_days
        self.stop = stop

    def prepare(self, closes):
        self.closes = closes
        self.rsi = rsi(closes, 2)
        self.sma5 = closes.rolling(5).mean()
        self.uptrend = closes > closes.rolling(200, min_periods=200).mean()

    def targets(self, i, held):
        c = self.closes.iloc[i]
        keep = set()
        for t, (entry_i, entry_px) in held.items():
            exit_now = (
                c[t] > self.sma5.iloc[i][t]
                or i - entry_i >= self.max_days
                or c[t] < entry_px * (1 - self.stop)
            )
            if not exit_now:
                keep.add(t)
        free = self.slots - len(keep)
        if free > 0:
            r = self.rsi.iloc[i]
            dips = r[(r < self.entry_rsi) & self.uptrend.iloc[i]].drop(list(keep), errors="ignore")
            keep |= set(dips.dropna().sort_values().index[:free])
        return None if keep == set(held) else keep


STRATEGIES = {
    "momentum": lambda: EtfMomentum(top_n=1),
    "momentum2": lambda: EtfMomentum(top_n=2),
    "rsi2": lambda: StockRsi2(),
}
