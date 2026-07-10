"""CLI 入口。

用法：
    python -m stock_analysis.main tw        # 台股盤後分析（17:00 執行）
    python -m stock_analysis.main morning   # 美股收盤 + 新聞 + 台股操作晨報（06:30 執行）
    python -m stock_analysis.main evening   # 晚間全球新聞 + 美股期貨快報（21:30 選配）
"""
from __future__ import annotations

import logging
import sys

from .analysis import tw_trend, us_to_tw
from .fetchers import news as news_fetcher
from .report import generator, notifier

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)


def run_tw() -> str:
    log.info("開始台股盤後分析…")
    result = tw_trend.run()
    base = generator.render_tw_report(result)
    md = generator.build_report("台股盤後分析", base, result)
    notifier.send_telegram(md)
    return md


def run_morning() -> str:
    log.info("開始美股晨報…")
    result = us_to_tw.run()
    items = news_fetcher.fetch_news()
    base = generator.render_us_report(result, items)
    md = generator.build_report("美股晨報", base, {**result, "news": items})
    notifier.send_telegram(md)
    return md


def run_evening() -> str:
    log.info("開始晚間快報…")
    from .fetchers import us_market
    futures = us_market.fetch_futures_premarket()
    items = news_fetcher.fetch_news()
    lines = ["# 晚間全球快報", ""]
    if futures:
        lines.append(f"- {futures['name']} 近 24 小時 {futures['change_24h_pct']:+.2f}%")
    lines.append("")
    for n in items[:15]:
        lines.append(f"- {n['title']}")
    md = generator.build_report("晚間快報", "\n".join(lines), {"futures": futures, "news": items})
    notifier.send_telegram(md)
    return md


COMMANDS = {"tw": run_tw, "morning": run_morning, "evening": run_evening}


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    print(COMMANDS[cmd]())


if __name__ == "__main__":
    main()
