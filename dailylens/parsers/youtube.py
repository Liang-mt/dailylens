"""YouTube 窗口标题解析器

YouTube 窗口标题格式：
  - 视频: "Video Title - YouTube"
  - 频道: "Channel Name - YouTube"
  - 首页: "YouTube"
  - 搜索: "query - YouTube Search"
"""

from __future__ import annotations
import re
from typing import Optional
from .base import BaseParser, ParsedActivity


class YouTubeParser(BaseParser):
    @staticmethod
    def match(app: str, title: str, url: str = "") -> bool:
        return "youtube" in title.lower() or "youtube" in app.lower()

    @staticmethod
    def parse(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
        if not YouTubeParser.match(app, title, url):
            return None

        clean = re.sub(r'\s*[-–|]?\s*YouTube\s*$', '', title, flags=re.IGNORECASE).strip()

        # 搜索
        if "Search" in title or "搜索" in title:
            query = re.sub(r'\s*[-–]?\s*(YouTube\s+)?Search$', '', clean, flags=re.IGNORECASE).strip()
            return ParsedActivity(
                platform="youtube",
                action="搜索",
                title=query,
                detail="YouTube",
                category="娱乐",
                url=url,
            )

        # 首页
        if not clean or clean == "YouTube":
            return ParsedActivity(
                platform="youtube",
                action="浏览首页",
                title="YouTube 首页",
                detail="YouTube",
                category="娱乐",
                url=url,
            )

        # 视频（默认）
        return ParsedActivity(
            platform="youtube",
            action="看视频",
            title=clean,
            detail="YouTube",
            category="娱乐",
            url=url,
        )
