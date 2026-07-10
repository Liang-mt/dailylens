"""采集器抽象基类（带容错保护）"""

from __future__ import annotations

import logging
import threading
from abc import ABC, abstractmethod
from pathlib import Path

logger = logging.getLogger(__name__)


class BaseCollector(ABC):
    """所有采集器的基类，提供 start/stop 生命周期管理"""

    def __init__(self, db_path: Path, config):
        self.db_path = db_path
        self.config = config
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @abstractmethod
    def _run(self) -> None:
        """主采集循环，必须定期检查 self._stop_event"""
        ...

    def _safe_run(self) -> None:
        """包装 _run()，捕获所有未处理的异常，防止线程静默死亡"""
        try:
            self._run()
        except Exception as e:
            logger.error(f"{self.__class__.__name__} 未捕获异常，线程退出: {e}", exc_info=True)
        finally:
            logger.warning(f"{self.__class__.__name__} 线程已退出")

    def start(self) -> None:
        """启动采集线程"""
        if self._thread and self._thread.is_alive():
            logger.warning(f"{self.__class__.__name__} 已在运行")
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._safe_run, daemon=True, name=self.__class__.__name__
        )
        self._thread.start()
        logger.info(f"{self.__class__.__name__} 已启动")

    def stop(self) -> None:
        """停止采集线程"""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
            logger.info(f"{self.__class__.__name__} 已停止")

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()
