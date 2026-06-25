"""B站 (Bilibili) 窗口标题解析器

B站窗口标题格式：
  - 视频: "视频标题_Bilibili" 或 "视频标题_哔哩哔哩"
  - 番剧: "番剧名 第X话_哔哩哔哩"
  - 直播: "直播间标题_哔哩哔哩直播"
  - 动态: "动态_哔哩哔哩"
  - 首页: "哔哩哔哩 (゜-゜)つロ 干杯~-bilibili"
"""

from __future__ import annotations
import re
from typing import Optional
from .base import BaseParser, ParsedActivity


class BilibiliParser(BaseParser):
    BILIBILI_KEYWORDS = ["bilibili", "哔哩哔哩", "b站", "bili"]

    @staticmethod
    def match(app: str, title: str, url: str = "") -> bool:
        title_lower = title.lower()
        app_lower = app.lower()
        return any(
            kw in title_lower or kw in app_lower
            for kw in BilibiliParser.BILIBILI_KEYWORDS
        )

    @staticmethod
    def parse(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
        if not BilibiliParser.match(app, title, url):
            return None

        # 去掉 B站 后缀
        clean = re.sub(r'[_\-–|]?\s*(bilibili|哔哩哔哩).*$', '', title, flags=re.IGNORECASE).strip()

        # 直播间
        if "直播" in title:
            room_name = clean or title
            return ParsedActivity(
                platform="bilibili",
                action="看直播",
                title=room_name,
                detail="B站直播",
                category="娱乐",
                url=url,
            )

        # 动态页
        if clean in ("动态", "个人空间", "消息", "创作中心"):
            return ParsedActivity(
                platform="bilibili",
                action="浏览",
                title=f"B站{clean}",
                detail="哔哩哔哩",
                category="娱乐",
                url=url,
            )

        # 首页
        if not clean or "干杯" in title or "首页" in clean:
            return ParsedActivity(
                platform="bilibili",
                action="浏览首页",
                title="B站首页",
                detail="哔哩哔哩",
                category="娱乐",
                url=url,
            )

        # 搜索结果页
        search_match = re.search(r'(.+?)_搜索', clean)
        if search_match:
            keyword = search_match.group(1)
            return ParsedActivity(
                platform="bilibili",
                action="搜索",
                title=keyword,
                detail="B站搜索",
                category="娱乐",
                url=url,
            )

        # 视频/番剧（默认）
        # 尝试提取集数信息
        episode_match = re.search(r'(.+?)\s*第(\d+)[话集期]', clean)
        if episode_match:
            anime_name = episode_match.group(1).strip()
            episode = episode_match.group(2)
            return ParsedActivity(
                platform="bilibili",
                action="看番剧",
                title=f"{anime_name} 第{episode}话",
                detail="哔哩哔哩",
                category="娱乐",
                url=url,
                metadata={"type": "anime", "episode": episode},
            )

        # 普通视频
        return ParsedActivity(
            platform="bilibili",
            action="看视频",
            title=clean,
            detail="哔哩哔哩",
            category="娱乐",
            url=url,
            metadata={"type": "video"},
        )
