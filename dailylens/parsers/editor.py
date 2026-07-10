"""代码编辑器窗口标题解析器（增强版）

支持：
  - VS Code: "filename.ext - project - Visual Studio Code"
  - JetBrains: "project - filename.ext - IntelliJ IDEA"
  - Sublime: "filename.ext - Sublime Text"
  - Notepad++: "filename.ext - Notepad++"
  - Cursor: "filename.ext - project - Cursor"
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
        "windsurf": "Windsurf",
        "zed": "Zed",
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

        # VS Code / Cursor / Windsurf / Zed: "filename.ext - project - Editor"
        # 或: "filename.ext - project-name (Workspace) - Editor"
        # 或: "filename.ext - ~/path/to/project - Editor"
        if app_clean in ("code", "cursor", "windsurf", "zed"):
            parts = [p.strip() for p in title.split(" - ")]
            # 去掉末尾的编辑器名
            if parts and any(ed.lower() in parts[-1].lower() for ed in ["visual studio code", "cursor", "windsurf", "zed"]):
                parts = parts[:-1]

            filename = parts[0] if parts else ""
            project = parts[1] if len(parts) > 1 else ""

            # 检测未保存标记
            unsaved = filename.startswith("●") or filename.startswith("*")
            filename = filename.lstrip("●* ").strip()

            # 清理项目名（去掉 Workspace 标记和路径）
            project = re.sub(r'\s*\(Workspace\)\s*', '', project).strip()
            # 如果项目名是路径，只取最后一段
            if "/" in project or "\\" in project:
                project = project.rstrip("/\\").split("/")[-1].split("\\")[-1]

            return ParsedActivity(
                platform="vscode",
                action="写代码",
                title=filename or "未知文件",
                detail=project or editor_name,
                category="工作",
                url=url,
                metadata={"editor": editor_name, "project": project, "unsaved": unsaved},
            )

        # JetBrains: "project - filename.ext - IDE Name" 或 "filename.ext - project - IDE Name"
        if app_clean in ("idea64", "idea", "pycharm64", "pycharm", "webstorm64",
                         "webstorm", "goland64", "goland", "clion64", "clion", "rider64", "rider"):
            parts = [p.strip() for p in title.split(" - ")]

            # 去掉末尾的 IDE 名
            if parts and editor_name.lower() in parts[-1].lower():
                parts = parts[:-1]

            if len(parts) >= 2:
                # 判断哪个是文件名，哪个是项目名
                # 文件名通常包含 . 和扩展名
                if "." in parts[0] and not "." in parts[1]:
                    filename = parts[0]
                    project = parts[1]
                elif "." in parts[1] and not "." in parts[0]:
                    filename = parts[1]
                    project = parts[0]
                else:
                    # 默认第一个是文件名，第二个是项目名
                    filename = parts[0]
                    project = parts[1]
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
