"""系统托盘图标：状态显示 + 菜单控制 + 通知（增强版）"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import date, datetime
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

    def notify(self, title: str, message: str) -> None:
        """弹出系统通知"""
        if self._icon:
            try:
                self._icon.notify(message, title)
            except Exception as e:
                logger.debug(f"通知失败: {e}")

    def _get_status_text(self) -> str:
        """获取当前状态文本"""
        try:
            stats = db.get_daily_stats(self.config.db_path)
            total = sum(stats.values())
        except Exception:
            total = 0
        status = "暂停中" if self._paused else "运行中"
        return f"DailyLens [{status}] | 今日事件: {total}"

    def _get_today_stats_text(self) -> str:
        """获取今日统计摘要（用于菜单显示）"""
        try:
            stats = db.get_daily_stats(self.config.db_path)
            if not stats:
                return "今日暂无数据"
            parts = []
            emoji_map = {"window": "窗口", "input": "输入", "file": "文件", "browser": "浏览器"}
            for etype, count in stats.items():
                name = emoji_map.get(etype, etype)
                parts.append(f"{name}: {count}")
            return " | ".join(parts)
        except Exception:
            return "获取失败"

    def _build_menu(self) -> pystray.Menu:
        """构建右键菜单"""
        return pystray.Menu(
            pystray.MenuItem(self._get_status_text(), None, enabled=False),
            pystray.MenuItem(self._get_today_stats_text(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "恢复采集" if self._paused else "暂停采集",
                self._toggle_pause,
            ),
            pystray.MenuItem("立即生成日报", self._generate_now),
            pystray.MenuItem("添加手动记录", self._add_manual_event),
            pystray.MenuItem("查看今日报告", self._view_today),
            pystray.MenuItem("打开记忆目录", self._open_memory),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._quit),
        )

    def _toggle_pause(self, icon, item) -> None:
        """切换暂停/恢复"""
        try:
            self._paused = not self._paused
            for c in self.collectors:
                try:
                    if self._paused:
                        c.stop()
                    else:
                        c.start()
                except Exception as e:
                    logger.error(f"切换采集器状态失败: {e}")
            icon.icon = _create_icon_image("yellow" if self._paused else "green")
            icon.menu = self._build_menu()
            logger.info("采集已" + ("暂停" if self._paused else "恢复"))
        except Exception as e:
            logger.error(f"切换暂停失败: {e}")

    def _generate_now(self, icon, item) -> None:
        """手动触发日报生成"""
        def _do():
            try:
                content = self.scheduler.trigger_daily()
                if content:
                    self.notify("DailyLens", "日报生成完成！点击查看")
                logger.info("手动日报生成完成")
            except Exception as e:
                logger.error(f"手动生成失败: {e}")
                self.notify("DailyLens", f"日报生成失败: {e}")
        threading.Thread(target=_do, daemon=True).start()

    def _view_today(self, icon, item) -> None:
        """查看今天的日报"""
        try:
            today = date.today()
            year = today.strftime("%Y")
            month = today.strftime("%m")
            filename = f"{today.isoformat()}.md"
            path = self.config.memory_path / "daily" / year / month / filename
            if path.exists():
                os.startfile(str(path))
            else:
                self.notify("DailyLens", "今日报告尚未生成")
        except Exception as e:
            logger.error(f"打开报告失败: {e}")

    def _open_memory(self, icon, item) -> None:
        """打开记忆目录"""
        try:
            path = self.config.memory_path
            path.mkdir(parents=True, exist_ok=True)
            os.startfile(str(path))
        except Exception as e:
            logger.error(f"打开目录失败: {e}")

    def _add_manual_event(self, icon, item) -> None:
        """手动添加事件记录"""
        def _do():
            try:
                import tkinter as tk
                from tkinter import simpledialog
                root = tk.Tk()
                root.withdraw()  # 隐藏主窗口

                # 输入活动内容
                content = simpledialog.askstring(
                    "DailyLens - 添加记录",
                    "请输入你刚才做了什么：\n（如：开会、打电话、看手机、吃饭等）",
                    parent=root,
                )
                if content:
                    from .. import db, constants
                    db.insert_event(
                        db_path=self.config.db_path,
                        event_type=constants.EVENT_WINDOW,
                        application="manual",
                        title=content,
                        metadata={
                            "platform": "manual",
                            "action": "手动记录",
                            "title": content,
                            "detail": "手动添加",
                            "category": "其他",
                        },
                    )
                    logger.info(f"手动记录已添加: {content}")
                    self.notify("DailyLens", f"已记录: {content}")

                root.destroy()
            except Exception as e:
                logger.error(f"手动记录失败: {e}")
        threading.Thread(target=_do, daemon=True).start()

    def _quit(self, icon, item) -> None:
        """退出程序"""
        logger.info("正在退出...")
        try:
            icon.stop()
        except Exception:
            pass
        if self._on_quit:
            try:
                self._on_quit()
            except Exception as e:
                logger.error(f"关闭失败: {e}")

    def run(self) -> None:
        """运行托盘图标（阻塞主线程）"""
        self._icon = pystray.Icon(
            name="DailyLens",
            icon=_create_icon_image("green"),
            title="DailyLens - 电脑活动记录器",
            menu=self._build_menu(),
        )
        try:
            self._icon.run()
        except Exception as e:
            logger.error(f"托盘图标异常退出: {e}")
        finally:
            logger.warning("托盘已退出，触发关闭")
            if self._on_quit:
                try:
                    self._on_quit()
                except Exception:
                    pass

    def stop(self) -> None:
        """停止托盘图标"""
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
