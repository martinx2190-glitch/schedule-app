"""台股盤後分析：大盤趨勢 + 三大法人 + 產業資金流向排名。"""
from __future__ import annotations

from ..fetchers import twse


def _ma(values: list[float], n: int) -> float | None:
    return sum(values[-n:]) / n if len(values) >= n else None


def analyze_market_trend(rows: list[dict]) -> dict:
    """大盤趨勢判定：收盤 vs 5/20 日均線、量能 vs 5 日均量。"""
    if not rows:
        return {"status": "no_data"}
    closes = [r["index"] for r in rows]
    vols = [r["volume_ntd"] for r in rows]
    last = rows[-1]
    ma5, ma20 = _ma(closes, 5), _ma(closes, 20)
    vol_ma5 = _ma(vols[:-1], 5)  # 不含今日的 5 日均量

    above5 = ma5 is not None and last["index"] > ma5
    if ma5 is None:
        trend = "資料不足"
    elif ma20 is None:  # 歷史天數不足 20 日時，退回以 5 日均線判定
        trend = "多頭" if above5 else "空頭"
    else:
        above20 = last["index"] > ma20
        trend = "多頭" if (above5 and above20) else "空頭" if (not above5 and not above20) else "盤整"
    vol_ratio = round(last["volume_ntd"] / vol_ma5, 2) if vol_ma5 else None

    return {
        "status": "ok",
        "date": last["date"],
        "index": last["index"],
        "change": last["change"],
        "ma5": round(ma5, 2) if ma5 else None,
        "ma20": round(ma20, 2) if ma20 else None,
        "trend": trend,
        "volume_ntd_bn": round(last["volume_ntd"] / 1e9, 1),  # 十億元
        "volume_vs_ma5": vol_ratio,  # >1 放量, <1 縮量
    }


def analyze_sector_flow() -> list[dict]:
    """產業資金流向：今日成交值占比 vs 近 5 日均值差額 + 類股漲跌幅 → 綜合排序。

    回傳依「資金流入強度」排序的清單：
    [{sector, change_pct, pct_of_market, flow_delta, signal}]
    """
    today_turnover = twse.fetch_sector_turnover()
    indices = {x["sector"]: x["change_pct"] for x in twse.fetch_sector_indices()}
    history = twse.fetch_sector_turnover_history(days=5)

    results = []
    for row in today_turnover:
        sector = row["sector"]
        hist = history.get(sector, [])
        avg = sum(hist) / len(hist) if hist else row["pct_of_market"]
        flow_delta = round(row["pct_of_market"] - avg, 2)  # 正值 = 資金流入
        change_pct = indices.get(sector)
        if change_pct is None:  # 名稱對不上時用模糊比對
            change_pct = next((v for k, v in indices.items() if sector in k or k in sector), 0.0)

        if flow_delta > 0 and change_pct > 0:
            signal = "量價齊揚（資金流入）"
        elif flow_delta > 0 and change_pct <= 0:
            signal = "放量下跌（出貨疑慮）"
        elif flow_delta <= 0 and change_pct > 0:
            signal = "縮量上漲"
        else:
            signal = "量縮價跌（資金流出）"

        results.append({
            "sector": sector,
            "change_pct": change_pct,
            "pct_of_market": row["pct_of_market"],
            "flow_delta": flow_delta,
            "signal": signal,
        })
    results.sort(key=lambda x: x["flow_delta"], reverse=True)
    return results


def run() -> dict:
    """執行完整台股盤後分析，回傳結構化結果。"""
    rows = twse.fetch_market_index()
    return {
        "market": analyze_market_trend(rows),
        "institutional": twse.fetch_institutional(),
        "sector_flow": analyze_sector_flow(),
    }
