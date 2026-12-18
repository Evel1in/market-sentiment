"""Shared helpers: HTTP session, scoring, component container."""
from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
import pandas as pd
import requests

log = logging.getLogger("sentiment")

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA})

# Rolling window for percentile scoring: ~3 years of trading days.
PCT_WINDOW = 756
PCT_MIN_PERIODS = 120


def http_get(url: str, *, params=None, retries: int = 4, timeout: int = 20, **kw) -> requests.Response:
    last = None
    for i in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=timeout, **kw)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            last = e
            if i < retries - 1:
                time.sleep(2.5 * (i + 1))
    raise RuntimeError(f"GET {url} failed: {last}")


def http_post(url: str, *, json=None, retries: int = 3, timeout: int = 20) -> requests.Response:
    last = None
    for i in range(retries):
        try:
            r = SESSION.post(url, json=json, timeout=timeout)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"POST {url} failed: {last}")


def pct_score(series: pd.Series, invert: bool = False,
              window: int = PCT_WINDOW, min_periods: int = PCT_MIN_PERIODS) -> pd.Series:
    """Percentile rank (0-100) of each value within its trailing window.

    Ties count half, so a flat series scores 50. With invert=True a high raw value
    means fear (e.g. VIX), so the score is flipped.
    """
    s = series.dropna().astype(float)

    def _rank(x: np.ndarray) -> float:
        cur = x[-1]
        hist = x
        less = (hist < cur).sum()
        eq = (hist == cur).sum()
        return (less + 0.5 * eq) / len(hist) * 100.0

    out = s.rolling(window, min_periods=min(min_periods, max(len(s) // 2, 2))).apply(_rank, raw=True)
    if invert:
        out = 100.0 - out
    return out.clip(0, 100)


def clamp_score(x: float) -> float:
    return float(max(0.0, min(100.0, x)))


def linear_score(value: float, lo: float, hi: float, invert: bool = False) -> float:
    """Map value linearly so lo->0 and hi->100 (fallback when history is short)."""
    if hi == lo:
        return 50.0
    s = (value - lo) / (hi - lo) * 100.0
    if invert:
        s = 100.0 - s
    return clamp_score(s)


LABELS = [
    (25, "extreme_fear"),
    (45, "fear"),
    (55, "neutral"),
    (75, "greed"),
    (101, "extreme_greed"),
]


def label_for(score: Optional[float]) -> Optional[str]:
    if score is None or (isinstance(score, float) and math.isnan(score)):
        return None
    for upper, name in LABELS:
        if score < upper:
            return name
    return "extreme_greed"


@dataclass
class Component:
    """One sentiment input for a market.

    `daily` is the per-day score history (0-100), used to backfill the composite.
    `score` is the current score; `value` is the current raw reading shown to users.
    """
    key: str
    name_zh: str
    name_en: str
    desc_zh: str
    desc_en: str
    score: Optional[float] = None
    value: Optional[float] = None
    value_fmt: str = "{:.2f}"
    as_of: Optional[str] = None
    daily: Optional[pd.Series] = None
    weight: float = 1.0
    error: Optional[str] = None
    extra: dict = field(default_factory=dict)

    def to_json(self) -> dict:
        ok = self.score is not None and not (isinstance(self.score, float) and math.isnan(self.score))
        return {
            "key": self.key,
            "name": {"zh": self.name_zh, "en": self.name_en},
            "desc": {"zh": self.desc_zh, "en": self.desc_en},
            "score": round(self.score, 1) if ok else None,
            "label": label_for(self.score) if ok else None,
            "value": None if self.value is None or (isinstance(self.value, float) and math.isnan(self.value))
            else self.value_fmt.format(self.value),
            "as_of": self.as_of,
            "weight": self.weight,
            "error": self.error,
            **({"extra": self.extra} if self.extra else {}),
        }


def build(key: str, name_zh: str, name_en: str, desc_zh: str, desc_en: str,
          value_fmt: str = "{:.2f}", weight: float = 1.0):
    """Decorator: turn `fn(c) -> Component` into a no-arg builder that never raises.

    A failed component keeps its names and carries the error, so the page can show
    "unavailable" instead of the whole market disappearing.
    """
    def deco(fn: Callable[[Component], Component]) -> Callable[[], Component]:
        def run() -> Component:
            c = Component(key, name_zh, name_en, desc_zh, desc_en, value_fmt=value_fmt, weight=weight)
            try:
                return fn(c)
            except Exception as e:  # noqa: BLE001
                log.warning("component %s failed: %s", key, e)
                c.error = str(e)[:300]
                c.score = None
                return c
        run.__name__ = key
        return run
    return deco


def run_all(builders) -> list[Component]:
    return [b() for b in builders]


def from_series(c: Component, raw: pd.Series, scores: pd.Series) -> Component:
    """Fill a component's current value/score/as_of from its raw and score series."""
    raw = raw.dropna()
    scores = scores.dropna()
    if raw.empty or scores.empty:
        raise RuntimeError("no data")
    c.value = float(raw.iloc[-1])
    c.score = float(scores.iloc[-1])
    c.as_of = pd.Timestamp(raw.index[-1]).strftime("%Y-%m-%d")
    c.daily = scores
    return c
