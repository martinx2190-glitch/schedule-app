# 台美股每日分析系統

每天自動分析台股趨勢與產業資金流向、美股收盤對隔日台股的影響，並整合全球新聞產出操作建議報告。
完整設計說明見 [`docs/stock-analysis-system-design.md`](../docs/stock-analysis-system-design.md)。

## 快速開始

```bash
pip install -r stock_analysis/requirements.txt

# （選配）AI 綜合判讀 — 未設定時仍會產出規則式數據報告
export ANTHROPIC_API_KEY=sk-ant-...

# （選配）Telegram 推播
export TELEGRAM_BOT_TOKEN=123:abc
export TELEGRAM_CHAT_ID=你的chat_id

# 手動執行
python -m stock_analysis.main tw        # 台股盤後分析（建議 17:00 後執行）
python -m stock_analysis.main morning   # 美股收盤 + 新聞 + 今日台股操作（建議 06:30 執行）
python -m stock_analysis.main evening   # 晚間全球新聞快報（選配）

# 常駐排程（自動在上述時間執行）
python -m stock_analysis.scheduler

# 瀏覽歷史報告
streamlit run stock_analysis/dashboard.py
```

## 三份每日報告

| 指令 | 台北時間 | 內容 |
|------|---------|------|
| `morning` | 06:30 | 美股四大指數＋費半＋台積電 ADR＋美元/殖利率 → 今日台股開盤偏多/偏空推論＋全球新聞 |
| `tw` | 17:00 | 大盤趨勢（均線/量能）、三大法人買賣超、**各產業資金流向排名**（量價齊揚/資金流出訊號） |
| `evening` | 21:30 | 晚間全球新聞＋美股期貨盤前情緒 |

報告輸出至 `stock_analysis/reports/`，設定 Telegram 後同步推播到手機。

## 資料來源（全部免費）

- 台股：證交所公開 API（大盤、三大法人、類股指數、類股成交值）
- 美股：yfinance（S&P 500、NASDAQ、道瓊、費半、TSM ADR、美元指數、美債殖利率、NQ 期貨）
- 新聞：Google News RSS（繁中＋英文關鍵字，近 24 小時）
- AI 判讀：Anthropic Claude API（`claude-opus-4-8`）

> 本系統為研究輔助工具，所有輸出僅供參考，非投資建議。
