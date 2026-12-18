"""Crypto sentiment components."""
from __future__ import annotations

import time

import pandas as pd

from ..common import Component, build, from_series, http_get, http_post, pct_score
from . import prices


@build("fng", "加密恐惧贪婪指数", "Crypto Fear & Greed",
       "alternative.me 发布的加密货币恐惧贪婪指数（本身就是 0–100 分，直接采用）。",
       "Crypto Fear & Greed Index from alternative.me (already 0–100, used as is).",
       value_fmt="{:.0f}")
def fng(c: Component) -> Component:
    r = http_get("https://api.alternative.me/fng/", params={"limit": 1200, "format": "json"})
    data = r.json().get("data") or []
    if not data:
        raise RuntimeError("no fng data")
    s = pd.Series({pd.to_datetime(int(d["timestamp"]), unit="s").normalize(): float(d["value"]) for d in data})
    s = s.sort_index()
    return from_series(c, s, s)


@build("momentum", "比特币动量", "Bitcoin momentum",
       "比特币相对 125 日均线的偏离。高于均线越多越贪婪。",
       "Bitcoin distance from its 125-day moving average. Further above = greedier.",
       value_fmt="{:+.1f}%")
def momentum(c: Component) -> Component:
    s = prices.series("BTC-USD")
    raw = (s / s.rolling(125).mean() - 1) * 100
    return from_series(c, raw, pct_score(raw))


# Set by build.py: persisted hourly funding cache {coin: {ms(str): rate}}
FUNDING_CACHE: dict = {}
FUNDING_DAYS = 400


def _funding_history(coin: str) -> pd.Series:
    """Hourly funding rates from Hyperliquid (500 rows per call), cached between runs
    so each hourly run only fetches the newest rows."""
    cache = FUNDING_CACHE.setdefault(coin, {})
    floor = int((time.time() - FUNDING_DAYS * 86400) * 1000)
    start = max([int(k) for k in cache] + [floor]) + 1
    rows: list = []
    while True:
        try:
            batch = http_post("https://api.hyperliquid.xyz/info",
                              json={"type": "fundingHistory", "coin": coin, "startTime": start}).json()
        except Exception:  # noqa: BLE001 - keep what we have; resume next run
            if not rows and not cache:
                raise
            break
        if not batch:
            break
        rows += batch
        last = batch[-1]["time"]
        if len(batch) < 500 or last <= start:
            break
        start = last + 1
        time.sleep(1.0)
    for r in rows:
        cache[str(r["time"])] = float(r["fundingRate"])
    for k in [k for k in cache if int(k) < floor]:
        del cache[k]
    if not cache:
        raise RuntimeError("no funding data")
    s = pd.Series({pd.to_datetime(int(k), unit="ms"): v for k, v in cache.items()})
    return s.sort_index()


@build("funding", "永续合约资金费率", "Perp funding rate",
       "BTC 与 ETH 永续合约 7 日平均资金费率（年化，来自 Hyperliquid）。多头越愿意付费越贪婪。",
       "7-day average BTC & ETH perpetual funding, annualised (Hyperliquid). Longs paying more = greed.",
       value_fmt="{:+.1f}%")
def funding(c: Component) -> Component:
    parts = [_funding_history(coin) for coin in ("BTC", "ETH")]
    hourly = pd.concat(parts, axis=1).mean(axis=1)
    daily = hourly.resample("1D").mean() * 24 * 365 * 100  # annualised %
    raw = daily.rolling(7, min_periods=3).mean().dropna()
    return from_series(c, raw, pct_score(raw, min_periods=60))


@build("dvol", "比特币隐含波动率", "Bitcoin implied vol (DVOL)",
       "Deribit 比特币波动率指数 DVOL。越高说明期权市场越紧张。",
       "Deribit Bitcoin Volatility Index (DVOL). Higher = more stress in options.",
       value_fmt="{:.1f}")
def dvol(c: Component) -> Component:
    end = int(time.time() * 1000)
    start = end - 3 * 365 * 86400 * 1000
    rows: list = []
    cursor_end = end
    for _ in range(5):
        r = http_get("https://www.deribit.com/api/v2/public/get_volatility_index_data", params={
            "currency": "BTC", "start_timestamp": start, "end_timestamp": cursor_end, "resolution": "1D"})
        res = r.json().get("result") or {}
        data = res.get("data") or []
        rows += data
        cont = res.get("continuation")
        if not cont or not data:
            break
        cursor_end = int(cont)
    if not rows:
        raise RuntimeError("no dvol data")
    s = pd.Series({pd.to_datetime(int(d[0]), unit="ms").normalize(): float(d[4]) for d in rows}).sort_index()
    s = s[~s.index.duplicated(keep="last")]
    return from_series(c, s, pct_score(s, invert=True))


BUILDERS = [fng, momentum, funding, dvol]
