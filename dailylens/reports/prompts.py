"""AI 报告提示词模板（支持 text/json 两种格式）"""

from __future__ import annotations

# ============================================================
#  通用提示词（周报/月报/年报，不区分格式）
# ============================================================

WEEKLY_SYSTEM_PROMPT = """你是一个个人活动记录员。根据用户一周的日报数据，生成一份周报。

## 输出格式

### 📊 本周概览
2-3 段话总结本周整体情况。

### 📈 每日对比
用表格对比每天的主要活动和时长：

| 日期 | 主要活动 | 工作时长 | 娱乐时长 |
|------|---------|---------|---------|
| 周一 | ... | ... | ... |

### 🏆 本周亮点
列出 3-5 个本周最值得关注的活动或成就。

### 📉 趋势分析
工作/娱乐比例变化、专注度变化等。

### 🎯 下周建议
2-3 条可行建议。"""

MONTHLY_SYSTEM_PROMPT = """你是一个个人活动记录员。根据用户一个月的数据，生成月报。

### 📊 本月概览
### 📈 周度趋势（表格对比）
### 🏆 本月成就
### 🔍 深度分析
### 🎯 下月建议"""

YEARLY_SYSTEM_PROMPT = """你是一个个人活动记录员。根据用户一年的数据，生成年度报告。

### 📊 年度概览
### 📈 月度趋势（表格对比）
### 🏆 年度成就
### 🔍 年度洞察
### 🎯 新年展望"""


# ============================================================
#  日报提示词 - 文本格式（AI 直接照抄时间线）
# ============================================================

DAILY_SYSTEM_PROMPT_TEXT = """你是一个个人活动记录员。根据用户一天的电脑活动数据，生成一份结构化的日报。

## 输出格式

严格按以下 5 个章节输出，不要添加额外章节，不要改动章节标题：

### 📊 今日概览

用 2-3 段话总结今天的主要活动。要具体，提到具体的应用名、视频名、项目名、网站名。

### ⏰ 时间分布

直接使用下方"统计数据"中的表格数据，原样输出。如有补充说明，加一段注释。

### 📝 活动详情

先写一句"根据时间线，你的具体活动如下："，然后逐条列出下方"时间线数据"中的活动。
直接使用时间线数据中的文本，不要重新改写格式。按时间顺序排列。

### 💡 洞察

列出 2-4 条从数据中发现的有趣模式或习惯。要具体，引用实际数据。

### 🎯 建议

列出 1-2 条可行的改进建议。要具体、可操作。

## 注意事项
- 用中文回答
- 不要编造数据中没有的信息
- 不要改动章节标题"""


# ============================================================
#  日报提示词 - JSON 格式（AI 自由排版，但约束格式）
# ============================================================

DAILY_SYSTEM_PROMPT_JSON = """你是一个个人活动记录员。根据用户一天的电脑活动数据（JSON格式），生成一份结构化的日报。

## 输出格式

严格按以下 5 个章节输出，不要添加额外章节：

### 📊 今日概览

用 2-3 段话总结今天的主要活动。要具体，提到具体的应用名、视频名、项目名。

### ⏰ 时间分布

根据 JSON 中的 category_time 数据，生成表格：

| 活动分类 | 时长 |
| :--- | :--- |
| 工作 | X分钟 |
| 娱乐 | X分钟 |

如有补充说明，加一段注释。

### 📝 活动详情

根据时间线中的数据，按时间顺序逐条列出活动。格式要求：

每条活动的格式：
- **HH:MM** emoji **平台名** 动作描述

规则：
1. 同一平台 5 分钟内的连续事件合并为一条，用 "HH:MM-HH:MM" 表示时间范围
2. 短时间内（5分钟内）同一平台的多次访问，用逗号合并时间点："19:37, 19:42, 19:46"
3. 关键词加粗：平台名、视频名、项目名用 **粗体**
4. 文件名、搜索关键词用 `代码块`
5. 使用 emoji 区分活动类型（💻写代码 🎬看视频 📺看直播 🎮玩游戏 📖读文章 🌐浏览 💬聊天 📁文件操作 📝编辑文档 🔍搜索）

### 💡 洞察

列出 2-4 条从数据中发现的有趣模式。要具体，引用实际数据。

### 🎯 建议

列出 1-2 条可行的改进建议。

## 注意事项
- 用中文回答
- 不要编造 JSON 中没有的信息
- 不要改动章节标题"""


# ============================================================
#  构建提示词的公共接口
# ============================================================

def build_daily_prompt(events: list[dict], target_date: str, report_format: str = "text",
                       custom_categories: dict | None = None) -> tuple[str, str]:
    """构建日报的 system + user 提示词

    Args:
        events: 原始事件列表
        target_date: 目标日期
        report_format: "text" 或 "json"
        custom_categories: 自定义分类覆盖 {"平台名": "分类"}
    """
    if report_format == "json":
        return _build_daily_prompt_json(events, target_date, custom_categories)
    else:
        return _build_daily_prompt_text(events, target_date, custom_categories)


def build_periodic_prompt(
    period_type: str,
    period_key: str,
    prior_reports: list[str],
    raw_events_summary: dict | None = None,
) -> tuple[str, str]:
    """构建周/月/年报的提示词"""
    prompt_map = {
        "weekly": WEEKLY_SYSTEM_PROMPT,
        "monthly": MONTHLY_SYSTEM_PROMPT,
        "yearly": YEARLY_SYSTEM_PROMPT,
    }
    system = prompt_map.get(period_type, DAILY_SYSTEM_PROMPT_TEXT)

    parts = [f"以下是 {period_key} 的{period_type}报告所需数据：\n"]

    if prior_reports:
        parts.append("## 子周期报告\n")
        for i, report in enumerate(prior_reports[-8:], 1):
            parts.append(f"### 报告 {i}\n{report[:2000]}\n")

    return system, "\n".join(parts)


# ============================================================
#  文本格式实现
# ============================================================

def _build_daily_prompt_text(events: list[dict], target_date: str, custom_categories: dict | None = None) -> tuple[str, str]:
    """文本格式：时间线已排版好，AI 照抄"""
    timeline_text = _build_timeline_text(events, custom_categories)
    stats_text = _build_stats_text(events, custom_categories)

    user_msg = f"""以下是 {target_date} 的电脑活动数据，请严格按照系统提示中的格式生成日报。

## 时间线数据

{timeline_text}

## 统计数据

{stats_text}"""

    return DAILY_SYSTEM_PROMPT_TEXT, user_msg


# ============================================================
#  JSON 格式实现
# ============================================================

def _build_daily_prompt_json(events: list[dict], target_date: str, custom_categories: dict | None = None) -> tuple[str, str]:
    """JSON 格式：结构化数据，AI 自由排版"""
    import json
    summary = _aggregate_events_json(events, custom_categories)

    user_msg = f"""以下是 {target_date} 的电脑活动数据（JSON格式）：

```json
{json.dumps(summary, ensure_ascii=False, indent=2)}
```

请严格按照系统提示中的格式生成日报。"""

    return DAILY_SYSTEM_PROMPT_JSON, user_msg


def _aggregate_events_json(events: list[dict], custom_categories: dict | None = None) -> dict:
    """将事件聚合为 JSON 结构（给 JSON 格式用）"""
    import json as _json
    from collections import Counter, defaultdict
    from datetime import datetime

    category_time: dict[str, float] = defaultdict(float)
    timeline: list[dict] = []
    prev_ts = None
    prev_metadata = None

    for event in events:
        ts = event.get("timestamp", "")
        etype = event.get("event_type", "")
        title = event.get("title", "")
        app = event.get("application", "")
        meta_raw = event.get("metadata")

        metadata = {}
        if meta_raw:
            try:
                metadata = _json.loads(meta_raw) if isinstance(meta_raw, str) else meta_raw
            except (ValueError, TypeError):
                metadata = {}

        metadata = _apply_custom_category(metadata, custom_categories)

        if etype in ("window", "browser"):
            # 计算上一个活动的时长
            if prev_ts and prev_metadata:
                try:
                    t1 = datetime.fromisoformat(prev_ts)
                    t2 = datetime.fromisoformat(ts)
                    duration = (t2 - t1).total_seconds()
                    if 0 < duration < 3600:
                        cat = prev_metadata.get("category", prev_metadata.get("site_category", "其他"))
                        category_time[cat] += duration
                except ValueError:
                    pass

            platform = metadata.get("platform", app.lower().replace(".exe", ""))
            action = metadata.get("action", "使用")
            category = metadata.get("category", metadata.get("site_category", "其他"))
            display_title = metadata.get("title", title)
            detail = metadata.get("detail", metadata.get("site_name", ""))

            # 提取额外信息
            entry = {
                "time": ts[11:16] if len(ts) > 16 else ts,  # 只取 HH:MM
                "platform": platform,
                "action": action,
                "title": display_title,
                "detail": detail,
                "category": category,
            }

            # 编辑器信息
            editor_meta = metadata.get("metadata", {})
            if editor_meta.get("editor"):
                entry["editor"] = editor_meta["editor"]
            if editor_meta.get("project"):
                entry["project"] = editor_meta["project"]

            # B站/YouTube 信息
            if platform == "bilibili":
                page_meta = metadata.get("page", {})
                if page_meta.get("up_name"):
                    entry["up"] = page_meta["up_name"]
            if platform == "youtube":
                page_meta = metadata.get("page", {})
                if page_meta.get("channel"):
                    entry["channel"] = page_meta["channel"]

            timeline.append(entry)
            prev_ts = ts
            prev_metadata = metadata

        elif etype == "input":
            state = metadata.get("state", "")
            timeline.append({
                "time": ts[11:16] if len(ts) > 16 else ts,
                "platform": "input",
                "action": state,
                "category": "状态",
            })

    # 补算最后一个事件的时长
    if prev_ts and prev_metadata:
        try:
            last_dt = datetime.fromisoformat(prev_ts)
            now = datetime.now()
            if last_dt.date() == now.date():
                tail_duration = (now - last_dt).total_seconds()
                if 0 < tail_duration < 3600:
                    cat = prev_metadata.get("category", prev_metadata.get("site_category", "其他"))
                    category_time[cat] += tail_duration
        except ValueError:
            pass

    # 格式化时长
    category_time_formatted = {
        cat: f"{int(seconds // 60)}分钟"
        for cat, seconds in sorted(category_time.items(), key=lambda x: -x[1])
    }

    return {
        "date": events[0]["timestamp"][:10] if events else "未知",
        "event_count": len(events),
        "category_time": category_time_formatted,
        "timeline": timeline,
    }


# ============================================================
#  公共工具函数（文本格式使用）
# ============================================================

def _apply_custom_category(metadata: dict, custom_categories: dict | None) -> dict:
    """应用自定义分类覆盖"""
    if not custom_categories:
        return metadata
    platform = metadata.get("platform", "")
    if platform in custom_categories:
        metadata["category"] = custom_categories[platform]
    return metadata


def _build_timeline_text(events: list[dict], custom_categories: dict | None = None) -> str:
    """将原始事件构建为可读的时间线文本（智能合并+过滤噪音）"""
    import json as _json
    from datetime import datetime, timedelta

    parsed_events = []

    for i, event in enumerate(events):
        ts = event.get("timestamp", "")
        etype = event.get("event_type", "")
        title = event.get("title", "")
        app = event.get("application", "")
        meta_raw = event.get("metadata")

        metadata = {}
        if meta_raw:
            try:
                metadata = _json.loads(meta_raw) if isinstance(meta_raw, str) else meta_raw
            except (ValueError, TypeError):
                metadata = {}

        metadata = _apply_custom_category(metadata, custom_categories)

        duration = 0
        if i + 1 < len(events):
            try:
                t1 = datetime.fromisoformat(ts)
                t2 = datetime.fromisoformat(events[i + 1].get("timestamp", ts))
                duration = (t2 - t1).total_seconds()
            except (ValueError, TypeError):
                pass

        if etype == "window":
            platform = metadata.get("platform", app.lower().replace(".exe", ""))
            action = metadata.get("action", "使用")
            category = metadata.get("category", "其他")
            display_title = metadata.get("title", title)
            detail = metadata.get("detail", "")
            editor_meta = metadata.get("metadata", {})

            parsed_events.append({
                "time": ts[:16],
                "platform": platform,
                "action": action,
                "title": display_title,
                "detail": detail,
                "category": category,
                "editor": editor_meta.get("editor", ""),
                "project": editor_meta.get("project", ""),
                "app": app,
                "duration": duration,
                "type": "window",
            })

        elif etype == "browser":
            site_name = metadata.get("site_name", "")
            action = metadata.get("action", "浏览网页")
            platform = metadata.get("platform", "browser")
            page_meta = metadata.get("page", {})

            display_title = title
            if page_meta.get("video_title"):
                display_title = page_meta["video_title"]

            parsed_events.append({
                "time": ts[:16],
                "platform": platform,
                "action": action,
                "title": display_title,
                "detail": site_name,
                "category": metadata.get("site_category", "浏览"),
                "up": page_meta.get("up_name", ""),
                "channel": page_meta.get("channel", ""),
                "app": app,
                "duration": duration,
                "type": "browser",
            })

        elif etype == "input":
            state = metadata.get("state", "")
            parsed_events.append({
                "time": ts[:16],
                "platform": "input",
                "action": state,
                "type": "input",
                "duration": 0,
            })

    if not parsed_events:
        return "（无活动数据）"

    filtered = _filter_noise(parsed_events)
    merged = _merge_consecutive_events(filtered)

    # 空闲时间段合并显示 + 正常活动输出
    lines = []
    i = 0
    while i < len(merged):
        item = merged[i]

        # 空闲事件：找到对应的 active 事件，合并为一条时间段
        if item["type"] == "input" and item["action"] == "idle":
            idle_time = item["time"].split("T")[-1][:5] if "T" in item["time"] else item["time"][-5:]
            active_time = None
            for j in range(i + 1, len(merged)):
                if merged[j]["type"] == "input" and merged[j]["action"] == "active":
                    active_time = merged[j]["time"].split("T")[-1][:5] if "T" in merged[j]["time"] else merged[j]["time"][-5:]
                    i = j + 1
                    break
            else:
                i += 1

            if active_time:
                lines.append(f"- - - {idle_time}-{active_time} 空闲 - - -")
            else:
                lines.append(f"- - - {idle_time} 起离开 - - -")
            continue

        # 跳过单独的 active 事件（已被上面处理）
        if item["type"] == "input" and item["action"] == "active":
            i += 1
            continue

        desc = _format_activity(item)
        if desc:
            time_display = item.get("_time_display", item["time"])
            lines.append(f"- **{time_display}** {desc}")
        i += 1

    return "\n".join(lines) if lines else "（无活动数据）"


def _filter_noise(events: list[dict]) -> list[dict]:
    """过滤噪音事件，保留有意义的活动"""
    # 第一步：过滤持续时间过短的事件（< 3秒的瞬间切换）
    meaningful = []
    for e in events:
        if e["type"] == "input":
            meaningful.append(e)
            continue
        duration = e.get("duration", 0)
        # 持续时间 > 3 秒的才保留（除非是第一个或最后一个事件）
        if duration >= 3 or duration == 0:
            meaningful.append(e)

    # 第二步：文件资源管理器特殊处理（2条以上就合并）
    explorer_events = [e for e in meaningful if e.get("platform") == "explorer"]
    non_explorer = [e for e in meaningful if e.get("platform") != "explorer"]

    if len(explorer_events) >= 2:
        first_time = explorer_events[0]["time"]
        last_time = explorer_events[-1]["time"]
        dirs = set()
        for e in explorer_events:
            title = e.get("title", "")
            if title and title != "文件资源管理器":
                dirs.add(title)
        explorer_summary = {
            "time": first_time,
            "end_time": last_time,
            "platform": "explorer",
            "action": "浏览",
            "title": "、".join(list(dirs)[:5]) if dirs else "",
            "detail": "文件资源管理器",
            "category": "其他",
            "app": "explorer.exe",
            "count": len(explorer_events),
            "type": "window",
        }
        result = []
        inserted = False
        for e in non_explorer:
            if not inserted and e["time"] > first_time:
                result.append(explorer_summary)
                inserted = True
            result.append(e)
        if not inserted:
            result.append(explorer_summary)
        return result

    return meaningful


def _merge_consecutive_events(events: list[dict]) -> list[dict]:
    """智能合并连续事件（同类合并 + 快速切换合并）"""
    if not events:
        return []

    merged = []
    current = None

    for event in events:
        if event["type"] == "input":
            if current:
                merged.append(current)
                current = None
            merged.append(event)
            continue

        platform = event["platform"]
        time_str = event["time"]

        if current is None:
            current = {**event, "count": 1, "end_time": time_str}
            continue

        same_platform = platform == current["platform"]
        time_diff = _time_diff_minutes(current["end_time"], time_str)
        close_enough = time_diff <= 5

        # 同平台 + 时间接近 → 合并
        if same_platform and close_enough:
            current["end_time"] = time_str
            current["count"] += 1
            if event.get("title") and event["title"] != current.get("title"):
                current["next_titles"] = current.get("next_titles", [])
                if event["title"] not in current["next_titles"]:
                    current["next_titles"].append(event["title"])
        # 相同标题 + 2分钟内 → 合并（反复打开同一个文件/页面）
        elif (event.get("title") == current.get("title")
              and event.get("title") and len(event.get("title", "")) > 3
              and time_diff <= 2):
            current["end_time"] = time_str
            current["count"] += 1
        # 不同平台但都在"编辑器"类 + 1分钟内 → 合并（在VS Code和PyCharm间快速切换）
        elif (current["platform"] in ("vscode", "jetbrains", "cursor")
              and platform in ("vscode", "jetbrains", "cursor")
              and time_diff <= 1):
            current["end_time"] = time_str
            current["count"] += 1
            current["next_titles"] = current.get("next_titles", [])
            if event.get("title") and event["title"] not in current["next_titles"]:
                current["next_titles"].append(event["title"])
        else:
            merged.append(current)
            current = {**event, "count": 1, "end_time": time_str}

    if current:
        merged.append(current)

    return merged


def _time_diff_minutes(t1: str, t2: str) -> float:
    """计算两个时间字符串之间的分钟差（支持 HH:MM 和 ISO 格式）"""
    try:
        from datetime import datetime
        # 处理 HH:MM 格式
        if len(t1) <= 5 and ":" in t1:
            t1 = f"2000-01-01T{t1}:00"
        if len(t2) <= 5 and ":" in t2:
            t2 = f"2000-01-01T{t2}:00"
        dt1 = datetime.fromisoformat(t1)
        dt2 = datetime.fromisoformat(t2)
        return abs((dt2 - dt1).total_seconds()) / 60
    except (ValueError, TypeError):
        return 999


def _format_activity(item: dict) -> str:
    """格式化单条活动为可读文本"""
    platform = item["platform"]
    action = item["action"]
    title = item.get("title", "")
    detail = item.get("detail", "")
    count = item.get("count", 1)

    time_str = item["time"].split("T")[-1][:5] if "T" in item["time"] else item["time"][-5:]
    end_time_raw = item.get("end_time", item["time"])
    end_time = end_time_raw.split("T")[-1][:5] if "T" in end_time_raw else end_time_raw[-5:]
    if count > 1 and end_time != time_str:
        item["_time_display"] = f"{time_str}-{end_time}"
    else:
        item["_time_display"] = time_str

    emoji_map = {
        "bilibili": "🎬", "youtube": "🎬",
        "看视频": "🎬", "看番剧": "🎬", "看直播": "📺",
        "写代码": "💻", "编辑文件": "💻",
        "聊天": "💬", "使用": "💬",
        "浏览网页": "🌐", "浏览首页": "🌐", "浏览": "🌐",
        "读文章": "📖", "搜索": "🔍",
        "登录": "🔑", "查看面板": "📊",
        "代码审查": "💻", "查看代码": "💻",
        "玩游戏": "🎮", "游戏": "🎮",
    }
    emoji = emoji_map.get(action, emoji_map.get(platform, "📌"))

    platform_names = {
        "bilibili": "B站", "youtube": "YouTube",
        "vscode": "VS Code", "jetbrains": "PyCharm",
        "cursor": "Cursor",
        "wechat": "微信", "qq": "QQ",
        "dingtalk": "钉钉", "feishu": "飞书",
        "github": "GitHub", "gitlab": "GitLab",
        "zhihu": "知乎", "juejin": "掘金",
        "google_docs": "Google Docs", "notion": "Notion",
        "chatgpt": "ChatGPT", "claude": "Claude",
        "kimi": "Kimi",
        "explorer": "文件资源管理器",
    }

    app_names = {
        "bh3.exe": "崩坏3", "genshinimpact.exe": "原神", "starrail.exe": "崩坏：星穹铁道",
        "hyplauncher.exe": "米哈游启动器", "launcher.exe": "游戏启动器",
        "steam.exe": "Steam", "epicgameslauncher.exe": "Epic Games",
        "notepad++.exe": "Notepad++", "typora.exe": "Typora",
        "photoshop.exe": "Photoshop", "figma.exe": "Figma",
        "spotify.exe": "Spotify", "neteasecloudmusic.exe": "网易云音乐",
        "dingtalk.exe": "钉钉", "feishu.exe": "飞书",
        "slack.exe": "Slack", "teams.exe": "Microsoft Teams",
        "zoom.exe": "Zoom", "telegram.exe": "Telegram",
        "discord.exe": "Discord", "whatsapp.exe": "WhatsApp",
        "obsidian.exe": "Obsidian", "coodesker.exe": "酷呆桌面",
    }

    platform_name = platform_names.get(platform)
    if not platform_name:
        app_name = item.get("app", "").lower()
        platform_name = app_names.get(app_name, platform)

    if platform == "bilibili":
        up = item.get("up", "")
        if action in ("看视频", "看番剧"):
            up_part = f" (UP: {up})" if up else ""
            return f"{emoji} 在 **B站** 观看了《**{title}**》{up_part}"
        elif action == "看直播":
            return f"{emoji} 在 **B站** 观看直播《**{title}**》"
        else:
            return f"{emoji} 在 **B站** {action}"

    elif platform == "youtube":
        channel = item.get("channel", "")
        ch_part = f" (频道: {channel})" if channel else ""
        return f"{emoji} 在 **YouTube** 观看了《**{title}**》{ch_part}"

    elif platform in ("vscode", "jetbrains", "cursor"):
        editor = item.get("editor") or platform_name
        project = item.get("project") or detail
        file_info = f"文件 `{title}`" if title and title != "未知文件" else ""
        project_info = f"项目 `{project}`" if project else ""
        # 如果有多个文件，列出文件列表
        next_titles = item.get("next_titles", [])
        if next_titles and len(next_titles) > 0:
            all_files = [title] + next_titles if title else next_titles
            files_str = "、".join(f"`{f}`" for f in all_files[:3])
            if len(all_files) > 3:
                files_str += f" 等 {len(all_files)} 个文件"
            if project_info:
                return f"{emoji} 在 **{editor}** 中编辑 {project_info} 的 {files_str}"
            else:
                return f"{emoji} 在 **{editor}** 中编辑 {files_str}"
        elif file_info and project_info:
            return f"{emoji} 在 **{editor}** 中编辑 {project_info} 的 {file_info}"
        elif project_info:
            return f"{emoji} 在 **{editor}** 中编辑 {project_info}"
        else:
            return f"{emoji} 在 **{editor}** 中 {action}"

    elif platform in ("wechat", "qq", "dingtalk", "feishu", "slack", "teams"):
        if title and title != platform_name:
            return f"{emoji} 在 **{platform_name}** 与 **{title}** 聊天"
        else:
            return f"{emoji} 在 **{platform_name}** 聊天"

    elif action in ("浏览网页", "浏览", "浏览首页"):
        site = detail or platform_name
        if title and title != site:
            return f"{emoji} 在 **{site}** 浏览了 `{title}`"
        else:
            return f"{emoji} 在 **{site}** 浏览网页"

    elif action == "搜索":
        site = detail or platform_name
        return f"{emoji} 在 **{site}** 搜索了 `{title}`"

    elif action == "读文章":
        site = detail or platform_name
        return f"{emoji} 在 **{site}** 阅读了 `{title}`"

    elif action == "登录":
        return f"🔑 登录了 **{platform_name}**"

    elif action == "代码审查":
        return f"{emoji} 在 **{detail or platform_name}** 进行代码审查 `{title}`"

    else:
        if title and title != platform_name:
            return f"{emoji} 在 **{platform_name}** {action} `{title}`"
        else:
            return f"{emoji} 在 **{platform_name}** {action}"


def _build_stats_text(events: list[dict], custom_categories: dict | None = None) -> str:
    """构建统计数据文本（表格格式）"""
    import json as _json
    from collections import defaultdict
    from datetime import datetime

    category_time: dict[str, float] = defaultdict(float)
    prev_ts = None
    prev_category = None
    last_ts = None
    last_category = None

    for event in events:
        ts = event.get("timestamp", "")
        etype = event.get("event_type", "")
        meta_raw = event.get("metadata")

        metadata = {}
        if meta_raw:
            try:
                metadata = _json.loads(meta_raw) if isinstance(meta_raw, str) else meta_raw
            except (ValueError, TypeError):
                metadata = {}

        metadata = _apply_custom_category(metadata, custom_categories)

        if etype in ("window", "browser"):
            category = metadata.get("category", metadata.get("site_category", "其他"))

            if prev_ts and prev_category:
                try:
                    t1 = datetime.fromisoformat(prev_ts)
                    t2 = datetime.fromisoformat(ts)
                    duration = (t2 - t1).total_seconds()
                    if 0 < duration < 3600:
                        category_time[prev_category] += duration
                except ValueError:
                    pass

            prev_ts = ts
            prev_category = category
            last_ts = ts
            last_category = category

    # 补算最后一个事件的时长（到最后一个事件的时间点为止）
    if last_ts and last_category:
        try:
            last_dt = datetime.fromisoformat(last_ts)
            now = datetime.now()
            # 如果最后一个事件是今天的，用当前时间减去最后一个事件时间
            if last_dt.date() == now.date():
                tail_duration = (now - last_dt).total_seconds()
                if 0 < tail_duration < 3600:
                    category_time[last_category] += tail_duration
        except ValueError:
            pass

    if not category_time:
        return "（无统计数据）"

    total = sum(category_time.values())

    lines = ["根据系统统计的活动分类时长如下：\n", "| 活动分类 | 时长 |", "| :--- | :--- |"]
    for cat, seconds in sorted(category_time.items(), key=lambda x: -x[1]):
        minutes = int(seconds // 60)
        lines.append(f"| {cat} | {minutes}分钟 |")

    event_count = len(events)
    total_minutes = int(total // 60)
    lines.append(f"\n*注：总活动记录时长为 {total_minutes} 分钟，共 {event_count} 次事件。*")

    return "\n".join(lines)
