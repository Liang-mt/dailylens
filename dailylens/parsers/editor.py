"""代码编辑器窗口标题解析器

支持：
  - VS Code: "filename.ext - project - Visual Studio Code"
  - JetBrains: "project - filename.ext - IntelliJ IDEA"
  - Sublime: "filename.ext - Sublime Text"
  - Notepad++: "filename.ext - Notepad++"
"""

from __future__ import annotations
import re
from typing import Optional
from .base import BaseParser, ParsedActivity


class EditorParser(BaseParser):
    EDITORS = {
        "code": "VS Code",
        "visual studio code": "VS Code",
        "idea64": "IntelliJ IDEA",
        "idea": "IntelliJ IDEA",
        "pycharm64": "PyCharm",
        "pycharm": "PyCharm",
        "webstorm64": "WebStorm",
        "webstorm": "WebStorm",
        "goland64": "GoLand",
        "goland": "GoLand",
        "clion64": "CLion",
        "clion": "CLion",
        "rider64": "Rider",
        "rider": "Rider",
        "sublime_text": "Sublime Text",
        "notepad++": "Notepad++",
        "cursor": "Cursor",
    }

    @staticmethod
    def match(app: str, title: str, url: str = "") -> bool:
        app_lower = app.lower().replace(".exe", "")
        return app_lower in EditorParser.EDITORS

    @staticmethod
    def parse(app: str, title: str, url: str = "") -> Optional[ParsedActivity]:
        if not EditorParser.match(app, title, url):
            return None

        app_clean = app.lower().replace(".exe", "")
        editor_name = EditorParser.EDITORS.get(app_clean, app)

        # VS Code: "filename.ext - project - Visual Studio Code"
        # 或: "filename.ext - project-name (Workspace) - Visual Studio Code"
        if "visual studio code" in title.lower() or "code" == app_clean:
            parts = [p.strip() for p in title.split(" - ")]
            # 去掉末尾的 "Visual Studio Code"
            if parts and "visual studio code" in parts[-1].lower():
                parts = parts[:-1]

            filename = parts[0] if parts else ""
            project = parts[1] if len(parts) > 1 else ""

            # 检测是否有未保存标记
            unsaved = filename.startswith("●") or filename.startswith("*")
            filename = filename.lstrip("●* ").strip()

            return ParsedActivity(
                platform="vscode",
                action="写代码",
                title=filename or "未知文件",
                detail=project or editor_name,
                category="工作",
                url=url,
                metadata={"editor": editor_name, "project": project, "unsaved": unsaved},
            )

        # JetBrains: "project - filename.ext - IDE Name"
        if app_clean in ("idea64", "idea", "pycharm64", "pycharm", "webstorm64",
                         "webstorm", "goland64", "goland", "clion64", "clion", "rider64", "rider"):
            parts = [p.strip() for p in title.split(" - ")]
            if len(parts) >= 2:
                project = parts[0]
                filename = parts[1]
            else:
                project = ""
                filename = parts[0] if parts else ""

            return ParsedActivity(
                platform="jetbrains",
                action="写代码",
                title=filename or "未知文件",
                detail=project or editor_name,
                category="工作",
                url=url,
                metadata={"editor": editor_name, "project": project},
            )

        # Cursor
        if app_clean == "cursor":
            parts = [p.strip() for p in title.split(" - ")]
            filename = parts[0] if parts else ""
            project = parts[1] if len(parts) > 1 else ""
            return ParsedActivity(
                platform="cursor",
                action="写代码",
                title=filename or "未知文件",
                detail=project or "Cursor",
                category="工作",
                url=url,
                metadata={"editor": "Cursor", "project": project},
            )

        # 其他编辑器: 通用处理
        return ParsedActivity(
            platform=editor_name.lower().replace(" ", "_"),
            action="编辑文件",
            title=title,
            detail=editor_name,
            category="工作",
            url=url,
            metadata={"editor": editor_name},
        )
