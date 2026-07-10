"""美股收盤 → 當日台股操作方向的規則式推論。

不依賴 LLM 也能給出初步判讀；LLM 段落會在這個基礎上做更完整的綜合分析。
"""
from __future__ import annotations

from ..fetchers import us_market


def infer_tw_open(us_data: list[dict], futures: dict | None) -> dict:
    """依費半、台積電 ADR、美元指數、殖利率計算台股開盤傾向分數。"""
    m = {x["ticker"]: x for x in us_data}
    score, reasons = 0.0, []

    sox = m.get("^SOX")
    if sox:
        score += sox["change_pct"] * 0.4
        reasons.append(f"費半 {sox['change_pct']:+.2f}%（台股電子股最重要先行指標，權重 40%）")

    tsm = m.get("TSM")
    if tsm:
        score += tsm["change_pct"] * 0.3
        reasons.append(f"台積電 ADR {tsm['change_pct']:+.2f}%（直接牽動指數約三成權重）")

    nasdaq = m.get("^IXIC")
    if nasdaq:
        score += nasdaq["change_pct"] * 0.15
        reasons.append(f"NASDAQ {nasdaq['change_pct']:+.2f}%")

    dxy = m.get("DX-Y.NYB")
    if dxy:
        score -= dxy["change_pct"] * 0.3  # 美元走強 → 外資匯出 → 偏空
        if abs(dxy["change_pct"]) >= 0.3:
            reasons.append(f"美元指數 {dxy['change_pct']:+.2f}%（走強不利外資回流）" if dxy["change_pct"] > 0
                           else f"美元指數 {dxy['change_pct']:+.2f}%（走弱有利外資回流）")

    tnx = m.get("^TNX")
    if tnx and abs(tnx["change_pct"]) >= 1.5:
        score -= tnx["change_pct"] * 0.1
        reasons.append(f"美債殖利率變動 {tnx['change_pct']:+.2f}%（急升壓抑科技股評價）")

    if futures and abs(futures.get("change_24h_pct", 0)) >= 0.3:
        score += futures["change_24h_pct"] * 0.1
        reasons.append(f"NASDAQ 期貨近 24h {futures['change_24h_pct']:+.2f}%（盤前情緒）")

    if score >= 0.8:
        bias = "偏多"
    elif score >= 0.25:
        bias = "小幅偏多"
    elif score > -0.25:
        bias = "中性觀望"
    elif score > -0.8:
        bias = "小幅偏空"
    else:
        bias = "偏空"

    return {"score": round(score, 2), "bias": bias, "reasons": reasons}


def run() -> dict:
    """執行美股分析 + 台股開盤推論。"""
    us_data = us_market.fetch_us_close()
    futures = us_market.fetch_futures_premarket()
    return {
        "us_close": us_data,
        "futures": futures,
        "tw_inference": infer_tw_open(us_data, futures) if us_data else {"bias": "無資料", "score": 0, "reasons": []},
    }
