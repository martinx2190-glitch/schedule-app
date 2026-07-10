"""全球新聞抓取 — Google News RSS，免金鑰，使用標準庫解析（不依賴 feedparser）。"""
from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests

from ..config import NEWS_MAX_PER_QUERY, NEWS_QUERIES_EN, NEWS_QUERIES_ZH

log = logging.getLogger(__name__)

HEADERS = {"User-Agent": "Mozilla/5.0 (stock-analysis-bot)"}


def _rss_url(query: str, lang: str) -> str:
    q = quote(f"{query} when:1d")  # 近 24 小時
    if lang == "zh":
        return f"https://news.google.com/rss/search?q={q}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
    return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"


def _parse_rss(xml_text: str, query: str) -> list[dict]:
    items = []
    root = ET.fromstring(xml_text)
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        if not title:
            continue
        items.append({
            "title": title,
            "source": (item.findtext("source") or "").strip(),
            "published": (item.findtext("pubDate") or "").strip(),
            "query": query,
        })
        if len(items) >= NEWS_MAX_PER_QUERY:
            break
    return items


def fetch_news() -> list[dict]:
    """回傳去重後的新聞清單：[{title, source, published, query}]。"""
    items, seen = [], set()
    jobs = [(q, "zh") for q in NEWS_QUERIES_ZH] + [(q, "en") for q in NEWS_QUERIES_EN]
    for query, lang in jobs:
        try:
            r = requests.get(_rss_url(query, lang), headers=HEADERS, timeout=15)
            r.raise_for_status()
            for it in _parse_rss(r.text, query):
                key = it["title"][:40]
                if key in seen:
                    continue
                seen.add(key)
                items.append(it)
        except Exception as e:
            log.warning("新聞抓取失敗 (%s): %s", query, e)
    return items
