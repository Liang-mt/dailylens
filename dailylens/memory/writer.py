"""Markdown 报告文件写入器"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

logger = logging.getLogger(__name__)


class MemoryWriter:
    """将报告写入 memory/ 目录结构"""

    def __init__(self, memory_path: Path):
        self.memory_path = memory_path

    def _atomic_write(self, file_path: Path, content: str) -> Path:
        """原子写入：先写 .tmp 再 rename"""
        file_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = file_path.with_suffix(".tmp")
        tmp_path.write_text(content, encoding="utf-8")
        tmp_path.rename(file_path)
        return file_path

    def write_daily(self, target_date: date, content: str) -> Path:
        """写入日报 memory/daily/YYYY/MM/YYYY-MM-DD.md"""
        year = target_date.strftime("%Y")
        month = target_date.strftime("%m")
        filename = f"{target_date.isoformat()}.md"
        path = self.memory_path / "daily" / year / month / filename
        return self._atomic_write(path, content)

    def write_weekly(self, target_date: date, content: str) -> Path:
        """写入周报 memory/weekly/YYYY/WNN.md"""
        year = target_date.strftime("%Y")
        week_num = target_date.isocalendar()[1]
        filename = f"W{week_num:02d}.md"
        path = self.memory_path / "weekly" / year / filename
        return self._atomic_write(path, content)

    def write_monthly(self, target_date: date, content: str) -> Path:
        """写入月报 memory/monthly/YYYY/MM.md"""
        year = target_date.strftime("%Y")
        month = target_date.strftime("%m")
        path = self.memory_path / "monthly" / year / f"{month}.md"
        return self._atomic_write(path, content)

    def write_yearly(self, target_date: date, content: str) -> Path:
        """写入年报 memory/yearly/YYYY.md"""
        year = target_date.strftime("%Y")
        path = self.memory_path / "yearly" / f"{year}.md"
        return self._atomic_write(path, content)

    def read_daily(self, target_date: date) -> str | None:
        """读取某天的日报"""
        year = target_date.strftime("%Y")
        month = target_date.strftime("%m")
        filename = f"{target_date.isoformat()}.md"
        path = self.memory_path / "daily" / year / month / filename
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None
