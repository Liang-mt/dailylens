"""输入采集器：记录键鼠活跃/空闲状态转换 + 番茄钟提醒"""

from __future__ import annotations

import logging
import time
import threading

from pynput import keyboard, mouse

from .base import BaseCollector
from .. import db, constants

logger = logging.getLogger(__name__)


class InputCollector(BaseCollector):
    """监听键盘鼠标事件，仅在 active↔idle 状态转换时记录，含番茄钟提醒"""

    def __init__(self, db_path, config):
        super().__init__(db_path, config)
        self._last_activity = time.time()
        self._is_idle = False
        self._kb_listener = None
        self._ms_listener = None
        self._window_collector = None  # 由 app.py 注入
        self._tray = None  # 由 app.py 注入，用于发通知
        self._last_work_start = time.time()  # 上次从空闲恢复的时间
        self._pomodoro_notified = False  # 避免重复通知

    def set_window_collector(self, wc) -> None:
        """注入窗口采集器引用，用于通知空闲状态"""
        self._window_collector = wc

    def set_tray(self, tray) -> None:
        """注入托盘引用，用于发送番茄钟通知"""
        self._tray = tray

    def _on_activity(self, *args) -> None:
        """任意键鼠活动回调"""
        self._last_activity = time.time()

    def _start_listeners(self) -> None:
        """启动键鼠监听器"""
        try:
            self._kb_listener = keyboard.Listener(on_press=self._on_activity)
            self._ms_listener = mouse.Listener(
                on_move=self._on_activity,
                on_click=self._on_activity,
                on_scroll=self._on_activity,
            )
            self._kb_listener.daemon = True
            self._ms_listener.daemon = True
            self._kb_listener.start()
            self._ms_listener.start()
        except Exception as e:
            logger.error(f"启动键鼠监听器失败: {e}")

    def _run(self) -> None:
        idle_threshold = self.config.idle_threshold

        self._start_listeners()
        last_listener_check = time.time()

        while not self._stop_event.is_set():
            # 每 5 分钟检查监听器是否还活着
            if time.time() - last_listener_check > 300:
                last_listener_check = time.time()
                try:
                    if self._kb_listener and not self._kb_listener.is_alive():
                        logger.warning("键盘监听器已停止，正在重启...")
                        self._start_listeners()
                    elif self._ms_listener and not self._ms_listener.is_alive():
                        logger.warning("鼠标监听器已停止，正在重启...")
                        self._start_listeners()
                except Exception as e:
                    logger.error(f"重启监听器失败: {e}")

            try:
                elapsed = time.time() - self._last_activity

                if not self._is_idle and elapsed >= idle_threshold:
                    self._is_idle = True
                    db.insert_event(
                        db_path=self.db_path,
                        event_type=constants.EVENT_INPUT,
                        metadata={"state": constants.INPUT_IDLE},
                    )
                    # 通知窗口采集器用户已空闲（降低轮询频率）
                    if self._window_collector:
                        self._window_collector.set_idle(True)
                    # 番茄钟：重置计时
                    self._pomodoro_notified = False
                    logger.debug("用户进入空闲状态")

                elif self._is_idle and elapsed < idle_threshold:
                    self._is_idle = False
                    self._last_work_start = time.time()
                    self._pomodoro_notified = False
                    db.insert_event(
                        db_path=self.db_path,
                        event_type=constants.EVENT_INPUT,
                        metadata={"state": constants.INPUT_ACTIVE},
                    )
                    # 通知窗口采集器用户已活跃
                    if self._window_collector:
                        self._window_collector.set_idle(False)
                    logger.debug("用户恢复活跃状态")

                # 番茄钟：连续工作超过 45 分钟提醒休息
                if not self._is_idle and not self._pomodoro_notified:
                    work_duration = time.time() - self._last_work_start
                    if work_duration >= 45 * 60:  # 45 分钟
                        self._pomodoro_notified = True
                        minutes = int(work_duration // 60)
                        if self._tray:
                            self._tray.notify(
                                "DailyLens 番茄钟",
                                f"你已经连续工作 {minutes} 分钟了，建议休息一下！"
                            )
                        logger.info(f"番茄钟提醒：连续工作 {minutes} 分钟")

            except Exception as e:
                logger.error(f"InputCollector 处理出错: {e}")

            self._stop_event.wait(30)
