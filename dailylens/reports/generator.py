"""AI 报告生成器：聚合数据 → 调用 API → 输出 Markdown"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from pathlib import Path

from openai import OpenAI

from .prompts import build_daily_prompt, build_periodic_prompt
from .. import db

logger = logging.getLogger(__name__)


class ReportGenerator:
    """调用 AI API 生成各类报告"""

    def __init__(self, config):
        self.config = config
        if not config.ai.api_key:
            raise RuntimeError(
                "未配置 AI API Key！请在 config/default.yaml 中填写 api_key，\n"
                "或设置环境变量: set DAILYLENS_AI_API_KEY=你的key"
            )
        self._client = OpenAI(
            api_key=config.ai.api_key,
            base_url=config.ai.base_url,
        )

    def _call_ai(self, system_prompt: str, user_prompt: str) -> tuple[str, int]:
        """调用 AI API，返回 (回复文本, token用量)"""
        try:
            response = self._client.chat.completions.create(
                model=self.config.ai.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=self.config.ai.max_tokens,
                temperature=0.7,
            )
            content = response.choices[0].message.content or ""
            tokens = response.usage.total_tokens if response.usage else 0
            return content, tokens
        except Exception as e:
            logger.error(f"AI API 调用失败: {e}")
            raise

    def generate_daily(self, target_date: date | None = None) -> str | None:
        """生成日报，返回 Markdown 内容"""
        if target_date is None:
            target_date = date.today()

        date_str = target_date.isoformat()
        start = f"{date_str}T00:00:00"
        end = f"{date_str}T23:59:59"

        events = db.query_events(self.config.db_path, start, end)
        if not events:
            logger.info(f"{date_str} 无事件数据，跳过日报生成")
            return None

        system_prompt, user_prompt = build_daily_prompt(
            events, date_str, self.config.report_format, self.config.custom_categories
        )
        content, tokens = self._call_ai(system_prompt, user_prompt)

        # 添加报告头
        header = f"# 📅 日报 - {date_str}\n\n"
        header += f"> 由 DailyLens 自动生成 | 数据事件数: {len(events)} | Token 用量: {tokens}\n\n---\n\n"

        return header + content

    def generate_weekly(self, target_date: date | None = None) -> str | None:
        """生成周报"""
        if target_date is None:
            target_date = date.today()

        # 找到本周一
        monday = target_date - timedelta(days=target_date.weekday())
        sunday = monday + timedelta(days=6)
        week_key = f"{target_date.year}-W{target_date.isocalendar()[1]:02d}"

        # 收集本周日报
        daily_reports = self._read_period_reports("daily", monday, sunday)
        events = db.query_events(
            self.config.db_path,
            f"{monday.isoformat()}T00:00:00",
            f"{sunday.isoformat()}T23:59:59",
        )

        if not daily_reports and not events:
            logger.info(f"{week_key} 无数据，跳过周报生成")
            return None

        from .prompts import _aggregate_events
        summary = _aggregate_events(events) if events else {}

        system_prompt, user_prompt = build_periodic_prompt("weekly", week_key, daily_reports, summary)
        content, tokens = self._call_ai(system_prompt, user_prompt)

        header = f"# 📅 周报 - {week_key}\n\n"
        header += f"> 由 DailyLens 自动生成 | Token 用量: {tokens}\n\n---\n\n"
        return header + content

    def generate_monthly(self, target_date: date | None = None) -> str | None:
        """生成月报"""
        if target_date is None:
            target_date = date.today()

        month_key = target_date.strftime("%Y-%m")
        first_day = target_date.replace(day=1)
        if target_date.month == 12:
            last_day = target_date.replace(year=target_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            last_day = target_date.replace(month=target_date.month + 1, day=1) - timedelta(days=1)

        weekly_reports = self._read_period_reports("weekly", first_day, last_day)

        system_prompt, user_prompt = build_periodic_prompt("monthly", month_key, weekly_reports)
        content, tokens = self._call_ai(system_prompt, user_prompt)

        header = f"# 📅 月报 - {month_key}\n\n"
        header += f"> 由 DailyLens 自动生成 | Token 用量: {tokens}\n\n---\n\n"
        return header + content

    def generate_yearly(self, target_date: date | None = None) -> str | None:
        """生成年报"""
        if target_date is None:
            target_date = date.today()

        year_key = str(target_date.year)
        first_day = date(target_date.year, 1, 1)
        last_day = date(target_date.year, 12, 31)

        monthly_reports = self._read_period_reports("monthly", first_day, last_day)

        system_prompt, user_prompt = build_periodic_prompt("yearly", year_key, monthly_reports)
        content, tokens = self._call_ai(system_prompt, user_prompt)

        header = f"# 📅 年报 - {year_key}\n\n"
        header += f"> 由 DailyLens 自动生成 | Token 用量: {tokens}\n\n---\n\n"
        return header + content

    def _read_period_reports(self, report_type: str, start: date, end: date) -> list[str]:
        """读取指定时间范围内的已有报告内容（按文件名过滤日期）"""
        memory_path = self.config.memory_path
        reports = []

        type_dir = memory_path / report_type
        if not type_dir.exists():
            return []

        start_str = start.isoformat()
        end_str = end.isoformat()

        for md_file in sorted(type_dir.rglob("*.md")):
            # 从文件名提取日期进行过滤
            fname = md_file.stem  # 如 "2026-06-20" 或 "W25" 或 "06" 或 "2026"
            if fname < start_str[:len(fname)] or fname > end_str[:len(fname)]:
                continue
            try:
                content = md_file.read_text(encoding="utf-8")
                reports.append(content)
            except Exception:
                continue

        return reports[-8:]  # 最多返回最近 8 份
