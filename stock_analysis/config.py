"""系統設定：全部透過環境變數覆寫，未設定時使用預設值。"""
import os
from pathlib import Path

# 報告輸出目錄
REPORT_DIR = Path(os.getenv("REPORT_DIR", Path(__file__).parent / "reports"))

# Claude API（未設定 ANTHROPIC_API_KEY 時自動降級為純規則式報告）
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-4-8")

# Telegram 通知（選配）
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# 美股觀察標的
US_TICKERS = {
    "^GSPC": "S&P 500",
    "^IXIC": "NASDAQ",
    "^DJI": "道瓊工業",
    "^SOX": "費城半導體",
    "TSM": "台積電 ADR",
    "DX-Y.NYB": "美元指數",
    "^TNX": "美債10年殖利率",
}

# 新聞搜尋關鍵字（繁中 + 英文）
NEWS_QUERIES_ZH = ["台股 大盤", "美股 台股", "半導體 台積電", "聯準會 利率"]
NEWS_QUERIES_EN = ["Federal Reserve markets", "semiconductor industry", "Taiwan stocks", "global markets geopolitics"]
NEWS_MAX_PER_QUERY = 8
