"""YAML 配置加载器，支持环境变量覆盖"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .constants import DEFAULT_CONFIG_PATH, DEFAULT_DB_PATH, DEFAULT_MEMORY_PATH


@dataclass(frozen=True)
class CollectorConfig:
    enabled: bool = True
    poll_interval: int = 2
    idle_threshold: int = 300
    port: int = 51827


@dataclass(frozen=True)
class AIConfig:
    provider: str = "openai"
    base_url: str = "https://api.deepseek.com/v1"
    api_key: str = ""
    model: str = "deepseek-chat"
    max_tokens: int = 2000


@dataclass(frozen=True)
class ScheduleConfig:
    daily_cron: str = "30 23 * * *"
    weekly_cron: str = "45 23 * * 0"
    monthly_cron: str = "50 23 L * *"
    yearly_cron: str = "55 23 31 12 *"


@dataclass(frozen=True)
class AppConfig:
    ai: AIConfig = field(default_factory=AIConfig)
    window: CollectorConfig = field(default_factory=CollectorConfig)
    input: CollectorConfig = field(default_factory=CollectorConfig)
    file: CollectorConfig = field(default_factory=CollectorConfig)
    browser: CollectorConfig = field(default_factory=CollectorConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    db_path: Path = field(default_factory=lambda: DEFAULT_DB_PATH)
    memory_path: Path = field(default_factory=lambda: DEFAULT_MEMORY_PATH)
    ignore_apps: frozenset = field(default_factory=frozenset)
    report_format: str = "text"  # "text" 或 "json"
    custom_categories: dict = field(default_factory=dict)
    web_dashboard: bool = True  # 是否启用 Web 仪表盘
    web_port: int = 51828       # Web 仪表盘端口


def load_config(path: Path | None = None) -> AppConfig:
    """加载配置文件，环境变量 DAILYLENS_AI_API_KEY 覆盖 api_key"""
    config_path = path or DEFAULT_CONFIG_PATH

    if config_path.exists():
        with open(config_path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
    else:
        raw = {}

    # AI 配置
    ai_raw = raw.get("ai", {})
    api_key = ai_raw.get("api_key", "") or os.environ.get("DAILYLENS_AI_API_KEY", "")
    ai = AIConfig(
        provider=ai_raw.get("provider", "openai"),
        base_url=ai_raw.get("base_url", "https://api.deepseek.com/v1"),
        api_key=api_key,
        model=ai_raw.get("model", "deepseek-chat"),
        max_tokens=ai_raw.get("max_tokens", 2000),
    )

    # 采集器配置
    coll_raw = raw.get("collectors", {})
    window_cfg = CollectorConfig(enabled=coll_raw.get("window", {}).get("enabled", True),
                                 poll_interval=coll_raw.get("window", {}).get("poll_interval", 2))
    input_cfg = CollectorConfig(enabled=coll_raw.get("input", {}).get("enabled", True),
                                idle_threshold=coll_raw.get("input", {}).get("idle_threshold", 300))
    file_cfg = CollectorConfig(enabled=coll_raw.get("file", {}).get("enabled", True),
                               poll_interval=coll_raw.get("file", {}).get("poll_interval", 60))
    browser_cfg = CollectorConfig(enabled=coll_raw.get("browser", {}).get("enabled", True),
                                  port=coll_raw.get("browser", {}).get("port", 51827))

    # 调度配置
    sched_raw = raw.get("schedule", {})
    schedule = ScheduleConfig(
        daily_cron=sched_raw.get("daily_cron", "30 23 * * *"),
        weekly_cron=sched_raw.get("weekly_cron", "45 23 * * 0"),
        monthly_cron=sched_raw.get("monthly_cron", "50 23 28-31 * *"),
        yearly_cron=sched_raw.get("yearly_cron", "55 23 31 12 *"),
    )

    # 存储路径
    stor_raw = raw.get("storage", {})
    db_path = Path(stor_raw.get("db_path", DEFAULT_DB_PATH))
    memory_path = Path(stor_raw.get("memory_path", DEFAULT_MEMORY_PATH))

    # 黑名单（保留原始值，窗口采集器做模糊匹配）
    ignore_list = raw.get("ignore_apps", [])
    ignore_apps = frozenset(app.lower().replace(".exe", "") for app in ignore_list)

    # 报告格式
    report_format = raw.get("report_format", "text")

    # 自定义分类（空值时默认为空字典）
    custom_categories = raw.get("custom_categories") or {}

    # Web 仪表盘
    web_dashboard = raw.get("web_dashboard", True)
    web_port = raw.get("web_port", 51828)

    return AppConfig(
        ai=ai,
        window=window_cfg,
        input=input_cfg,
        file=file_cfg,
        browser=browser_cfg,
        schedule=schedule,
        db_path=db_path,
        memory_path=memory_path,
        ignore_apps=ignore_apps,
        report_format=report_format,
        custom_categories=custom_categories,
        web_dashboard=web_dashboard,
        web_port=web_port,
    )
