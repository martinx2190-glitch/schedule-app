"""通知推送：Telegram Bot（LINE Notify 已於 2025/3/31 終止服務，故採用 Telegram）。"""
from __future__ import annotations

import logging

import requests

from ..config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

log = logging.getLogger(__name__)

TG_LIMIT = 4000  # Telegram 單則訊息上限 4096 字元，保留餘裕


def send_telegram(text: str) -> bool:
    """分段推送 Markdown 報告到 Telegram。未設定 token 時直接略過。"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.info("未設定 Telegram，略過推送")
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    chunks = [text[i:i + TG_LIMIT] for i in range(0, len(text), TG_LIMIT)]
    ok = True
    for chunk in chunks:
        try:
            r = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": chunk}, timeout=15)
            ok = ok and r.ok
            if not r.ok:
                log.warning("Telegram 推送失敗: %s", r.text[:200])
        except Exception as e:
            log.warning("Telegram 推送例外: %s", e)
            ok = False
    return ok
