"""系统托盘图标：状态显示 + 菜单控制"""

from __future__ import annotations

import logging
import os
import subprocess
import threading
from datetime import date
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from .. import db

logger = logging.getLogger(__name__)


def _create_icon_image(color: str = "green", size: int = 64) -> Image.Image:
    """生成纯色圆形图标"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, size - 4, size - 4], fill=color)
    return img


class TrayIcon:
    """系统托盘图标管理器"""

    def __init__(self, config, collectors: list, scheduler, on_quit=None):
        self.config = config
        self.collectors = collectors
        self.scheduler = scheduler
        self._on_quit = on_quit
        self._paused = False
        self._icon: pystray.Icon | None = None

    def _get_status_text(self) -> str:
        """获取当前状态文本"""
        stats = db.get_daily_stats(self.config.db_path)
        total = sum(stats.values())
        status = "暂停中" if self._paused else "运行中"
        return f"DailyLens [{status}] | 今日事件: {total}"

    def _build_menu(self) -> pystray.Menu:
        """构建右键菜单"""
        return pystray.Menu(
            pystray.MenuItem(self._get_status_text(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "恢复采集" if self._paused else "暂停采集",
                self._toggle_pause,
            ),
            pystray.MenuItem("立即生成日报", self._generate_now),
            pystray.MenuItem("打开记忆目录", self._open_memory),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._quit),
        )

    def _toggle_pause(self, icon, item) -> None:
        """切换暂停/恢复"""
        self._paused = not self._paused
        for c in self.collectors:
            if self._paused:
                c.stop()
            else:
                c.start()
        icon.icon = _create_icon_image("yellow" if self._paused else "green")
        icon.menu = self._build_menu()
        logger.info("采集已" + ("暂停" if self._paused else "恢复"))

    def _generate_now(self, icon, item) -> None:
        """手动触发日报生成"""
        def _do():
            try:
                self.scheduler.trigger_daily()
                logger.info("手动日报生成完成")
            except Exception as e:
                logger.error(f"手动生成失败: {e}")
        threading.Thread(target=_do, daemon=True).start()

    def _open_memory(self, icon, item) -> None:
        """打开记忆目录"""
        path = self.config.memory_path
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(str(path))

    def _quit(self, icon, item) -> None:
        """退出程序"""
        logger.info("正在退出...")
        icon.stop()
        if self._on_quit:
            self._on_quit()

    def run(self) -> None:
        """运行托盘图标（阻塞主线程）"""
        self._icon = pystray.Icon(
            name="DailyLens",
            icon=_create_icon_image("green"),
            title="DailyLens - 电脑活动记录器",
            menu=self._build_menu(),
        )
        self._icon.run()

    def stop(self) -> None:
        """停止托盘图标"""
        if self._icon:
            self._icon.stop()
