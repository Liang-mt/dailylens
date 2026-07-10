"""浏览器历史采集器：定期读取 Chrome/Edge 历史记录，补全漏掉的 URL"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from .base import BaseCollector
from .. import db, constants

logger = logging.getLogger(__name__)

# Chrome/Edge 历史数据库路径
BROWSER_HISTORY_PATHS = {
    "chrome": Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "User Data" / "Default" / "History",
    "edge": Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Edge" / "User Data" / "Default" / "History",
}

# 已知网站分类（与 browser.py 一致）
SITE_CATEGORIES = {
    "bilibili.com": ("B站", "娱乐"),
    "youtube.com": ("YouTube", "娱乐"),
    "github.com": ("GitHub", "工作"),
    "gitlab.com": ("GitLab", "工作"),
    "stackoverflow.com": ("Stack Overflow", "学习"),
    "juejin.cn": ("掘金", "学习"),
    "csdn.net": ("CSDN", "学习"),
    "zhihu.com": ("知乎", "学习"),
    "jianshu.com": ("简书", "学习"),
    "medium.com": ("Medium", "学习"),
    "dev.to": ("Dev.to", "学习"),
    "docs.google.com": ("Google Docs", "工作"),
    "notion.so": ("Notion", "工作"),
    "feishu.cn": ("飞书", "工作"),
    "yuque.com": ("语雀", "工作"),
    "taobao.com": ("淘宝", "购物"),
    "jd.com": ("京东", "购物"),
    "douyin.com": ("抖音", "娱乐"),
    "weibo.com": ("微博", "社交"),
    "twitter.com": ("Twitter", "社交"),
    "x.com": ("X", "社交"),
    "reddit.com": ("Reddit", "社交"),
    "v2ex.com": ("V2EX", "社交"),
    "chat.openai.com": ("ChatGPT", "AI"),
    "claude.ai": ("Claude", "AI"),
    "kimi.moonshot.cn": ("Kimi", "AI"),
}


class BrowserHistoryCollector(BaseCollector):
    """定期读取浏览器历史，补全浏览器扩展漏掉的 URL"""

    def __init__(self, db_path: Path, config):
        super().__init__(db_path, config)
        self._last_sync_time = datetime.now() - timedelta(hours=1)

    def _get_site_info(self, url: str) -> tuple[str, str]:
        """从 URL 提取网站名和分类"""
        try:
            from urllib.parse import urlparse
            hostname = urlparse(url).hostname or ""
            hostname = hostname.replace("www.", "")
            for domain, (name, category) in SITE_CATEGORIES.items():
                if domain in hostname:
                    return name, category
            return hostname, "浏览"
        except Exception:
            return "未知", "浏览"

    def _read_browser_history(self, browser_name: str, history_path: Path) -> list[dict]:
        """读取浏览器历史数据库"""
        if not history_path.exists():
            return []

        try:
            # 复制数据库文件（Chrome 会锁定原文件）
            with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
                tmp_path = tmp.name
            shutil.copy2(str(history_path), tmp_path)

            conn = sqlite3.connect(tmp_path)
            cursor = conn.execute(
                """SELECT url, title, last_visit_time
                   FROM urls
                   WHERE last_visit_time > ?
                   ORDER BY last_visit_time DESC
                   LIMIT 100""",
                (self._last_sync_time,)
            )

            results = []
            for row in cursor.fetchall():
                url, title, visit_time = row
                # Chrome 时间戳是微秒，从 1601-01-01 开始
                # 转换为 Unix 时间戳
                try:
                    ts = datetime(1601, 1, 1) + timedelta(microseconds=visit_time)
                    results.append({
                        "url": url,
                        "title": title or "",
                        "timestamp": ts.isoformat(),
                        "browser": browser_name,
                    })
                except (ValueError, OverflowError):
                    continue

            conn.close()
            os.unlink(tmp_path)
            return results

        except Exception as e:
            logger.debug(f"读取 {browser_name} 历史失败: {e}")
            return []

    def _run(self) -> None:
        poll_sec = 300  # 每 5 分钟同步一次

        while not self._stop_event.is_set():
            try:
                for browser_name, history_path in BROWSER_HISTORY_PATHS.items():
                    if not history_path.exists():
                        continue

                    entries = self._read_browser_history(browser_name, history_path)
                    new_count = 0

                    for entry in entries:
                        site_name, category = self._get_site_info(entry["url"])

                        db.insert_event(
                            db_path=self.db_path,
                            event_type=constants.EVENT_BROWSER,
                            application=browser_name,
                            title=entry["title"],
                            url=entry["url"],
                            metadata={
                                "site_name": site_name,
                                "site_category": category,
                                "platform": browser_name,
                                "action": "浏览网页",
                                "source": "history_sync",  # 标记来源
                            },
                        )
                        new_count += 1

                    if new_count > 0:
                        logger.info(f"从 {browser_name} 历史同步了 {new_count} 条记录")
                        self._last_sync_time = datetime.now()

            except Exception as e:
                logger.error(f"浏览器历史同步失败: {e}")

            self._stop_event.wait(poll_sec)
