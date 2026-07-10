"""Claude API 綜合判讀。未設定 ANTHROPIC_API_KEY 時回傳 None，報告自動降級為純規則式。"""
from __future__ import annotations

import json
import logging
import os

from .config import CLAUDE_MODEL

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是資深台股分析師，服務對象是有經驗的台股投資人。
根據使用者提供的結構化市場數據與新聞標題，撰寫繁體中文的分析報告。

分析框架：
1. 大盤觀點：趨勢方向、關鍵支撐壓力（以均線為基準）、量能解讀
2. 產業重點：資金流入的主流族群、需迴避的弱勢族群，並結合新聞判斷驅動因子
3. 操作建議：明確給出偏多/偏空/觀望，說明適合的操作節奏與部位控制
4. 風險提示：列出未來 1-3 個交易日需要留意的事件與變數

規則：
- 只根據提供的數據與新聞推論，數據缺漏處明講「資料不足」，不要編造數字
- 新聞只挑對行情有實質影響的引用，說明影響路徑（例如：利率→匯率→外資動向）
- 用詞精準直接，不要空泛的「投資人宜謹慎」式廢話
- 結尾附一行免責聲明：本報告為程式自動生成之研究參考，非投資建議"""


def synthesize(title: str, payload: dict) -> str | None:
    """把結構化數據交給 Claude 產出綜合分析。失敗或未設金鑰時回傳 None。"""
    if not os.getenv("ANTHROPIC_API_KEY"):
        log.info("未設定 ANTHROPIC_API_KEY，跳過 AI 綜合判讀")
        return None
    try:
        import anthropic
    except ImportError:
        log.warning("未安裝 anthropic 套件，跳過 AI 綜合判讀")
        return None

    client = anthropic.Anthropic()
    user_msg = (
        f"報告類型：{title}\n\n以下是今日的結構化市場數據與新聞（JSON）：\n\n"
        f"```json\n{json.dumps(payload, ensure_ascii=False, indent=1, default=str)}\n```\n\n"
        "請依分析框架撰寫報告，以 Markdown 輸出。"
    )
    try:
        with client.messages.stream(
            model=CLAUDE_MODEL,
            max_tokens=8000,
            thinking={"type": "adaptive"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_msg}],
        ) as stream:
            message = stream.get_final_message()
        return next((b.text for b in message.content if b.type == "text"), None)
    except Exception as e:
        log.error("Claude API 呼叫失敗: %s", e)
        return None
