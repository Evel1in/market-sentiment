"""Run every market's components, combine them into 0-100 scores, write site JSON.

Usage:  python -m pipeline.build --state state --out site/data [--no-news]
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import os
from datetime import datetime, timezone

import pandas as pd

from .common import Component, label_for
from .sources import cn, crypto, gold, news, us

log = logging.getLogger("sentiment")

MARKETS = [
    # key, zh, en, builders, calendar ("B" business days or "D" every day)
    ("us", "美股", "US stocks", us.BUILDERS, "B"),
    ("cn", "A股", "China A-shares", cn.BUILDERS, "B"),
    ("crypto", "加密货币", "Crypto", crypto.BUILDERS, "D"),
    ("gold", "黄金", "Gold", gold.BUILDERS, "B"),
]

DAILY_KEEP = 400      # days of daily history in the output
HOURLY_KEEP_DAYS = 14  # days of hourly snapshots
NEWS_SHOWN = 20


def _num(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 1)


def composite(comps: list[Component]) -> float | None:
    ok = [c for c in comps if c.score is not None and not math.isnan(c.score)]
    if not ok:
        return None
    w = sum(c.weight for c in ok)
    return sum(c.score * c.weight for c in ok) / w


def backfill_daily(comps: list[Component], freq: str) -> pd.Series:
    """Daily composite from components that have a score history."""
    end = pd.Timestamp.now("UTC").tz_localize(None).normalize()
    idx = pd.date_range(end - pd.Timedelta(days=DAILY_KEEP + 30), end, freq="D")
    cols, weights = {}, {}
    for c in comps:
        if c.daily is None or c.daily.dropna().empty:
            continue
        s = c.daily.dropna()
        s.index = pd.to_datetime(s.index).normalize()
        s = s[~s.index.duplicated(keep="last")]
        cols[c.key] = s.reindex(idx.union(s.index)).ffill(limit=10).reindex(idx)
        weights[c.key] = c.weight
    if not cols:
        return pd.Series(dtype=float)
    df = pd.DataFrame(cols)
    if freq == "B":
        df = df[df.index.day_of_week < 5]
    w = pd.Series(weights)
    avail = df.notna()
    need = max(2, math.ceil(len(cols) / 2))
    num = (df.fillna(0) * w).sum(axis=1)
    den = (avail * w).sum(axis=1)
    out = (num / den).where(avail.sum(axis=1) >= need)
    return out.dropna().iloc[-DAILY_KEEP:]


def load_json(path: str, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def market_date(key: str, comps: list[Component], now: datetime) -> str:
    """The trading date this snapshot belongs to."""
    if key == "crypto":
        return now.strftime("%Y-%m-%d")
    dates = [c.as_of for c in comps if c.as_of and c.key == "momentum"]
    return dates[0] if dates else now.strftime("%Y-%m-%d")


def change_vs(daily: dict[str, float], key_date: str, current: float, days: int) -> float | None:
    target = (pd.Timestamp(key_date) - pd.Timedelta(days=days)).strftime("%Y-%m-%d")
    past = [d for d in daily if d <= target]
    if not past:
        return None
    return round(current - daily[max(past)], 1)


def run(state_dir: str, out_dir: str, with_news: bool = True) -> None:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    now_iso = now.isoformat().replace("+00:00", "Z")
    state_path = os.path.join(state_dir, "state.json")
    state = load_json(state_path, {})
    state.setdefault("markets", {})
    crypto.FUNDING_CACHE.clear()
    crypto.FUNDING_CACHE.update(state.get("funding_cache", {}))
    cn.KLINE_CACHE.clear()
    cn.KLINE_CACHE.update(state.get("cn_kline_v2", {}))
    cn.SNAP.clear()
    cn.SNAP.update(state.get("cn_snap", {}))
    try:
        cn.refresh_snapshots()
    except Exception as e:  # noqa: BLE001
        log.warning("cn snapshots failed: %s", e)
    # keep ~3 years of A-share snapshots
    state["cn_snap"] = dict(sorted(cn.SNAP.items())[-800:])

    latest = {"generated_at": now_iso, "markets": []}
    history = {}

    for key, zh, en, builders, freq in MARKETS:
        log.info("market %s", key)
        comps = [b() for b in builders]
        items: list[dict] = []
        if with_news:
            nc, items = news.news_component(key)
            comps.append(nc)
        score = composite(comps)

        mstate = state["markets"].setdefault(key, {"hourly": [], "daily": {}})
        backfill = backfill_daily(comps, freq)
        mdate = market_date(key, comps, now)
        daily = {d.strftime("%Y-%m-%d"): round(float(v), 1) for d, v in backfill.items()
                 if d.strftime("%Y-%m-%d") <= mdate}
        if score is not None:
            mstate["daily"][mdate] = round(score, 1)
            mstate["hourly"].append([now_iso, round(score, 1)])
        # recorded snapshots (which include news / intraday data) win over backfill
        daily.update(mstate["daily"])
        daily = dict(sorted(daily.items())[-DAILY_KEEP:])
        mstate["daily"] = dict(sorted(mstate["daily"].items())[-DAILY_KEEP:])
        cutoff = (now - pd.Timedelta(days=HOURLY_KEEP_DAYS)).isoformat().replace("+00:00", "Z")
        mstate["hourly"] = [h for h in mstate["hourly"] if h[0] >= cutoff]

        latest["markets"].append({
            "key": key,
            "name": {"zh": zh, "en": en},
            "score": _num(score),
            "label": label_for(score),
            "as_of": mdate,
            "change": {
                "d1": change_vs(daily, mdate, score, 1) if score is not None else None,
                "d7": change_vs(daily, mdate, score, 7) if score is not None else None,
                "d30": change_vs(daily, mdate, score, 30) if score is not None else None,
            },
            "components": [c.to_json() for c in comps],
            "news": [{k: v for k, v in x.items()} for x in items[:NEWS_SHOWN]],
            "news_counts": next((c.extra for c in comps if c.key == "news" and c.extra), None),
        })
        history[key] = {
            "daily": [[d, v] for d, v in daily.items()],
            "hourly": mstate["hourly"],
        }

    state["funding_cache"] = crypto.FUNDING_CACHE
    state["cn_kline_v2"] = cn.KLINE_CACHE
    state["updated_at"] = now_iso
    write_json(state_path, state)
    write_json(os.path.join(out_dir, "latest.json"), latest)
    write_json(os.path.join(out_dir, "history.json"), {"generated_at": now_iso, "markets": history})
    for m in latest["markets"]:
        log.info("%-7s %5s %s", m["key"], m["score"], m["label"])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--state", default="state")
    p.add_argument("--out", default="site/data")
    p.add_argument("--no-news", action="store_true")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run(a.state, a.out, with_news=not a.no_news)


if __name__ == "__main__":
    main()
