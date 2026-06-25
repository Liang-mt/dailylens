"""输入采集器：记录键鼠活跃/空闲状态转换"""

import logging
import time
import threading

from pynput import keyboard, mouse

from .base import BaseCollector
from .. import db, constants

logger = logging.getLogger(__name__)


class InputCollector(BaseCollector):
    """监听键盘鼠标事件，仅在 active↔idle 状态转换时记录"""

    def __init__(self, db_path, config):
        super().__init__(db_path, config)
        self._last_activity = time.time()
        self._is_idle = False

    def _on_activity(self, *args) -> None:
        """任意键鼠活动回调"""
        self._last_activity = time.time()

    def _run(self) -> None:
        idle_threshold = self.config.idle_threshold

        # 启动键鼠监听器（守护线程）
        kb_listener = keyboard.Listener(on_press=self._on_activity)
        ms_listener = mouse.Listener(
            on_move=self._on_activity,
            on_click=self._on_activity,
            on_scroll=self._on_activity,
        )
        kb_listener.daemon = True
        ms_listener.daemon = True
        kb_listener.start()
        ms_listener.start()

        while not self._stop_event.is_set():
            elapsed = time.time() - self._last_activity

            if not self._is_idle and elapsed >= idle_threshold:
                # 进入空闲状态
                self._is_idle = True
                db.insert_event(
                    db_path=self.db_path,
                    event_type=constants.EVENT_INPUT,
                    metadata={"state": constants.INPUT_IDLE},
                )
                logger.debug("用户进入空闲状态")

            elif self._is_idle and elapsed < idle_threshold:
                # 恢复活跃状态
                self._is_idle = False
                db.insert_event(
                    db_path=self.db_path,
                    event_type=constants.EVENT_INPUT,
                    metadata={"state": constants.INPUT_ACTIVE},
                )
                logger.debug("用户恢复活跃状态")

            self._stop_event.wait(30)  # 每 30 秒检查一次
