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

# 黑名单：这些应用的活动不记录（模糊匹配）
IGNORED_APPS = {
    "coodesker",        # 酷呆桌面整理
    "searchhost",       # Windows 搜索
    "startmenuexperiencehost",  # 开始菜单
    "shellexperiencehost",      # Shell 体验
    "lockapp",          # 锁屏
    "textinputhost",    # 输入法
    "ctfmon",           # 输入法
    "runtimebroker",    # Windows 运行时
    "applicationframehost",  # UWP 应用框架
    "systemsettings",   # 系统设置
    "windowsinternal",  # Windows 内部组件
    "fontdrvhost",      # 字体驱动
    "sihost",           # Shell 基础设施
    "dwm",              # 桌面窗口管理器
    "explorer",         # 文件资源管理器
}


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

    # 黑名单检查：进程名包含关键词即忽略（模糊匹配）
    if app:
        app_lower = app.lower().replace(".exe", "")
        for ignored in IGNORED_APPS:
            ignored_clean = ignored.lower().replace(".exe", "")
            if ignored_clean in app_lower:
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
