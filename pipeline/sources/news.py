"""Headline collection (Google News RSS) and FinBERT scoring."""
from __future__ import annotations

import calendar
import logging
import re
import time
from functools import lru_cache
from urllib.parse import quote_plus

import feedparser

from ..common import Component, http_get

log = logging.getLogger("sentiment")

MODELS = {
    "en": "ProsusAI/finbert",
    "zh": "yiyanghkust/finbert-tone-chinese",
}

# (language, query) per market. Google News search syntax: when:1d = last day.
QUERIES = {
    "us": ("en", ["stock market when:1d", "Wall Street stocks when:1d", "S&P 500 when:1d"]),
    "cn": ("zh", ["A股 when:1d", "沪指 when:1d", "股市 大盘 when:1d"]),
    "crypto": ("en", ["bitcoin when:1d", "crypto market when:1d"]),
    "gold": ("en", ["gold price when:1d", "gold prices when:1d"]),
}

LOCALE = {
    "en": {"hl": "en-US", "gl": "US", "ceid": "US:en"},
    "zh": {"hl": "zh-CN", "gl": "CN", "ceid": "CN:zh-Hans"},
}

MAX_HEADLINES = 40
MAX_AGE_HOURS = 36


def _clean(title: str) -> tuple[str, str]:
    """Google News titles end with ' - Publisher'. Split it off."""
    m = re.match(r"^(.*)\s+-\s+([^-]{2,60})$", title.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return title.strip(), ""


def fetch_headlines(market: str) -> tuple[str, list[dict]]:
    lang, queries = QUERIES[market]
    loc = LOCALE[lang]
    seen, items = set(), []
    now = time.time()
    for q in queries:
        url = (f"https://news.google.com/rss/search?q={quote_plus(q)}"
               f"&hl={loc['hl']}&gl={loc['gl']}&ceid={loc['ceid']}")
        try:
            feed = feedparser.parse(http_get(url).content)
        except Exception as e:  # noqa: BLE001
            log.warning("news %s %r failed: %s", market, q, e)
            continue
        for e in feed.entries:
            raw_title = e.get("title", "")
            source = ((e.get("source") or {}).get("title") or "").strip()
            if source and raw_title.endswith(" - " + source):
                title = raw_title[: -len(source) - 3].strip()
            else:
                title, src2 = _clean(raw_title)
                source = source or src2
            key = re.sub(r"\W+", "", title.lower())[:80]
            if not title or key in seen:
                continue
            ts = calendar.timegm(e.published_parsed) if e.get("published_parsed") else now
            if now - ts > MAX_AGE_HOURS * 3600:
                continue
            seen.add(key)
            items.append({"title": title, "source": source,
                          "link": e.get("link", ""), "ts": int(ts)})
    items.sort(key=lambda x: x["ts"], reverse=True)
    return lang, items[:MAX_HEADLINES]


@lru_cache(maxsize=2)
def _pipeline(lang: str):
    from transformers import pipeline  # heavy import, only when needed
    return pipeline("text-classification", model=MODELS[lang], top_k=None, truncation=True, max_length=96)


def _norm_label(lang: str, label: str) -> str:
    l = label.lower()
    if l in ("positive", "negative", "neutral"):
        return l
    # finbert-tone-chinese uses LABEL_0/1/2 = neutral/positive/negative
    return {"label_0": "neutral", "label_1": "positive", "label_2": "negative"}.get(l, "neutral")


def score_headlines(lang: str, items: list[dict]) -> list[dict]:
    if not items:
        return items
    clf = _pipeline(lang)
    outs = clf([x["title"] for x in items], batch_size=16)
    for item, out in zip(items, outs):
        probs = {_norm_label(lang, o["label"]): float(o["score"]) for o in out}
        pos, neg = probs.get("positive", 0.0), probs.get("negative", 0.0)
        item["pos"], item["neg"] = round(pos, 3), round(neg, 3)
        item["sentiment"] = max(probs, key=probs.get)
    return items


def news_component(market: str) -> tuple[Component, list[dict]]:
    c = Component("news", "新闻情绪", "News sentiment",
                  "过去一天相关新闻标题经 FinBERT 模型判断的正面概率占比。",
                  "Share of positive tone in the past day's headlines, scored by the FinBERT model.",
                  value_fmt="{:.0f}")
    items: list[dict] = []
    try:
        lang, items = fetch_headlines(market)
        if not items:
            raise RuntimeError("no headlines")
        items = score_headlines(lang, items)
        pos = sum(x["pos"] for x in items)
        neg = sum(x["neg"] for x in items)
        # Laplace-smoothed share of positive tone among polar (pos+neg) probability mass.
        c.score = (pos + 1) / (pos + neg + 2) * 100
        c.as_of = time.strftime("%Y-%m-%d", time.gmtime())
        n_pos = sum(1 for x in items if x["sentiment"] == "positive")
        n_neg = sum(1 for x in items if x["sentiment"] == "negative")
        c.extra = {"n": len(items), "positive": n_pos, "negative": n_neg,
                   "neutral": len(items) - n_pos - n_neg, "model": MODELS[lang]}
    except Exception as e:  # noqa: BLE001
        log.warning("news component %s failed: %s", market, e)
        c.error = str(e)[:300]
    return c, items
