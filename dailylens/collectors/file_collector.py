"""文件采集器：记录最近打开的文件（带COM对象缓存）"""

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
        self._shell = None  # COM 对象缓存

    def _get_shell(self):
        """获取缓存的 WScript.Shell COM 对象"""
        if self._shell is None:
            try:
                import win32com.client
                self._shell = win32com.client.Dispatch("WScript.Shell")
            except Exception as e:
                logger.error(f"创建 COM 对象失败: {e}")
        return self._shell

    def _resolve_shortcut(self, lnk_path: Path) -> str | None:
        """解析 .lnk 快捷方式的目标路径（使用缓存的 COM 对象）"""
        try:
            shell = self._get_shell()
            if shell is None:
                return None
            shortcut = shell.CreateShortCut(str(lnk_path))
            target = shortcut.TargetPath
            return target if target else None
        except Exception:
            # COM 对象可能失效，重置
            self._shell = None
            return None

    def _run(self) -> None:
        poll_sec = self.config.poll_interval

        # 初始化：记录已有的快捷方式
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
                        db.insert_event(
                            db_path=self.db_path,
                            event_type=constants.EVENT_FILE,
                            file_path=target,
                            metadata={"shortcut": lnk.stem},
                        )
                        logger.debug(f"新文件访问: {target}")

                # 防止 _seen 无限增长：如果超过 5000，清理旧的
                if len(self._seen) > 5000:
                    self._seen = set(list(self._seen)[-3000:])

            except Exception as e:
                logger.error(f"FileCollector 错误: {e}")

            self._stop_event.wait(poll_sec)
