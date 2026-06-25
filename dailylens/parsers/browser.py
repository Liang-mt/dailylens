"""浏览器窗口标题解析器（通用）

当浏览器扩展未启用时，从窗口标题提取信息。
支持 Chrome / Edge / Firefox / Brave 等。

窗口标题格式通常是: "页面标题 - 网站名" 或直接 "页面标题"
"""

from __future__ import annotations
import re
from typing import Optional
from .base import BaseParser, ParsedActivity

# 已知网站的域名 → 名称映射
KNOWN_SITES = {
    "github.com": ("GitHub", "工作"),
    "gitlab.com": ("GitLab", "工作"),
    "stackoverflow.com": ("Stack Overflow", "学习"),
    "stackexchange.com": ("Stack Exchange", "学习"),
    "juejin.cn": ("掘金", "学习"),
    "csdn.net": ("CSDN", "学习"),
    "zhihu.com": ("知乎", "学习"),
    "jianshu.com": ("简书", "学习"),
    "segmentfault.com": ("思否", "学习"),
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
    "x.com": ("X (Twitter)", "社交"),
    "reddit.com": ("Reddit", "社交"),
    "v2ex.com": ("V2EX", "社交"),
    "mail.google.com": ("Gmail", "邮件"),
    "outlook.live.com": ("Outlook", "邮件"),
    "translate.google.com": ("Google 翻译", "工具"),
    "chat.openai.com": ("ChatGPT", "AI"),
    "chatgpt.com": ("ChatGPT", "AI"),
    "claude.ai": ("Claude", "AI"),
    "gemini.google.com": ("Gemini", "AI"),
    "kimi.moonshot.cn": ("Kimi", "AI"),
    "tongyi.aliyun.com": ("通义千问", "AI"),
    "doubao.com": ("豆包", "AI"),
}


class BrowserParser(BaseParser):
    BROWSER_APPS = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi",
                    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"}

    @staticmethod
    def match(app: str, title: str, url: str = "") -> bool:
        app_lower = app.lower().replace(".exe", "")
        return app_lower in BrowserParser.BROWSER_APPS

    @staticmethod
    def parse(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
        if not BrowserParser.match(app, title, url):
            return None

        # 去掉浏览器名后缀
        clean = title
        for suffix in [" - Google Chrome", " - Microsoft Edge", " - Firefox",
                       " - Brave", " - Opera", " - Vivaldi"]:
            if clean.endswith(suffix):
                clean = clean[:-len(suffix)].strip()
                break

        # 如果有 URL，尝试从 URL 判断网站
        site_name = ""
        category = "浏览"
        if url:
            for domain, (name, cat) in KNOWN_SITES.items():
                if domain in url:
                    site_name = name
                    category = cat
                    break

        # 从标题解析 "页面标题 - 网站名"
        if " - " in clean and not site_name:
            parts = clean.split(" - ")
            if len(parts) == 2:
                page_title = parts[0].strip()
                site_name = parts[1].strip()
            else:
                page_title = clean
        else:
            page_title = clean

        return ParsedActivity(
            platform=site_name.lower().replace(" ", "_") if site_name else "browser",
            action=_infer_action(page_title, url),
            title=page_title,
            detail=site_name or "浏览器",
            category=category,
            url=url,
        )


def _infer_action(title: str, url: str) -> str:
    """根据标题和 URL 推断用户行为"""
    title_lower = title.lower()
    url_lower = url.lower()

    if any(kw in url_lower for kw in ["youtube.com/watch", "bilibili.com/video"]):
        return "看视频"
    if any(kw in title_lower for kw in ["登录", "login", "sign in"]):
        return "登录"
    if any(kw in title_lower for kw in ["搜索", "search", "results"]):
        return "搜索"
    if any(kw in url_lower for kw in ["/article", "/post", "/blog", "/docs", "/wiki"]):
        return "读文章"
    if any(kw in title_lower for kw in ["dashboard", "面板", "控制台"]):
        return "查看面板"
    return "浏览网页"
