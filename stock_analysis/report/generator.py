"""Markdown 報告生成：規則式數據段落 + （可選）Claude 綜合判讀段落。"""
from __future__ import annotations

from datetime import date

from .. import llm
from ..config import REPORT_DIR

DISCLAIMER = "\n---\n*本報告由程式自動生成，僅供研究參考，非投資建議。*\n"


def _fmt_bn(ntd: float) -> str:
    return f"{ntd / 1e8:,.1f} 億"


def render_tw_report(result: dict) -> str:
    """台股盤後日報。"""
    lines = [f"# 台股盤後分析 {date.today().isoformat()}", ""]

    m = result.get("market") or {}
    if m.get("status") == "ok":
        vol_note = ""
        if m.get("volume_vs_ma5"):
            vol_note = f"（為 5 日均量的 {m['volume_vs_ma5']:.2f} 倍，{'放量' if m['volume_vs_ma5'] > 1.1 else '縮量' if m['volume_vs_ma5'] < 0.9 else '量能持平'}）"
        lines += [
            "## 大盤",
            f"- 加權指數 **{m['index']:,.2f}**（{m['change']:+.2f}），趨勢判定：**{m['trend']}**",
            f"- 5 日均線 {m['ma5']:,.2f}／20 日均線 {m['ma20']:,.2f}" if m.get("ma5") and m.get("ma20") else "- 均線資料不足",
            f"- 成交金額 {m['volume_ntd_bn']:,.1f} 十億元{vol_note}",
            "",
        ]
    else:
        lines += ["## 大盤", "- 今日無交易資料（假日或資料尚未更新）", ""]

    inst = result.get("institutional")
    lines.append("## 三大法人買賣超")
    if inst:
        for k in ("外資", "投信", "自營商", "合計"):
            if k in inst:
                lines.append(f"- {k}：{'買超' if inst[k] >= 0 else '賣超'} {_fmt_bn(abs(inst[k]))}")
    else:
        lines.append("- 資料尚未公布")
    lines.append("")

    flows = result.get("sector_flow") or []
    lines.append("## 產業資金流向（成交值占比 vs 近 5 日均值）")
    if flows:
        lines.append("| 類股 | 漲跌% | 市場占比% | 占比變化 | 訊號 |")
        lines.append("|------|-------|-----------|----------|------|")
        for x in flows[:8]:
            lines.append(f"| {x['sector']} | {x['change_pct']:+.2f} | {x['pct_of_market']:.2f} | {x['flow_delta']:+.2f} | {x['signal']} |")
        weakest = [x for x in flows[-5:] if x["flow_delta"] < 0]
        if weakest:
            lines.append("")
            lines.append("**資金流出**：" + "、".join(f"{x['sector']}({x['flow_delta']:+.2f})" for x in reversed(weakest)))
    else:
        lines.append("- 資料尚未公布")
    lines.append("")
    return "\n".join(lines)


def render_us_report(result: dict, news: list[dict]) -> str:
    """美股收盤 + 台股開盤推論晨報。"""
    lines = [f"# 美股收盤與台股操作晨報 {date.today().isoformat()}", "", "## 美股收盤"]
    us = result.get("us_close") or []
    if us:
        lines.append("| 指數/標的 | 收盤 | 漲跌% | 距 20 日線% |")
        lines.append("|-----------|------|-------|-------------|")
        for x in us:
            lines.append(f"| {x['name']} | {x['close']:,.2f} | {x['change_pct']:+.2f} | {x['ma20_diff_pct']:+.2f} |")
    else:
        lines.append("- 美股資料抓取失敗")
    fut = result.get("futures")
    if fut:
        lines.append(f"\n盤前：{fut['name']} 近 24 小時 {fut['change_24h_pct']:+.2f}%")
    lines.append("")

    inf = result.get("tw_inference") or {}
    lines += [f"## 今日台股開盤推論：**{inf.get('bias', '無資料')}**（綜合分數 {inf.get('score', 0):+.2f}）", ""]
    for r in inf.get("reasons", []):
        lines.append(f"- {r}")
    lines.append("")

    if news:
        lines.append("## 近 24 小時重點新聞")
        for n in news[:15]:
            src = f"（{n['source']}）" if n.get("source") else ""
            lines.append(f"- {n['title']}{src}")
        lines.append("")
    return "\n".join(lines)


def build_report(kind: str, base_md: str, payload: dict) -> str:
    """組合規則式段落 + AI 綜合判讀，寫檔並回傳完整內容。"""
    ai = llm.synthesize(kind, payload)
    md = base_md
    if ai:
        md += "\n## AI 綜合判讀（Claude）\n\n" + ai + "\n"
    md += DISCLAIMER

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    slug = {"台股盤後分析": "tw", "美股晨報": "us-morning", "晚間快報": "evening"}.get(kind, "report")
    path = REPORT_DIR / f"{date.today().isoformat()}-{slug}.md"
    path.write_text(md, encoding="utf-8")
    return md
