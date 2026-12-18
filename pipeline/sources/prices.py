"""Daily price history from Yahoo Finance (via yfinance), downloaded once per run."""
from __future__ import annotations

import logging
from functools import lru_cache

import pandas as pd
import yfinance as yf

log = logging.getLogger("sentiment")

SECTORS = ["XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
TICKERS = ["^GSPC", "^VIX", "^VIX3M", "SPY", "TLT", "HYG", "IEF", "BTC-USD", "GC=F", "^GVZ", *SECTORS]


@lru_cache(maxsize=1)
def closes() -> pd.DataFrame:
    df = yf.download(TICKERS, period="5y", interval="1d", auto_adjust=True,
                     progress=False, threads=True, group_by="column")
    if df is None or df.empty:
        raise RuntimeError("yfinance returned no data")
    close = df["Close"].copy()
    close.index = pd.to_datetime(close.index).tz_localize(None).normalize()
    close = close[~close.index.duplicated(keep="last")].sort_index()
    missing = [t for t in TICKERS if t not in close.columns or close[t].dropna().empty]
    if missing:
        log.warning("yfinance missing tickers: %s", missing)
    return close


def series(ticker: str) -> pd.Series:
    s = closes()[ticker].dropna()
    if s.empty:
        raise RuntimeError(f"no price data for {ticker}")
    return s
