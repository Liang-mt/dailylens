"""应用生命周期管理器：启动/停止所有组件（带容错和自动重启）"""

from __future__ import annotations

import logging
import logging.handlers
import signal
import sys
import threading
import time
from pathlib import Path

from .config import load_config, AppConfig
from .db import init_db, close_connection, cleanup_old_events, vacuum_db
from .collectors import WindowCollector, InputCollector, FileCollector, BrowserServer, BrowserHistoryCollector
from .reports import ReportGenerator, ReportScheduler
from .memory import MemoryWriter
from .tray import TrayIcon
from .web import WebDashboard

logger = logging.getLogger(__name__)


class DailyLensApp:
    """DailyLens 应用主类，管理所有组件的生命周期"""

    def __init__(self, config_path: Path | None = None):
        self.config: AppConfig = load_config(config_path)
        self._collectors = []
        self._scheduler: ReportScheduler | None = None
        self._tray: TrayIcon | None = None
        self._watchdog_stop = threading.Event()
        self._setup_logging()

    def _setup_logging(self) -> None:
        """配置日志系统（带轮转，最大 5MB，保留 3 个备份）"""
        formatter = logging.Formatter(
            "%(asctime)s [%(name)s] %(levelname)s: %(message)s"
        )

        # 控制台
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(formatter)

        # 文件（轮转）
        file_handler = logging.handlers.RotatingFileHandler(
            "dailylens.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)

        logging.basicConfig(level=logging.INFO, handlers=[console, file_handler])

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

        if self.config.browser.enabled:
            browser_server = BrowserServer(self.config.db_path, self.config.browser)
            self._collectors.append(browser_server)
            # 浏览器历史补全（每 5 分钟同步一次 Chrome/Edge 历史）
            self._collectors.append(BrowserHistoryCollector(self.config.db_path, self.config.browser))

        # 注入依赖：让输入采集器通知窗口采集器空闲状态
        window_collector = next((c for c in self._collectors if isinstance(c, WindowCollector)), None)
        input_collector = next((c for c in self._collectors if isinstance(c, InputCollector)), None)
        if window_collector and input_collector:
            input_collector.set_window_collector(window_collector)

        for c in self._collectors:
            c.start()

        # 3. 初始化报告系统
        generator = ReportGenerator(self.config)
        writer = MemoryWriter(self.config.memory_path)
        self._scheduler = ReportScheduler(self.config, generator, writer)
        self._scheduler.start()

        # 4. 启动 Web 仪表盘（可选）
        self._web_dashboard = None
        if self.config.web_dashboard:
            self._web_dashboard = WebDashboard(self.config)
            self._web_dashboard.start(self.config.web_port)
            logger.info(f"Web 仪表盘: http://127.0.0.1:{self.config.web_port}")

        # 5. 启动看门狗线程（监控采集器健康，自动重启 + 定期清理数据）
        watchdog = threading.Thread(target=self._watchdog, daemon=True, name="Watchdog")
        watchdog.start()

        # 5. 注册信号处理
        signal.signal(signal.SIGINT, lambda *_: self._shutdown())
        signal.signal(signal.SIGTERM, lambda *_: self._shutdown())

        # 6. 启动系统托盘（阻塞主线程）
        self._tray = TrayIcon(
            config=self.config,
            collectors=self._collectors,
            scheduler=self._scheduler,
            on_quit=self._shutdown,
        )

        # 注入通知回调：让调度器和输入采集器能通过托盘发通知
        self._scheduler.set_notify_callback(self._tray.notify)
        if input_collector:
            input_collector.set_tray(self._tray)

        logger.info("DailyLens 已就绪，托盘图标已显示")
        self._tray.run()

    def _watchdog(self) -> None:
        """看门狗：每 30 秒检查采集器，每天清理一次旧数据"""
        cleanup_done_today = None

        while not self._watchdog_stop.is_set():
            self._watchdog_stop.wait(30)
            if self._watchdog_stop.is_set():
                break

            # 检查采集器健康
            for c in self._collectors:
                if not c.is_running:
                    logger.warning(f"{c.__class__.__name__} 已停止，正在重启...")
                    try:
                        c._stop_event.clear()
                        c.start()
                        logger.info(f"{c.__class__.__name__} 重启成功")
                    except Exception as e:
                        logger.error(f"{c.__class__.__name__} 重启失败: {e}")

            # 每天清理一次旧数据（保留 30 天）
            from datetime import date
            today = date.today()
            if cleanup_done_today != today:
                try:
                    deleted = cleanup_old_events(self.config.db_path, keep_days=30)
                    if deleted > 1000:
                        vacuum_db(self.config.db_path)
                    cleanup_done_today = today
                except Exception as e:
                    logger.error(f"数据清理失败: {e}")

    def _shutdown(self) -> None:
        """优雅关闭所有组件（带容错）"""
        logger.info("正在关闭...")
        self._watchdog_stop.set()

        if self._scheduler:
            try:
                self._scheduler.stop()
            except Exception as e:
                logger.error(f"停止调度器失败: {e}")

        if self._web_dashboard:
            try:
                self._web_dashboard.stop()
            except Exception:
                pass

        for c in self._collectors:
            try:
                c.stop()
            except Exception as e:
                logger.error(f"停止 {c.__class__.__name__} 失败: {e}")

        # 关闭数据库连接
        try:
            close_connection()
        except Exception:
            pass

        logger.info("DailyLens 已退出")
