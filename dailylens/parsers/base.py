"""解析器基类"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ParsedActivity:
    """解析后的结构化活动信息"""
    platform: str          # 平台: bilibili, youtube, vscode, chrome, ...
    action: str            # 动作: 看视频, 读文章, 写代码, 聊天, ...
    title: str             # 主标题: 视频名 / 文章标题 / 文件名
    detail: str = ""       # 详情: UP主 / 网站名 / 项目名
    category: str = ""     # 分类: 娱乐, 学习, 工作, 社交, ...
    url: str = ""          # 关联 URL (如有)
    metadata: dict = None  # 额外元数据

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> dict:
        return {
            "platform": self.platform,
            "action": self.action,
            "title": self.title,
            "detail": self.detail,
            "category": self.category,
            "url": self.url,
            "metadata": self.metadata,
        }

    def summary(self) -> str:
        """生成人类可读的一句话摘要"""
        parts = [self.action]
        if self.detail:
            parts.append(f"({self.detail})")
        parts.append(self.title)
        return " ".join(parts)


class BaseParser:
    """解析器基类"""

    @staticmethod
    def match(app: str, title: str, url: str = "") -> bool:
        """判断是否匹配此解析器"""
        return False

    @staticmethod
    def parse(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
        """解析窗口标题，返回结构化信息"""
        return None
