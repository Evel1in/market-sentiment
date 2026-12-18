"""Gold sentiment components."""
from __future__ import annotations

import pandas as pd

from ..common import Component, build, from_series, http_get, pct_score
from . import prices

GOLD_CFTC_CODE = "088691"  # COMEX gold


@build("momentum", "金价动量", "Gold momentum",
       "COMEX 黄金期货相对 125 日均线的偏离。高于均线越多越贪婪。",
       "COMEX gold futures distance from the 125-day moving average. Further above = greedier.",
       value_fmt="{:+.1f}%")
def momentum(c: Component) -> Component:
    s = prices.series("GC=F")
    raw = (s / s.rolling(125).mean() - 1) * 100
    return from_series(c, raw, pct_score(raw))


@build("rsi", "相对强弱 RSI", "Relative strength (RSI)",
       "金价 14 日 RSI（本身是 0–100，直接采用）。70 以上通常视为超买。",
       "14-day RSI of gold (already 0–100, used as is). Above 70 is usually called overbought.",
       value_fmt="{:.0f}")
def rsi(c: Component) -> Component:
    s = prices.series("GC=F")
    d = s.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    raw = (100 - 100 / (1 + gain / loss)).dropna().iloc[14:]
    return from_series(c, raw, raw)


@build("cot", "投机资金净多头", "Speculator net long",
       "CFTC 持仓报告中管理基金在 COMEX 黄金的净多头占总持仓比例（每周更新）。",
       "Managed-money net long in COMEX gold as a share of open interest (CFTC, weekly).",
       value_fmt="{:.1f}%")
def cot(c: Component) -> Component:
    r = http_get("https://publicreporting.cftc.gov/resource/72hh-3qpy.json", params={
        "$where": f"cftc_contract_market_code='{GOLD_CFTC_CODE}'",
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": 400,
        "$select": "report_date_as_yyyy_mm_dd,m_money_positions_long_all,m_money_positions_short_all,open_interest_all",
    })
    rows = r.json()
    if not rows:
        raise RuntimeError("no COT data")
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["report_date_as_yyyy_mm_dd"])
    for k in ("m_money_positions_long_all", "m_money_positions_short_all", "open_interest_all"):
        df[k] = pd.to_numeric(df[k], errors="coerce")
    df = df.set_index("date").sort_index()
    raw = ((df["m_money_positions_long_all"] - df["m_money_positions_short_all"])
           / df["open_interest_all"] * 100).dropna()
    # weekly data: ~156 points per 3 years
    return from_series(c, raw, pct_score(raw, window=156, min_periods=52))


@build("gvz", "黄金波动率 GVZ", "Gold volatility (GVZ)",
       "CBOE 黄金 ETF 波动率指数。越高说明黄金市场越不安。",
       "CBOE Gold ETF Volatility Index. Higher = more anxiety in gold.",
       value_fmt="{:.1f}")
def gvz(c: Component) -> Component:
    raw = prices.series("^GVZ")
    return from_series(c, raw, pct_score(raw, invert=True))


BUILDERS = [momentum, rsi, cot, gvz]
