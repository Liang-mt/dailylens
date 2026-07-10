"""APScheduler 定时调度器：触发报告生成"""

from __future__ import annotations

import logging
from datetime import date

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .generator import ReportGenerator
from ..memory.writer import MemoryWriter

logger = logging.getLogger(__name__)


class ReportScheduler:
    """管理定时报告生成任务"""

    def __init__(self, config, generator: ReportGenerator, writer: MemoryWriter):
        self.config = config
        self.generator = generator
        self.writer = writer
        self._notify_callback = None  # 由 app.py 注入
        self._scheduler = BackgroundScheduler(
            misfire_grace_time=3600,
            coalesce=True,
            max_instances=1,
        )

    def start(self) -> None:
        """注册定时任务并启动调度器"""
        # 每日 23:30 生成日报
        self._scheduler.add_job(
            self._run_daily,
            CronTrigger.from_crontab(self.config.schedule.daily_cron),
            id="daily_report",
            name="日报生成",
        )

        # 每周日 23:45 生成周报
        self._scheduler.add_job(
            self._run_weekly,
            CronTrigger.from_crontab(self.config.schedule.weekly_cron),
            id="weekly_report",
            name="周报生成",
        )

        # 每月最后一天 23:50 生成月报
        self._scheduler.add_job(
            self._run_monthly,
            CronTrigger.from_crontab(self.config.schedule.monthly_cron),
            id="monthly_report",
            name="月报生成",
        )

        # 12月31日 23:55 生成年报
        self._scheduler.add_job(
            self._run_yearly,
            CronTrigger.from_crontab(self.config.schedule.yearly_cron),
            id="yearly_report",
            name="年报生成",
        )

        self._scheduler.start()
        logger.info("报告调度器已启动")

    def set_notify_callback(self, callback) -> None:
        """设置通知回调（由 app.py 注入托盘通知）"""
        self._notify_callback = callback

    def _notify(self, title: str, message: str) -> None:
        """发送通知"""
        if self._notify_callback:
            try:
                self._notify_callback(title, message)
            except Exception:
                pass

    def stop(self) -> None:
        """停止调度器"""
        self._scheduler.shutdown(wait=False)
        logger.info("报告调度器已停止")

    def trigger_daily(self, target_date: date | None = None) -> str | None:
        """手动触发日报生成（供托盘菜单调用）"""
        return self._run_daily(target_date)

    def _run_daily(self, target_date: date | None = None) -> str | None:
        """生成并保存日报"""
        try:
            content = self.generator.generate_daily(target_date)
            if content:
                d = target_date or date.today()
                path = self.writer.write_daily(d, content)
                logger.info(f"日报已保存: {path}")
                self._notify("DailyLens", f"日报已生成: {d}")
                return content
        except Exception as e:
            logger.error(f"日报生成失败: {e}")
            self._notify("DailyLens", f"日报生成失败: {e}")
        return None

    def _run_weekly(self, target_date: date | None = None) -> str | None:
        """生成并保存周报"""
        try:
            content = self.generator.generate_weekly(target_date)
            if content:
                d = target_date or date.today()
                path = self.writer.write_weekly(d, content)
                logger.info(f"周报已保存: {path}")
                self._notify("DailyLens", "周报已生成")
                return content
        except Exception as e:
            logger.error(f"周报生成失败: {e}")
        return None

    def _run_monthly(self, target_date: date | None = None) -> str | None:
        """生成并保存月报（仅在月末执行）"""
        d = target_date or date.today()
        # 判断是否是月末（明天的月份不同）
        from datetime import timedelta
        if (d + timedelta(days=1)).month == d.month:
            logger.debug(f"{d} 不是月末，跳过月报生成")
            return None
        try:
            content = self.generator.generate_monthly(target_date)
            if content:
                path = self.writer.write_monthly(d, content)
                logger.info(f"月报已保存: {path}")
                return content
        except Exception as e:
            logger.error(f"月报生成失败: {e}")
        return None

    def _run_yearly(self, target_date: date | None = None) -> str | None:
        """生成并保存年报"""
        try:
            content = self.generator.generate_yearly(target_date)
            if content:
                d = target_date or date.today()
                path = self.writer.write_yearly(d, content)
                logger.info(f"年报已保存: {path}")
                return content
        except Exception as e:
            logger.error(f"年报生成失败: {e}")
        return None
