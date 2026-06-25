"""窗口采集器：记录前台窗口标题和进程名，并解析语义信息"""

from __future__ import annotations

import logging
import time

import psutil
import win32gui
import win32process

from .base import BaseCollector
from .. import db, constants
from ..parsers import parse_activity

logger = logging.getLogger(__name__)


class WindowCollector(BaseCollector):
    """每 N 秒轮询前台窗口，变化时记录事件（含语义解析）"""

    def _run(self) -> None:
        last_title = None
        last_app = None
        poll_sec = self.config.poll_interval

        while not self._stop_event.is_set():
            try:
                hwnd = win32gui.GetForegroundWindow()
                title = win32gui.GetWindowText(hwnd)
                app_name = self._get_app_name(hwnd)

                # 窗口标题或应用变化时记录
                if title and (title != last_title or app_name != last_app):
                    # 语义解析
                    parsed = parse_activity(app_name or "", title)

                    metadata = {}
                    if parsed:
                        metadata = parsed.to_dict()
                        logger.debug(
                            f"[{parsed.platform}] {parsed.action}: {parsed.title}"
                            + (f" ({parsed.detail})" if parsed.detail else "")
                        )

                    db.insert_event(
                        db_path=self.db_path,
                        event_type=constants.EVENT_WINDOW,
                        application=app_name,
                        title=title,
                        metadata=metadata if metadata else None,
                    )
                    last_title = title
                    last_app = app_name

            except Exception:
                # 窗口可能已关闭，忽略
                pass

            self._stop_event.wait(poll_sec)

    @staticmethod
    def _get_app_name(hwnd: int) -> str | None:
        """通过窗口句柄获取进程名"""
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            process = psutil.Process(pid)
            return process.name()
        except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
            return None
