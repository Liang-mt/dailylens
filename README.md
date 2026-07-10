# DailyLens 🔍

自动记录电脑活动，每日生成智能报告。

## 功能一览

| 功能 | 说明 |
|------|------|
| 窗口采集 | 记录前台窗口标题和应用名，每 2 秒轮询，空闲时自动降频 |
| 语义解析 | 自动识别 B站/YouTube/VS Code/微信等 20+ 平台，提取视频名、项目名、聊天对象 |
| 输入监测 | 记录活跃/空闲状态转换，不记录按键内容，保护隐私 |
| 文件追踪 | 记录最近打开的文件 |
| 浏览器记录 | 浏览器扩展记录 URL、视频标题、UP主；历史记录补全漏掉的 URL |
| AI 日报 | 每晚 23:30 自动生成日报，支持 MiMo / DeepSeek / OpenAI |
| 周期报告 | 自动生成周报、月报、年报，逐级聚合 |
| 系统托盘 | 暂停/恢复、立即生成、查看报告、今日统计、手动添加记录 |
| 通知提醒 | 报告生成后弹出系统通知，番茄钟提醒休息 |
| Web 仪表盘 | 浏览器访问 http://127.0.0.1:51828 查看统计和报告 |
| 多显示器 | 记录窗口所在的显示器编号 |
| 黑名单 | 屏蔽不需要记录的应用（模糊匹配，配置文件管理） |
| 分类自定义 | 自定义应用分类（如把 B站 从"娱乐"改成"学习"） |

## 快速开始

### 1. 安装

```bash
cd dailylens
pip install -e .
```

### 2. 配置 API Key

编辑 `config/default.yaml`，填写 `api_key`：

```yaml
ai:
  base_url: "https://token-plan-cn.xiaomimimo.com/v1"
  api_key: "你的API Key"       # 必填，没有 Key 无法启动
  model: "mimo-v2.5-pro"
```

或用环境变量（优先级更高）：

```bash
set DAILYLENS_AI_API_KEY=你的API Key
```

### 3. 启动

```bash
python -m dailylens
```

启动后系统托盘出现绿色圆点图标，表示正在采集。

### 4. 安装浏览器扩展（可选）

1. 打开 Chrome/Edge，进入 `chrome://extensions/`
2. 开启"开发者模式"
3. 点击"加载已解压的扩展程序"
4. 选择 `browser_extension/` 目录

## 语义解析支持

| 平台 | 窗口标题示例 | 解析结果 |
|------|-------------|---------|
| B站视频 | `周杰伦MV_Bilibili` | 🎬 看视频: 周杰伦MV |
| B站番剧 | `凡人修仙传 第177话_哔哩哔哩` | 🎬 看番剧: 凡人修仙传 第177话 |
| B站直播 | `直播间_哔哩哔哩直播` | 📺 看直播 |
| B站专栏 | `Python教程_哔哩哔哩专栏` | 📖 读文章 |
| YouTube | `Video Title - YouTube` | 🎬 看视频: Video Title |
| VS Code | `main.py - dailylens - Visual Studio Code` | 💻 写代码: main.py (dailylens) |
| PyCharm | `dailylens - default.yaml - PyCharm` | 💻 写代码: default.yaml |
| 微信 | `微信 - 张三` | 💬 聊天: 张三 |
| 知乎 | `问题 - 知乎` | 🌐 浏览 (学习) |
| GitHub | `PR #123 - GitHub` | 🌐 浏览 (工作) |
| 崩坏3 | `崩坏3` | 🎮 玩游戏 |
| 手动记录 | 托盘添加 | 📝 手动记录 |

## 配置说明

完整配置见 `config/default.yaml`：

```yaml
report_format: text          # text 或 json
web_dashboard: true          # 启用 Web 仪表盘
web_port: 51828              # 仪表盘端口

ai:
  base_url: "https://token-plan-cn.xiaomimimo.com/v1"
  api_key: ""
  model: "mimo-v2.5-pro"
  max_tokens: 50000

collectors:
  window:
    enabled: true
    poll_interval: 2
  input:
    enabled: true
    idle_threshold: 300
  file:
    enabled: true
    poll_interval: 60
  browser:
    enabled: true
    port: 51827

schedule:
  daily_cron: "30 23 * * *"
  weekly_cron: "45 23 * * 0"
  monthly_cron: "50 23 28-31 * *"
  yearly_cron: "55 23 31 12 *"

storage:
  db_path: "data/dailylens.db"
  memory_path: "memory"

ignore_apps:
  - coodesker
  - explorer
  # ... 更多见配置文件

custom_categories:
  # bilibili: 学习
  # zhihu: 娱乐
```

## 项目结构

```
dailylens/
├── pyproject.toml
├── config/
│   ├── default.yaml
│   └── default.yaml.example
├── dailylens/
│   ├── __main__.py
│   ├── app.py
│   ├── config.py
│   ├── db.py
│   ├── constants.py
│   ├── collectors/
│   │   ├── base.py
│   │   ├── window_collector.py
│   │   ├── input_collector.py
│   │   ├── file_collector.py
│   │   ├── browser_server.py
│   │   └── browser_history.py
│   ├── parsers/
│   │   ├── base.py
│   │   ├── bilibili.py
│   │   ├── youtube.py
│   │   ├── editor.py
│   │   ├── social.py
│   │   ├── browser.py
│   │   └── dispatcher.py
│   ├── reports/
│   │   ├── prompts.py
│   │   ├── generator.py
│   │   └── scheduler.py
│   ├── memory/
│   │   └── writer.py
│   ├── tray/
│   │   └── icon.py
│   └── web/
│       └── dashboard.py
├── browser_extension/
│   ├── manifest.json
│   ├── background.js
│   └── icons/
├── memory/
├── data/
└── docs/
    ├── 架构详解.md
    ├── 功能使用文档.md
    └── 修改文档.md
```

## 稳定性保障

- **看门狗** - 每 30 秒检查采集器健康，死了自动重启
- **数据库自动重连** - 连接失效时自动重建，写入失败自动重试
- **日志轮转** - 最大 5MB，保留 3 个备份
- **数据自动清理** - 每天清理 30 天前的旧事件
- **空闲降频** - 用户空闲时轮询从 2 秒降到 10 秒
- **PID/COM 缓存** - 减少系统调用开销

## 隐私

- 所有数据存储在本地 SQLite
- 仅 AI 报告生成时发送聚合数据到 API
- 不记录键盘输入内容，只记录活跃/空闲状态
- 浏览器扩展仅本地通信（127.0.0.1:51827）
- API Key 不会被提交到 Git

## 文档

- [docs/功能使用文档.md](docs/功能使用文档.md) - 详细功能使用说明
- [docs/架构详解.md](docs/架构详解.md) - 代码架构说明
- [docs/修改文档.md](docs/修改文档.md) - 版本变更记录
