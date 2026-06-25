"""应用生命周期管理器：启动/停止所有组件"""

from __future__ import annotations

import logging
import signal
import sys
from pathlib import Path

from .config import load_config, AppConfig
from .db import init_db
from .collectors import WindowCollector, InputCollector, FileCollector, BrowserServer
from .reports import ReportGenerator, ReportScheduler
from .memory import MemoryWriter
from .tray import TrayIcon

logger = logging.getLogger(__name__)


class DailyLensApp:
    """DailyLens 应用主类，管理所有组件的生命周期"""

    def __init__(self, config_path: Path | None = None):
        self.config: AppConfig = load_config(config_path)
        self._collectors = []
        self._scheduler: ReportScheduler | None = None
        self._tray: TrayIcon | None = None
        self._setup_logging()

    def _setup_logging(self) -> None:
        """配置日志系统"""
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler("dailylens.log", encoding="utf-8"),
            ],
        )

    def run(self) -> None:
        """启动应用（阻塞主线程）"""
        logger.info("DailyLens 启动中...")

        # 1. 初始化数据库
        init_db(self.config.db_path)
        logger.info(f"数据库: {self.config.db_path}")

        # 2. 启动采集器
        if self.config.window.enabled:
            self._collectors.append(WindowCollector(self.config.db_path, self.config.window))
        if self.config.input.enabled:
            self._collectors.append(InputCollector(self.config.db_path, self.config.input))
        if self.config.file.enabled:
            self._collectors.append(FileCollector(self.config.db_path, self.config.file))

        # 浏览器服务
        browser_server = None
        if self.config.browser.enabled:
            browser_server = BrowserServer(self.config.db_path, self.config.browser)
            self._collectors.append(browser_server)

        for c in self._collectors:
            c.start()

        # 3. 初始化报告系统
        generator = ReportGenerator(self.config)
        writer = MemoryWriter(self.config.memory_path)
        self._scheduler = ReportScheduler(self.config, generator, writer)
        self._scheduler.start()

        # 4. 注册信号处理
        signal.signal(signal.SIGINT, lambda *_: self._shutdown())
        signal.signal(signal.SIGTERM, lambda *_: self._shutdown())

        # 5. 启动系统托盘（阻塞主线程）
        self._tray = TrayIcon(
            config=self.config,
            collectors=self._collectors,
            scheduler=self._scheduler,
            on_quit=self._shutdown,
        )

        logger.info("DailyLens 已就绪，托盘图标已显示")
        self._tray.run()

    def _shutdown(self) -> None:
        """优雅关闭所有组件"""
        logger.info("正在关闭...")
        if self._scheduler:
            self._scheduler.stop()
        for c in self._collectors:
            c.stop()
        logger.info("DailyLens 已退出")
