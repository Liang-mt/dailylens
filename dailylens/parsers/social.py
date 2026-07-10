"""社交/通讯软件窗口标题解析器

支持：微信、QQ、Telegram、Discord、Slack、飞书、钉钉
"""

from __future__ import annotations
import re
from typing import Optional
from .base import BaseParser, ParsedActivity

SOCIAL_APPS = {
    "wechat": ("微信", "社交"),
    "weixin": ("微信", "社交"),
    "qq": ("QQ", "社交"),
    "telegram": ("Telegram", "社交"),
    "discord": ("Discord", "社交"),
    "slack": ("Slack", "工作"),
    "dingtalk": ("钉钉", "工作"),
    "dingtalkclient": ("钉钉", "工作"),
    "lark": ("飞书", "工作"),
    "feishu": ("飞书", "工作"),
    "teams": ("Microsoft Teams", "工作"),
    "whatsapp": ("WhatsApp", "社交"),
    "skype": ("Skype", "社交"),
    "zoom": ("Zoom", "会议"),
    "zoomit": ("Zoom", "会议"),
}


class SocialParser(BaseParser):
    @staticmethod
    def match(app: str, title: str, url: str = "") -> bool:
        app_lower = app.lower().replace(".exe", "").replace(" ", "")
        return app_lower in SOCIAL_APPS

    @staticmethod
    def parse(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
        if not SocialParser.match(app, title, url):
            return None

        app_lower = app.lower().replace(".exe", "").replace(" ", "")
        app_name, category = SOCIAL_APPS.get(app_lower, (app, "社交"))

        # 微信: "微信" 或 "微信 - 聊天对象名"
        # QQ: "QQ" 或 "群名/好友名"
        # 通常标题就是应用名或聊天对象

        # 判断是在聊天还是只是挂着
        chat_target = ""
        action = "使用"

        if title and title != app_name and title != f"{app_name} ":
            clean = title
            # 去掉常见后缀（如 "xxx - 微信"）
            for suffix in [f" - {app_name}", f" | {app_name}", app_name]:
                if clean.endswith(suffix):
                    clean = clean[:-len(suffix)].strip()

            # 去掉常见前缀（如 "微信 - xxx"）
            for prefix in [f"{app_name} - ", f"{app_name}-", f"{app_name} | "]:
                if clean.startswith(prefix):
                    clean = clean[len(prefix):].strip()

            if clean and clean != app_name:
                chat_target = clean
                action = "聊天"

        return ParsedActivity(
            platform=app_name,
            action=action,
            title=chat_target or app_name,
            detail=app_name,
            category=category,
            url=url,
            metadata={"chat_target": chat_target} if chat_target else {},
        )
