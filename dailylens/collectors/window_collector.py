"""窗口采集器：记录前台窗口标题和进程名（带PID缓存和空闲降频）"""

from __future__ import annotations

import logging
import time

import psutil
import win32api
import win32con
import win32gui
import win32process

from .base import BaseCollector
from .. import db, constants
from ..parsers import parse_activity

logger = logging.getLogger(__name__)


class WindowCollector(BaseCollector):
    """每 N 秒轮询前台窗口，变化时记录事件（含语义解析）"""

    def __init__(self, db_path, config):
        super().__init__(db_path, config)
        self._pid_cache: dict[int, tuple[str, float]] = {}  # pid -> (name, timestamp)
        self._is_user_idle = False

    def set_idle(self, idle: bool) -> None:
        """由 InputCollector 调用，通知用户是否空闲"""
        self._is_user_idle = idle

    def _is_ignored(self, app_name: str) -> bool:
        """检查进程名是否在黑名单中（模糊匹配）"""
        app_lower = app_name.lower().replace(".exe", "")
        for ignored in self.config.ignore_apps:
            if ignored in app_lower:  # 包含即匹配
                return True
        return False

    @staticmethod
    def _get_monitor_index(hwnd: int) -> int:
        """获取窗口所在的显示器编号（从1开始）"""
        try:
            hmonitor = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
            monitors = win32api.EnumDisplayMonitors()
            for i, (hm, _, _) in enumerate(monitors):
                if hm == hmonitor:
                    return i + 1
        except Exception:
            pass
        return 1

    def _get_app_name(self, hwnd: int) -> str | None:
        """通过窗口句柄获取进程名（带缓存，60秒过期）"""
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            now = time.time()

            # 检查缓存
            if pid in self._pid_cache:
                name, cached_at = self._pid_cache[pid]
                if now - cached_at < 60:
                    return name

            # 缓存未命中，查询进程名
            process = psutil.Process(pid)
            name = process.name()
            self._pid_cache[pid] = (name, now)

            # 清理过期缓存（避免无限增长）
            if len(self._pid_cache) > 500:
                cutoff = now - 120
                self._pid_cache = {
                    k: v for k, v in self._pid_cache.items() if v[1] > cutoff
                }

            return name
        except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
            return None

    def _run(self) -> None:
        last_title = None
        last_app = None
        base_poll = self.config.poll_interval

        while not self._stop_event.is_set():
            try:
                hwnd = win32gui.GetForegroundWindow()
                title = win32gui.GetWindowText(hwnd)
                app_name = self._get_app_name(hwnd)

                # 窗口标题或应用变化时记录
                if title and (title != last_title or app_name != last_app):
                    # 黑名单检查：进程名包含关键词即跳过
                    if app_name and self._is_ignored(app_name):
                        last_title = title
                        last_app = app_name
                        continue

                    parsed = parse_activity(app_name or "", title)

                    metadata = {}
                    if parsed:
                        metadata = parsed.to_dict()
                        logger.debug(
                            f"[{parsed.platform}] {parsed.action}: {parsed.title}"
                            + (f" ({parsed.detail})" if parsed.detail else "")
                        )

                    # 添加显示器信息
                    monitor = self._get_monitor_index(hwnd)
                    if monitor > 1:
                        metadata["monitor"] = monitor

                    db.insert_event(
                        db_path=self.db_path,
                        event_type=constants.EVENT_WINDOW,
                        application=app_name,
                        title=title,
                        metadata=metadata if metadata else None,
                    )
                    last_title = title
                    last_app = app_name

            except Exception as e:
                if "GetForegroundWindow" not in str(e):
                    logger.debug(f"WindowCollector 轮询异常: {e}")

            # 空闲时降低轮询频率（10秒），活跃时正常（2秒）
            poll_interval = base_poll * 5 if self._is_user_idle else base_poll
            self._stop_event.wait(poll_interval)
