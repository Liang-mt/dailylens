"""文件采集器：记录最近打开的文件"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from .base import BaseCollector
from .. import db, constants

logger = logging.getLogger(__name__)


class FileCollector(BaseCollector):
    """轮询 Windows Recent 文件夹，记录新出现的快捷方式指向的文件"""

    def __init__(self, db_path, config):
        super().__init__(db_path, config)
        self._recent_path = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Recent"
        self._seen: set[str] = set()

    def _resolve_shortcut(self, lnk_path: Path) -> str | None:
        """解析 .lnk 快捷方式的目标路径"""
        try:
            import win32com.client
            shell = win32com.client.Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(str(lnk_path))
            target = shortcut.TargetPath
            return target if target else None
        except Exception:
            return None

    def _run(self) -> None:
        poll_sec = self.config.poll_interval

        # 初始化：记录已有的快捷方式，避免启动时大量旧记录
        if self._recent_path.exists():
            for lnk in self._recent_path.glob("*.lnk"):
                self._seen.add(lnk.name)

        while not self._stop_event.is_set():
            try:
                if not self._recent_path.exists():
                    self._stop_event.wait(poll_sec)
                    continue

                for lnk in self._recent_path.glob("*.lnk"):
                    if lnk.name in self._seen:
                        continue
                    self._seen.add(lnk.name)

                    target = self._resolve_shortcut(lnk)
                    if target and not target.startswith("\\\\"):
                        # 过滤网络路径，只记录本地文件
                        db.insert_event(
                            db_path=self.db_path,
                            event_type=constants.EVENT_FILE,
                            file_path=target,
                            metadata={"shortcut": lnk.stem},
                        )
                        logger.debug(f"新文件访问: {target}")

            except Exception as e:
                logger.error(f"FileCollector 错误: {e}")

            self._stop_event.wait(poll_sec)
