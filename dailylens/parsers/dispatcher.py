"""解析调度器：根据应用名和窗口标题自动选择合适的解析器"""

from __future__ import annotations
from typing import Optional

from .base import ParsedActivity
from .bilibili import BilibiliParser
from .youtube import YouTubeParser
from .editor import EditorParser
from .browser import BrowserParser
from .social import SocialParser

# 解析器优先级列表（先匹配的优先）
PARSERS = [
    BilibiliParser,   # B站优先于通用浏览器
    YouTubeParser,    # YouTube 优先于通用浏览器
    SocialParser,     # 社交软件
    EditorParser,     # 代码编辑器
    BrowserParser,    # 通用浏览器（兜底）
]


def parse_activity(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
    """根据应用名和窗口标题，自动选择解析器提取结构化活动信息

    Args:
        app: 进程名，如 "chrome.exe", "Code.exe", "wechat.exe"
        title: 窗口标题
        url: 浏览器 URL（可选，来自浏览器扩展）

    Returns:
        ParsedActivity 或 None（所有解析器都不匹配时）
    """
    if not title:
        return None

    for parser in PARSERS:
        if parser.match(app, title, url):
            result = parser.parse(app, title, url)
            if result:
                return result

    # 兜底：通用解析
    return ParsedActivity(
        platform=app.lower().replace(".exe", "").replace(" ", "_") if app else "unknown",
        action="使用",
        title=title,
        detail=app or "",
        category="其他",
        url=url,
    )
