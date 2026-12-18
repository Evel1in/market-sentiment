"""China A-share sentiment components (data: Sina / Eastmoney public endpoints)."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from ..common import Component, build, from_series, http_get, linear_score, pct_score

log = logging.getLogger("sentiment")

CN_TZ = timezone(timedelta(hours=8))
UT = "7eea3edcaed734bea9cbfc24409ed989"

# Set by build.py before the builders run: dict date(YYYY-MM-DD) -> daily snapshot
SNAP: dict = {}


SINA = {"1.000300": "sh000300", "1.000001": "sh000001", "0.399001": "sz399001"}


def _kline_sina(secid: str, n: int) -> pd.DataFrame:
    r = http_get("https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData",
                 params={"symbol": SINA[secid], "scale": 240, "ma": "no", "datalen": n})
    rows = r.json() or []
    if not rows:
        raise RuntimeError(f"no sina kline for {secid}")
    df = pd.DataFrame(rows).rename(columns={"day": "date"})
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")[["close", "volume"]].apply(pd.to_numeric, errors="coerce")


def _kline_em(secid: str, n: int) -> pd.DataFrame:
    beg = (pd.Timestamp.today() - pd.Timedelta(days=int(n * 1.5) + 10)).strftime("%Y%m%d")
    r = http_get("https://push2his.eastmoney.com/api/qt/stock/kline/get", retries=2, params={
        "secid": secid, "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56", "klt": "101", "fqt": "0",
        "beg": beg, "end": "20500101", "ut": UT,
    })
    rows = (r.json().get("data") or {}).get("klines") or []
    if not rows:
        raise RuntimeError(f"no eastmoney kline for {secid}")
    df = pd.DataFrame([x.split(",")[:6] for x in rows],
                      columns=["date", "open", "close", "high", "low", "volume"])
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date")[["close", "volume"]].apply(pd.to_numeric, errors="coerce")
    df["volume"] *= 100  # eastmoney reports lots (手); sina reports shares
    return df


_cache: dict = {}
# Set by build.py: persisted daily bars {secid: {date: [close, volume]}}. Quote servers
# sometimes refuse cloud IPs, so if every source fails we fall back to this cache.
KLINE_CACHE: dict = {}


def kline(secid: str) -> pd.DataFrame:
    if secid in _cache:
        if isinstance(_cache[secid], Exception):
            raise _cache[secid]
        return _cache[secid]
    stored = KLINE_CACHE.setdefault(secid, {})
    n = 30 if len(stored) > 200 else 1100
    fresh, errors = None, []
    for fetch in (_kline_sina, _kline_em):
        try:
            fresh = fetch(secid, n)
            break
        except Exception as e:  # noqa: BLE001
            errors.append(f"{fetch.__name__}: {e}")
    if fresh is not None:
        for d, row in fresh.iterrows():
            stored[d.strftime("%Y-%m-%d")] = [float(row["close"]), float(row["volume"])]
    elif not stored:
        _cache[secid] = RuntimeError("; ".join(errors)[:300])
        raise _cache[secid]
    else:
        log.warning("kline %s: all sources failed, using cache (%s)", secid, errors)
    for k in sorted(stored)[:-1100]:
        del stored[k]
    df = pd.DataFrame.from_dict(stored, orient="index", columns=["close", "volume"])
    df.index = pd.to_datetime(df.index)
    _cache[secid] = df.sort_index()
    return _cache[secid]


def market_open_now() -> bool:
    now = datetime.now(CN_TZ)
    if now.weekday() >= 5:
        return False
    hm = now.hour * 100 + now.minute
    return 915 <= hm <= 1505


def last_trade_date() -> str:
    try:
        return kline("1.000300").index[-1].strftime("%Y%m%d")
    except Exception:  # noqa: BLE001
        d = datetime.now(CN_TZ)
        while d.weekday() >= 5:
            d -= timedelta(days=1)
        return d.strftime("%Y%m%d")


@build("momentum", "市场动量", "Market momentum",
       "沪深300 相对 125 日均线的偏离。高于均线越多越贪婪。",
       "CSI 300 distance from its 125-day moving average. Further above = greedier.",
       value_fmt="{:+.1f}%")
def momentum(c: Component) -> Component:
    s = kline("1.000300")["close"]
    raw = (s / s.rolling(125).mean() - 1) * 100
    return from_series(c, raw, pct_score(raw))


@build("turnover", "成交活跃度", "Turnover",
       "沪深两市 5 日平均成交量 ÷ 120 日平均。放量越多越贪婪（不含盘中未完成的当日）。",
       "Shanghai+Shenzhen 5-day average volume ÷ 120-day average (completed days only).",
       value_fmt="{:.2f}x")
def turnover(c: Component) -> Component:
    amt = (kline("1.000001")["volume"] + kline("0.399001")["volume"]).dropna()
    if market_open_now() and amt.index[-1].date() == datetime.now(CN_TZ).date():
        amt = amt.iloc[:-1]
    raw = (amt.rolling(5).mean() / amt.rolling(120).mean()).dropna()
    return from_series(c, raw, pct_score(raw))


@build("volatility", "波动率", "Volatility",
       "沪深300 20 日已实现波动率（年化）。越高越恐慌。",
       "CSI 300 20-day realised volatility (annualised). Higher = more fear.",
       value_fmt="{:.1f}%")
def volatility(c: Component) -> Component:
    s = kline("1.000300")["close"]
    raw = (np.log(s).diff().rolling(20).std() * np.sqrt(252) * 100).dropna()
    return from_series(c, raw, pct_score(raw, invert=True))


@build("margin", "融资余额变化", "Margin debt change",
       "两融市场融资余额 20 个交易日变化率。杠杆资金加仓越快越贪婪。",
       "20-trading-day change in margin financing balance. Faster leveraging = greed.",
       value_fmt="{:+.1f}%")
def margin(c: Component) -> Component:
    rows = []
    for page in (1, 2, 3):
        r = http_get("https://datacenter-web.eastmoney.com/api/data/v1/get", params={
            "reportName": "RPTA_WEB_MARGIN_DAILYTRADE", "columns": "STATISTICS_DATE,FIN_BALANCE",
            "pageNumber": page, "pageSize": 500, "sortColumns": "STATISTICS_DATE", "sortTypes": -1,
        })
        data = (r.json().get("result") or {}).get("data") or []
        rows += data
        if len(data) < 500:
            break
    if not rows:
        raise RuntimeError("no margin data")
    df = pd.DataFrame(rows)
    s = pd.Series(pd.to_numeric(df["FIN_BALANCE"], errors="coerce").values,
                  index=pd.to_datetime(df["STATISTICS_DATE"])).sort_index().dropna()
    s = s[~s.index.duplicated()]
    raw = (s.pct_change(20) * 100).dropna()
    c.extra = {"balance_cny_100m": round(float(s.iloc[-1]), 0)}  # FIN_BALANCE is in 亿元
    return from_series(c, raw, pct_score(raw))


# ---------- snapshot-style components (no long history available) ----------

def _pool(kind: str, date: str) -> list:
    url = {"zt": "getTopicZTPool", "dt": "getTopicDTPool", "zb": "getTopicZBPool"}[kind]
    sort = {"zt": "fbt:asc", "dt": "fund:asc", "zb": "fbt:asc"}[kind]
    r = http_get(f"https://push2ex.eastmoney.com/{url}", params={
        "ut": UT, "dpt": "wz.ztzt", "Pageindex": 0, "pagesize": 10000, "sort": sort, "date": date})
    data = r.json().get("data") or {}
    return data.get("pool") or []


def _limit_stats(date: str) -> dict:
    zt = _pool("zt", date)
    dt = _pool("dt", date)
    zb = _pool("zb", date)
    max_lb = max([int(x.get("lbc", 1) or 1) for x in zt], default=0)
    return {"zt": len(zt), "dt": len(dt), "zb": len(zb), "max_lb": max_lb}


def _adv_decline() -> dict:
    r = http_get("https://push2.eastmoney.com/api/qt/ulist.np/get", retries=2, params={
        "fltt": 2, "secids": "1.000001,0.399001", "fields": "f12,f104,f105,f106", "ut": UT})
    diff = (r.json().get("data") or {}).get("diff") or []
    if not diff:
        raise RuntimeError("no breadth data")
    up = sum(int(d.get("f104") or 0) for d in diff)
    down = sum(int(d.get("f105") or 0) for d in diff)
    flat = sum(int(d.get("f106") or 0) for d in diff)
    return {"up": up, "down": down, "flat": flat}


def refresh_snapshots() -> None:
    """Update today's (last trading day's) snapshot and backfill recent limit-pool days."""
    td = last_trade_date()
    key = f"{td[:4]}-{td[4:6]}-{td[6:]}"
    entry = SNAP.get(key, {})
    try:
        entry.update(_limit_stats(td))
    except Exception as e:  # noqa: BLE001
        log.warning("limit pools failed: %s", e)
    try:
        entry.update(_adv_decline())
    except Exception as e:  # noqa: BLE001
        log.warning("adv/decline failed: %s", e)
    if entry:
        SNAP[key] = entry
    # Backfill limit-pool stats for recent trading days we have never seen.
    try:
        dates = kline("1.000300").index[-25:-1]
    except Exception:  # noqa: BLE001
        return
    for d in dates:
        k = d.strftime("%Y-%m-%d")
        if k in SNAP and "zt" in SNAP[k]:
            continue
        try:
            SNAP.setdefault(k, {}).update(_limit_stats(d.strftime("%Y%m%d")))
        except Exception as e:  # noqa: BLE001
            log.info("backfill %s failed: %s", k, e)
            break


def _snap_series(field: str) -> pd.Series:
    items = {k: v[field] for k, v in SNAP.items() if field in v and v[field] is not None}
    s = pd.Series(items, dtype=float)
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def _snap_component(c: Component, raw: pd.Series, lo: float, hi: float) -> Component:
    """Percentile against own stored history once there are 20 days; else a fixed range."""
    raw = raw.dropna()
    if raw.empty:
        raise RuntimeError("no snapshot data")
    c.value = float(raw.iloc[-1])
    c.as_of = raw.index[-1].strftime("%Y-%m-%d")
    if len(raw) >= 20:
        sc = pct_score(raw, min_periods=20)
        c.score = float(sc.iloc[-1])
        c.daily = sc
    else:
        c.score = linear_score(c.value, lo, hi)
        c.daily = raw.apply(lambda v: linear_score(v, lo, hi))
    return c


@build("adv_ratio", "上涨家数占比", "Advancers share",
       "沪深两市上涨股票占（上涨+下跌）的比例。普涨越贪婪。",
       "Advancing stocks as a share of advancers + decliners across Shanghai and Shenzhen.",
       value_fmt="{:.0f}%")
def adv_ratio(c: Component) -> Component:
    up, down = _snap_series("up"), _snap_series("down")
    raw = (up / (up + down) * 100).dropna()
    raw = raw[(up + down) > 0]
    if raw.empty:
        raise RuntimeError("no snapshot data")
    c.value = float(raw.iloc[-1])
    c.as_of = raw.index[-1].strftime("%Y-%m-%d")
    c.score = float(raw.iloc[-1])  # already 0-100 and meaningful as-is
    c.daily = raw
    c.extra = {"up": int(up.iloc[-1]), "down": int(down.iloc[-1])}
    return c


@build("limit_ratio", "涨跌停比", "Limit-up vs limit-down",
       "涨停家数 ÷ (涨停 + 跌停)。短线赚钱效应的核心指标。",
       "Limit-up count ÷ (limit-up + limit-down). Core gauge of short-term risk appetite.",
       value_fmt="{:.0f}%")
def limit_ratio(c: Component) -> Component:
    zt, dt = _snap_series("zt"), _snap_series("dt")
    tot = zt + dt
    raw = (zt / tot * 100)[tot > 0].dropna()
    if raw.empty:
        raise RuntimeError("no snapshot data")
    c.value = float(raw.iloc[-1])
    c.as_of = raw.index[-1].strftime("%Y-%m-%d")
    c.score = float(raw.iloc[-1])
    c.daily = raw
    c.extra = {"zt": int(zt.loc[raw.index[-1]]), "dt": int(dt.loc[raw.index[-1]])}
    return c


@build("seal_rate", "封板率", "Limit-up seal rate",
       "涨停 ÷ (涨停 + 炸板)。炸板越少，追涨资金越坚决。",
       "Limit-ups ÷ (limit-ups + failed limit-ups). Fewer failures = more conviction.",
       value_fmt="{:.0f}%")
def seal_rate(c: Component) -> Component:
    zt, zb = _snap_series("zt"), _snap_series("zb")
    tot = zt + zb
    raw = (zt / tot * 100)[tot > 0].dropna()
    c = _snap_component(c, raw, 50, 85)
    c.extra = {"zb": int(zb.loc[raw.index[-1]])}
    return c


@build("max_board", "最高连板", "Highest limit-up streak",
       "当日连续涨停天数最多的股票的连板数。空间高度越高，投机情绪越热。",
       "Longest consecutive limit-up streak in the market. Higher = hotter speculation.",
       value_fmt="{:.0f}")
def max_board(c: Component) -> Component:
    return _snap_component(c, _snap_series("max_lb"), 2, 10)


BUILDERS = [momentum, turnover, volatility, margin, adv_ratio, limit_ratio, seal_rate, max_board]
