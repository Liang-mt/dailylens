"""B站 (Bilibili) 窗口标题解析器（增强版）

B站窗口标题格式：
  - 视频: "视频标题_Bilibili" 或 "视频标题_哔哩哔哩"
  - 番剧: "番剧名 第X集_哔哩哔哩" 或 "番剧名 - 第X话_哔哩哔哩"
  - 直播: "直播间标题_哔哩哔哩直播"
  - 动态: "动态_哔哩哔哩"
  - 首页: "哔哩哔哩 (゜-゜)つロ 干杯~-bilibili"
  - 搜索: "搜索词 - 搜索结果_哔哩哔哩"
  - 专栏: "文章标题_哔哩哔哩专栏"
  - 番剧详情: "番剧名_哔哩哔哩"
  - 用户空间: "用户名的个人空间_哔哩哔哩"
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

        # 专栏文章
        if "专栏" in title:
            article_title = clean.replace("专栏", "").strip()
            return ParsedActivity(
                platform="bilibili",
                action="读文章",
                title=article_title or clean,
                detail="B站专栏",
                category="学习",
                url=url,
            )

        # 搜索结果页
        search_match = re.search(r'(.+?)\s*[-–]\s*搜索', clean)
        if search_match:
            keyword = search_match.group(1).strip()
            return ParsedActivity(
                platform="bilibili",
                action="搜索",
                title=keyword,
                detail="B站搜索",
                category="娱乐",
                url=url,
            )

        # 用户空间
        space_match = re.search(r'(.+?)的个人空间', clean)
        if space_match:
            username = space_match.group(1).strip()
            return ParsedActivity(
                platform="bilibili",
                action="浏览",
                title=f"{username}的个人空间",
                detail="哔哩哔哩",
                category="娱乐",
                url=url,
            )

        # 动态/消息/创作中心
        if clean in ("动态", "个人空间", "消息", "创作中心", "稍后再看", "收藏", "历史"):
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

        # 番剧/电视剧/电影（含集数信息）
        # 格式: "番剧名 第X话" / "番剧名 - 第X集" / "番剧名 第X话 标题"
        episode_match = re.search(r'(.+?)\s*(?:第(\d+)[话集季期部]|EP(\d+))', clean)
        if episode_match:
            anime_name = episode_match.group(1).strip()
            episode = episode_match.group(2) or episode_match.group(3)
            # 获取集数后面的副标题
            ep_end = episode_match.end()
            subtitle = clean[ep_end:].strip().lstrip(" -–—").strip()
            full_title = f"{anime_name} 第{episode}话"
            if subtitle:
                full_title += f" {subtitle}"
            return ParsedActivity(
                platform="bilibili",
                action="看番剧",
                title=full_title,
                detail="哔哩哔哩",
                category="娱乐",
                url=url,
                metadata={"type": "anime", "name": anime_name, "episode": episode},
            )

        # 番剧详情页（没有集数，可能是番剧主页）
        # 通过 URL 判断: bilibili.com/bangumi/
        if url and "bangumi" in url:
            return ParsedActivity(
                platform="bilibili",
                action="浏览番剧",
                title=clean,
                detail="哔哩哔哩",
                category="娱乐",
                url=url,
            )

        # 普通视频（默认）
        return ParsedActivity(
            platform="bilibili",
            action="看视频",
            title=clean,
            detail="哔哩哔哩",
            category="娱乐",
            url=url,
            metadata={"type": "video"},
        )
