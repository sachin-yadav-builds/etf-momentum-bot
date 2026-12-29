"""Daily price data from Yahoo Finance, cached as CSV files in data/."""
from pathlib import Path

import pandas as pd
import yfinance as yf

CACHE = Path(__file__).parent / "data"


def drop_spikes(df, limit=0.4):
    """Yahoo's NSE history has bad bars that jump ~10x and snap back a few days
    later (e.g. BeES ETFs on 19-23 Dec 2019). Drop bars far from the local median."""
    bad = pd.Series(False, index=df.index)
    for col in ("Open", "Close"):
        med = df[col].rolling(9, center=True, min_periods=1).median()
        bad |= (df[col] / med - 1).abs() > limit
    return df[~bad]


def load(tickers, start="2005-01-01", refresh=False):
    """Return (opens, closes) DataFrames, one column per ticker."""
    CACHE.mkdir(exist_ok=True)
    opens, closes = {}, {}
    for t in tickers:
        path = CACHE / f"{t}.csv"
        if refresh or not path.exists():
            df = yf.download(t, start=start, auto_adjust=True, progress=False)
            if df.empty:
                print(f"  no data for {t}, skipped")
                continue
            df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
            df[["Open", "Close"]].to_csv(path)
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        df = df[(df["Open"] > 0) & (df["Close"] > 0)]
        df = drop_spikes(df)
        opens[t], closes[t] = df["Open"], df["Close"]
    return pd.DataFrame(opens).sort_index(), pd.DataFrame(closes).sort_index()
