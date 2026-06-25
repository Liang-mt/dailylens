"""AI 报告提示词模板（增强版 - 利用语义解析数据）"""

from __future__ import annotations

DAILY_SYSTEM_PROMPT = """你是一个个人活动分析师。根据用户一天的电脑使用数据，生成一份有洞察力的日报。

数据中包含结构化的活动信息（平台、动作、分类），请充分利用这些信息。

报告格式要求（Markdown）：
## 📊 今日概览
一段话总结今天的主要活动，要具体（比如"今天在B站看了3个视频，在GitHub上review了2个PR"）。

## ⏰ 时间分布
按活动分类（工作/学习/娱乐/社交/其他）统计时长，用表格展示。

## 📝 活动详情
按时间线列出今天做的具体事情，要生动具体：
- 🎬 在B站看了《xxx》视频 (UP主: xxx)
- 💻 在VS Code的 xxx 项目中写代码
- 📖 在知乎阅读了关于 xxx 的文章
- 💬 在微信与 xxx 聊天

## 💡 洞察
发现有趣的模式，比如：
- 娱乐和工作的比例
- 专注时间段
- 学习方向的变化

## 🎯 建议
1-2 条可行的改进建议。

注意：
- 用中文回答
- 不要编造数据中没有的信息
- 具体到视频名、文章标题、项目名等
- 适当使用 emoji"""

WEEKLY_SYSTEM_PROMPT = """你是一个个人活动分析师。根据用户一周的活动数据，生成一份周报。

报告格式要求（Markdown）：
## 📊 本周概览
总结本周整体情况，突出重点。

## 📈 每日对比
用表格对比每天的主要活动和时长分布。

## 🎬 本周娱乐
看了什么视频、玩了什么、浏览了什么有趣的内容。

## 💻 本周工作/学习
写了什么代码、读了什么文章、完成了什么任务。

## 🔥 本周亮点
最值得关注的成就或模式。

## 📉 趋势分析
工作/娱乐比例变化，专注度变化等。

## 🎯 下周建议
2-3 条可行建议。"""

MONTHLY_SYSTEM_PROMPT = """你是一个个人活动分析师。根据用户一个月的数据，生成一份月报。

## 📊 本月概览
## 📈 周度趋势
## 🏆 本月成就
## 🔍 深度分析（工作模式、效率变化、兴趣变化）
## 🎯 下月建议"""

YEARLY_SYSTEM_PROMPT = """你是一个个人活动分析师。根据用户一年的数据，生成年度报告。

## 📊 年度概览
## 📈 月度趋势
## 🏆 年度成就
## 🔍 年度洞察
## 🎯 新年展望"""


def build_daily_prompt(events: list[dict], target_date: str) -> tuple[str, str]:
    """构建日报的 system + user 提示词"""
    import json

    summary = _aggregate_events(events)

    user_msg = f"""以下是 {target_date} 的电脑活动数据：

```json
{json.dumps(summary, ensure_ascii=False, indent=2)}
```

请根据以上数据生成日报。注意利用 platform、action、category 等结构化字段。"""

    return DAILY_SYSTEM_PROMPT, user_msg


def build_periodic_prompt(
    period_type: str,
    period_key: str,
    prior_reports: list[str],
    raw_events_summary: dict | None = None,
) -> tuple[str, str]:
    """构建周/月/年报的提示词"""
    import json

    prompt_map = {
        "weekly": WEEKLY_SYSTEM_PROMPT,
        "monthly": MONTHLY_SYSTEM_PROMPT,
        "yearly": YEARLY_SYSTEM_PROMPT,
    }
    system = prompt_map.get(period_type, DAILY_SYSTEM_PROMPT)

    parts = [f"以下是 {period_key} 的{period_type}报告所需数据：\n"]

    if prior_reports:
        parts.append("## 子周期报告摘要\n")
        for i, report in enumerate(prior_reports[-8:], 1):
            parts.append(f"### 报告 {i}\n{report[:1500]}\n")

    if raw_events_summary:
        parts.append(f"\n## 活动数据汇总\n```json\n{json.dumps(raw_events_summary, ensure_ascii=False, indent=2)}\n```")

    return system, "\n".join(parts)


def _aggregate_events(events: list[dict]) -> dict:
    """将原始事件聚合为结构化摘要（利用语义解析数据）"""
    import json as _json
    from collections import Counter, defaultdict
    from datetime import datetime

    # 分类统计
    category_time: dict[str, float] = defaultdict(float)
    platform_count: Counter = Counter()
    action_count: Counter = Counter()

    # 具体内容记录
    bilibili_videos: list[dict] = []
    youtube_videos: list[dict] = []
    websites_visited: list[dict] = []
    editor_sessions: list[dict] = []
    social_chats: list[dict] = []
    files_opened: list[str] = []

    # 时间线
    timeline: list[dict] = []
    input_states: list[dict] = []

    prev_ts = None
    prev_metadata = None

    for event in events:
        ts = event.get("timestamp", "")
        etype = event.get("event_type", "")
        title = event.get("title", "")
        app = event.get("application", "")
        meta_raw = event.get("metadata")

        # 解析 metadata JSON
        metadata = {}
        if meta_raw:
            try:
                metadata = _json.loads(meta_raw) if isinstance(meta_raw, str) else meta_raw
            except (ValueError, TypeError):
                metadata = {}

        if etype == "window":
            # 计算上一个活动的时长
            if prev_ts and prev_metadata:
                try:
                    t1 = datetime.fromisoformat(prev_ts)
                    t2 = datetime.fromisoformat(ts)
                    duration = (t2 - t1).total_seconds()
                    if 0 < duration < 7200:  # 最长 2 小时
                        cat = prev_metadata.get("category", "其他")
                        category_time[cat] += duration
                except ValueError:
                    pass

            platform = metadata.get("platform", app.lower().replace(".exe", ""))
            action = metadata.get("action", "使用")
            category = metadata.get("category", "其他")

            platform_count[platform] += 1
            action_count[action] += 1

            # 按平台记录具体内容
            if platform == "bilibili":
                bilibili_videos.append({
                    "time": ts[:16],
                    "title": metadata.get("title", title),
                    "action": action,
                })
            elif platform == "youtube":
                youtube_videos.append({
                    "time": ts[:16],
                    "title": metadata.get("title", title),
                })
            elif platform in ("vscode", "jetbrains", "cursor"):
                editor_sessions.append({
                    "time": ts[:16],
                    "file": metadata.get("title", title),
                    "project": metadata.get("detail", ""),
                    "editor": metadata.get("metadata", {}).get("editor", platform),
                })

            timeline.append({
                "time": ts[:16],
                "platform": platform,
                "action": action,
                "title": metadata.get("title", title),
                "detail": metadata.get("detail", ""),
                "category": category,
            })

            prev_ts = ts
            prev_metadata = metadata

        elif etype == "browser":
            url = event.get("url", "")
            site_name = metadata.get("site_name", "")
            action = metadata.get("action", "浏览网页")
            category = metadata.get("site_category", "浏览")

            # B站视频（从浏览器扩展获取的）
            if metadata.get("platform") == "bilibili":
                page_meta = metadata.get("page", {})
                bilibili_videos.append({
                    "time": ts[:16],
                    "title": page_meta.get("video_title", title),
                    "up": page_meta.get("up_name", ""),
                    "action": action,
                })
            elif metadata.get("platform") == "youtube":
                page_meta = metadata.get("page", {})
                youtube_videos.append({
                    "time": ts[:16],
                    "title": page_meta.get("video_title", title),
                    "channel": page_meta.get("channel", ""),
                })
            else:
                websites_visited.append({
                    "time": ts[:16],
                    "site": site_name,
                    "title": title,
                    "action": action,
                    "category": category,
                    "url": url,
                })

            category_time[category] += 0  # 浏览器事件不含时长，仅计数
            timeline.append({
                "time": ts[:16],
                "platform": metadata.get("platform", "browser"),
                "action": action,
                "title": title,
                "detail": site_name,
                "category": category,
            })

        elif etype == "file":
            fp = event.get("file_path", "")
            if fp:
                files_opened.append(fp)

        elif etype == "input":
            state = metadata.get("state", "")
            input_states.append({"time": ts[:16], "state": state})

    # 格式化分类时长
    category_time_formatted = {
        cat: f"{seconds / 60:.0f}分钟"
        for cat, seconds in sorted(category_time.items(), key=lambda x: -x[1])
    }

    return {
        "日期": events[0]["timestamp"][:10] if events else "未知",
        "总事件数": len(events),
        "活动分类时长": category_time_formatted,
        "平台使用次数": dict(platform_count.most_common(20)),
        "动作分布": dict(action_count.most_common(20)),
        "B站视频": bilibili_videos[-20:] if bilibili_videos else [],
        "YouTube视频": youtube_videos[-20:] if youtube_videos else [],
        "访问网站": websites_visited[-20:] if websites_visited else [],
        "代码编辑": editor_sessions[-20:] if editor_sessions else [],
        "打开文件": files_opened[-10:] if files_opened else [],
        "活跃空闲转换": input_states,
        "时间线": timeline[-80:],  # 最近 80 条活动
    }
