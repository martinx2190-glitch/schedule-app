"""美股資料抓取（yfinance）。台北清晨執行時，取得的最後一根日 K 即為昨晚美股收盤。"""
from __future__ import annotations

import logging

from ..config import US_TICKERS

log = logging.getLogger(__name__)


def fetch_us_close() -> list[dict]:
    """回傳各觀察標的最新收盤與漲跌幅：[{ticker, name, close, change_pct, ma20_diff_pct}]。"""
    try:
        import yfinance as yf
    except ImportError:
        log.warning("未安裝 yfinance，略過美股資料")
        return []

    results = []
    for ticker, name in US_TICKERS.items():
        try:
            hist = yf.Ticker(ticker).history(period="2mo", interval="1d")
            if len(hist) < 2:
                continue
            close = float(hist["Close"].iloc[-1])
            prev = float(hist["Close"].iloc[-2])
            ma20 = float(hist["Close"].tail(20).mean())
            results.append({
                "ticker": ticker,
                "name": name,
                "close": round(close, 2),
                "change_pct": round(100 * (close - prev) / prev, 2),
                "ma20_diff_pct": round(100 * (close - ma20) / ma20, 2),
            })
        except Exception as e:
            log.warning("yfinance %s 抓取失敗: %s", ticker, e)
    return results


def fetch_futures_premarket() -> dict | None:
    """NASDAQ 期貨最新報價（盤前情緒修正用）。"""
    try:
        import yfinance as yf
        hist = yf.Ticker("NQ=F").history(period="5d", interval="1h")
        if len(hist) < 2:
            return None
        last = float(hist["Close"].iloc[-1])
        day_ago = float(hist["Close"].iloc[max(0, len(hist) - 24)])
        return {"ticker": "NQ=F", "name": "NASDAQ期貨", "last": round(last, 2),
                "change_24h_pct": round(100 * (last - day_ago) / day_ago, 2)}
    except Exception as e:
        log.warning("期貨資料抓取失敗: %s", e)
        return None
