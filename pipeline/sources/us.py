"""US equities sentiment components."""
from __future__ import annotations

import io

import pandas as pd
import requests

import logging

from ..common import Component, build, from_series, http_get, pct_score
from . import prices

log = logging.getLogger("sentiment")


@build("momentum", "市场动量", "Market momentum",
       "标普500 相对 125 日均线的偏离。高于均线越多越贪婪。",
       "S&P 500 distance from its 125-day moving average. Further above = greedier.",
       value_fmt="{:+.1f}%")
def momentum(c: Component) -> Component:
    s = prices.series("^GSPC")
    raw = (s / s.rolling(125).mean() - 1) * 100
    return from_series(c, raw, pct_score(raw))


@build("vix", "VIX 恐慌指数", "VIX volatility",
       "标普500 期权隐含波动率。越高越恐慌。",
       "Implied volatility of S&P 500 options. Higher = more fear.",
       value_fmt="{:.1f}")
def vix(c: Component) -> Component:
    raw = prices.series("^VIX")
    return from_series(c, raw, pct_score(raw, invert=True))


@build("vix_term", "VIX 期限结构", "VIX term structure",
       "VIX ÷ VIX3M。大于 1（倒挂）说明短期恐慌急升。",
       "VIX ÷ VIX3M. Above 1 (inverted) means near-term panic.",
       value_fmt="{:.2f}")
def vix_term(c: Component) -> Component:
    raw = (prices.series("^VIX") / prices.series("^VIX3M")).dropna()
    return from_series(c, raw, pct_score(raw, invert=True))


@build("safe_haven", "避险需求", "Safe-haven demand",
       "股票(SPY) 与长期美债(TLT) 的 20 日收益差。股票跑赢越多越贪婪。",
       "20-day return of stocks (SPY) minus long Treasuries (TLT). Stocks ahead = greed.",
       value_fmt="{:+.1f} pp")
def safe_haven(c: Component) -> Component:
    spy, tlt = prices.series("SPY"), prices.series("TLT")
    raw = ((spy.pct_change(20) - tlt.pct_change(20)) * 100).dropna()
    return from_series(c, raw, pct_score(raw))


@build("junk", "垃圾债利差", "Junk bond spread",
       "美国高收益债期权调整利差 (ICE BofA, 来自 FRED)。利差越大越恐慌。",
       "ICE BofA US High Yield option-adjusted spread (via FRED). Wider = more fear.",
       value_fmt="{:.2f}%")
def junk(c: Component) -> Component:
    try:
        start = (pd.Timestamp.today() - pd.Timedelta(days=365 * 5)).strftime("%Y-%m-%d")
        # FRED stalls requests whose User-Agent is a browser string or an unknown name
        # (they hang until timeout) but answers common HTTP-library agents, so send
        # requests' own default here instead of the session's browser-like one.
        r = http_get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                     params={"id": "BAMLH0A0HYM2", "cosd": start}, timeout=45, retries=3,
                     headers={"User-Agent": requests.utils.default_user_agent()})
        df = pd.read_csv(io.StringIO(r.text))
        df.columns = ["date", "v"]
        raw = pd.to_numeric(df.set_index(pd.to_datetime(df["date"]))["v"], errors="coerce").dropna()
        return from_series(c, raw, pct_score(raw, invert=True))
    except Exception as e:  # noqa: BLE001 - fall back to an ETF proxy
        log.warning("FRED HY spread failed (%s: %s); using HYG/IEF proxy", type(e).__name__, e)
        c.name_zh, c.name_en = "垃圾债需求", "Junk bond demand"
        c.desc_zh = "高收益债(HYG) 与中期美债(IEF) 的 20 日收益差（FRED 不可用时的替代）。"
        c.desc_en = "20-day return of high yield (HYG) minus Treasuries (IEF); used when FRED is down."
        c.value_fmt = "{:+.1f} pp"
        hyg, ief = prices.series("HYG"), prices.series("IEF")
        raw = ((hyg.pct_change(20) - ief.pct_change(20)) * 100).dropna()
        return from_series(c, raw, pct_score(raw))


@build("breadth", "板块广度", "Sector breadth",
       "11 个标普行业 ETF 中站上 50 日均线的比例。上涨越普遍越贪婪。",
       "Share of the 11 S&P sector ETFs above their 50-day average. Broader rally = greed.",
       value_fmt="{:.0f}%")
def breadth(c: Component) -> Component:
    close = prices.closes()
    cols = [t for t in prices.SECTORS if t in close.columns]
    sec = close[cols].dropna(how="all")
    above = (sec > sec.rolling(50).mean()).where(sec.notna())
    raw = (above.sum(axis=1) / above.notna().sum(axis=1) * 100).iloc[50:]
    return from_series(c, raw, pct_score(raw.rolling(5, min_periods=1).mean()))


BUILDERS = [momentum, vix, vix_term, safe_haven, junk, breadth]
