"""常駐排程器（適用於 VPS / NAS / 一直開機的電腦）。

    python -m stock_analysis.scheduler

無常駐主機時，改用 cron 或 GitHub Actions 觸發 main.py（見設計文件第 7 節）。
"""
from __future__ import annotations

import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from .main import run_evening, run_morning, run_tw

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

TZ = "Asia/Taipei"


def main() -> None:
    sched = BlockingScheduler(timezone=TZ)
    # 週一~五 06:30：美股收盤 + 全球新聞 + 今日台股操作
    sched.add_job(run_morning, CronTrigger(day_of_week="mon-fri", hour=6, minute=30, timezone=TZ), id="morning")
    # 週一~五 17:00：台股盤後（盤後資料 15:00-16:30 更新完成）
    sched.add_job(run_tw, CronTrigger(day_of_week="mon-fri", hour=17, minute=0, timezone=TZ), id="tw")
    # 週一~五 21:30：晚間全球新聞 + 美股盤前
    sched.add_job(run_evening, CronTrigger(day_of_week="mon-fri", hour=21, minute=30, timezone=TZ), id="evening")

    logging.info("排程器啟動（%s）：06:30 晨報 / 17:00 台股盤後 / 21:30 晚報", TZ)
    sched.start()


if __name__ == "__main__":
    main()
