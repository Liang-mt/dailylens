# DailyLens 🔍

自动记录电脑活动，每日生成智能报告。

## 功能

- **窗口采集** - 记录前台窗口标题和应用名（每2秒轮询）
- **输入监测** - 记录活跃/空闲状态转换（保护隐私，不记录按键内容）
- **文件追踪** - 记录最近打开的文件
- **浏览器记录** - 通过浏览器扩展记录访问的 URL
- **AI 日报** - 每晚 23:30 自动生成日报（支持 OpenAI/DeepSeek 等）
- **周期报告** - 自动生成周报、月报、年报
- **系统托盘** - 最小化到托盘，支持暂停/恢复/手动生成

## 快速开始

### 1. 安装依赖

```bash
cd dailylens
pip install -e .
```

### 2. 配置 API Key

编辑 `config/default.yaml`，或设置环境变量：

```bash
# 方式一：环境变量（推荐）
set DAILYLENS_AI_API_KEY=sk-xxxxxxxxxxxx

# 方式二：编辑配置文件
# ai:
#   api_key: "sk-xxxxxxxxxxxx"
```

### 3. 启动

```bash
python -m dailylens
```

启动后系统托盘会出现绿色圆点图标。

### 4. 安装浏览器扩展（可选）

1. 打开 Chrome/Edge，进入 `chrome://extensions/`
2. 开启"开发者模式"
3. 点击"加载已解压的扩展程序"
4. 选择 `browser_extension/` 目录

## 使用

- **右键托盘图标** - 打开菜单
- **暂停/恢复采集** - 临时停止或恢复数据记录
- **立即生成日报** - 手动触发 AI 报告生成
- **打开记忆目录** - 查看生成的 Markdown 报告

## 报告存储结构

```
memory/
├── daily/
│   └── 2026/
│       └── 06/
│           ├── 2026-06-20.md
│           └── 2026-06-21.md
├── weekly/
│   └── 2026/
│       └── W25.md
├── monthly/
│   └── 2026/
│       └── 06.md
└── yearly/
    └── 2026.md
```

## 配置说明

`config/default.yaml` 中可配置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `ai.base_url` | AI API 地址 | `https://api.deepseek.com/v1` |
| `ai.model` | 模型名称 | `deepseek-chat` |
| `ai.max_tokens` | 单次报告最大 token | `2000` |
| `collectors.window.poll_interval` | 窗口轮询间隔(秒) | `2` |
| `collectors.input.idle_threshold` | 空闲判定阈值(秒) | `300` |
| `collectors.browser.port` | 浏览器服务端口 | `51827` |

## 隐私

- 所有数据存储在本地 SQLite 数据库
- 仅 AI 报告生成时发送聚合数据到 API
- 不记录键盘输入内容，只记录活跃/空闲状态
- 浏览器扩展仅在本地通信，不上传任何数据
