"""台灣證券交易所公開 API 抓取。

盤後資料約 15:00–16:30 更新完成；非交易日回傳空資料，呼叫端需容錯。
所有函式失敗時回傳 None / 空結構，不丟出例外，避免單一來源掛掉拖垮整份報告。
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

import requests

log = logging.getLogger(__name__)

BASE = "https://www.twse.com.tw/rwd/zh"
HEADERS = {"User-Agent": "Mozilla/5.0 (stock-analysis-bot)"}


def _get(path: str, **params) -> dict | None:
    params.setdefault("response", "json")
    try:
        r = requests.get(f"{BASE}/{path}", params=params, headers=HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
        if data.get("stat") not in ("OK", "ok"):
            log.warning("TWSE %s 回應非 OK: %s", path, data.get("stat"))
            return None
        return data
    except Exception as e:
        log.warning("TWSE %s 抓取失敗: %s", path, e)
        return None


def _num(s: str) -> float:
    try:
        return float(str(s).replace(",", ""))
    except (ValueError, TypeError):
        return 0.0


def fetch_market_index(target: date | None = None) -> list[dict]:
    """大盤加權指數與成交值（本月每日）。回傳 [{date, volume_ntd, index, change}] 由舊到新。"""
    target = target or date.today()
    rows: list[dict] = []
    # 抓本月與上月，確保有足夠天數計算 5/20 日均
    for d in (target.replace(day=1) - timedelta(days=1), target):
        data = _get("afterTrading/FMTQIK", date=d.strftime("%Y%m%d"))
        if not data:
            continue
        for r in data.get("data", []):
            # 欄位: 日期(民國), 成交股數, 成交金額, 成交筆數, 發行量加權股價指數, 漲跌點數
            try:
                y, m, dd = r[0].split("/")
                iso = f"{int(y) + 1911}-{m}-{dd}"
            except ValueError:
                continue
            rows.append({
                "date": iso,
                "volume_ntd": _num(r[2]),
                "index": _num(r[4]),
                "change": _num(r[5]),
            })
    rows.sort(key=lambda x: x["date"])
    return rows


def fetch_institutional(target: date | None = None) -> dict | None:
    """三大法人買賣金額統計（單位：元）。回傳 {外資, 投信, 自營商, 合計} 的買賣超淨額。"""
    target = target or date.today()
    data = _get("fund/BFI82U", dayDate=target.strftime("%Y%m%d"), type="day")
    if not data or not data.get("data"):
        return None
    result: dict[str, float] = {}
    for r in data["data"]:
        # 欄位: 單位名稱, 買進金額, 賣出金額, 買賣差額
        name, net = r[0], _num(r[3])
        if "外資" in name:
            result["外資"] = result.get("外資", 0) + net
        elif "投信" in name:
            result["投信"] = net
        elif "自營商" in name:
            result["自營商"] = result.get("自營商", 0) + net
    result["合計"] = sum(result.values())
    return {"date": target.isoformat(), **result}


def fetch_sector_indices(target: date | None = None) -> list[dict]:
    """各類股指數漲跌。回傳 [{sector, index, change_pct}]。"""
    target = target or date.today()
    data = _get("afterTrading/MI_INDEX", date=target.strftime("%Y%m%d"), type="IND")
    if not data:
        return []
    rows = []
    for table in data.get("tables", []) or []:
        if "價格指數" not in (table.get("title") or ""):
            continue
        for r in table.get("data", []):
            # 欄位: 指數名稱, 收盤指數, 漲跌(+/-), 漲跌點數, 漲跌百分比(%)
            name = str(r[0]).strip()
            if "類指數" not in name:
                continue
            sign = -1 if "-" in str(r[2]) else 1
            rows.append({
                "sector": name.replace("類指數", ""),
                "index": _num(r[1]),
                "change_pct": sign * _num(r[4]),
            })
    return rows


def fetch_sector_turnover(target: date | None = None) -> list[dict]:
    """各類股成交量值 → 產業資金流向的基礎。回傳 [{sector, turnover_ntd, pct_of_market}]。"""
    target = target or date.today()
    data = _get("afterTrading/BFIAMU", date=target.strftime("%Y%m%d"))
    if not data or not data.get("data"):
        return []
    rows = []
    for r in data["data"]:
        # 欄位: 分類指數名稱, 成交股數, 成交金額, 成交筆數, 漲跌指數
        name = str(r[0]).strip().replace("類指數", "").replace("類", "")
        rows.append({"sector": name, "turnover_ntd": _num(r[2])})
    total = sum(x["turnover_ntd"] for x in rows) or 1.0
    for x in rows:
        x["pct_of_market"] = round(100 * x["turnover_ntd"] / total, 2)
    return rows


def fetch_sector_turnover_history(days: int = 5, end: date | None = None) -> dict[str, list[float]]:
    """近 N 個交易日各類股成交值占比 → 用來比較資金流入/流出趨勢。"""
    end = end or date.today()
    history: dict[str, list[float]] = {}
    d, found = end, 0
    while found < days and (end - d).days < 15:
        rows = fetch_sector_turnover(d)
        if rows:
            found += 1
            for x in rows:
                history.setdefault(x["sector"], []).append(x["pct_of_market"])
        d -= timedelta(days=1)
    return history
