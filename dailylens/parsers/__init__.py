"""平台特定的窗口标题/URL 解析器，提取语义信息"""

from .bilibili import BilibiliParser
from .youtube import YouTubeParser
from .editor import EditorParser
from .browser import BrowserParser
from .social import SocialParser
from .dispatcher import parse_activity, ParsedActivity

__all__ = [
    "BilibiliParser",
    "YouTubeParser",
    "EditorParser",
    "BrowserParser",
    "SocialParser",
    "parse_activity",
    "ParsedActivity",
]
