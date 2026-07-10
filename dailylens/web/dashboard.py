"""Web 仪表盘：通过浏览器查看报告和统计"""

from __future__ import annotations

import json
import logging
import threading
from datetime import date, datetime
from pathlib import Path

from flask import Flask, render_template_string, jsonify
from flask_cors import CORS

from .. import db

logger = logging.getLogger(__name__)

# HTML 模板
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DailyLens 仪表盘</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
               background: #f5f5f5; color: #333; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { text-align: center; margin-bottom: 30px; color: #2c3e50; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                      gap: 15px; margin-bottom: 30px; }
        .stat-card { background: white; border-radius: 10px; padding: 20px;
                     box-shadow: 0 2px 10px rgba(0,0,0,0.1); text-align: center; }
        .stat-number { font-size: 2em; font-weight: bold; color: #3498db; }
        .stat-label { color: #666; margin-top: 5px; }
        .section { background: white; border-radius: 10px; padding: 20px;
                   box-shadow: 0 2px 10px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .section h2 { color: #2c3e50; margin-bottom: 15px; border-bottom: 2px solid #3498db;
                      padding-bottom: 10px; }
        .timeline { list-style: none; }
        .timeline li { padding: 10px 0; border-bottom: 1px solid #eee; }
        .timeline li:last-child { border-bottom: none; }
        .time { color: #3498db; font-weight: bold; }
        .report-list { list-style: none; }
        .report-list li { padding: 10px 0; border-bottom: 1px solid #eee; }
        .report-list li a { color: #3498db; text-decoration: none; }
        .report-list li a:hover { text-decoration: underline; }
        .nav { text-align: center; margin-bottom: 20px; }
        .nav a { margin: 0 10px; color: #3498db; text-decoration: none; }
        .nav a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <h1>DailyLens 仪表盘</h1>
        <div class="nav">
            <a href="/">概览</a>
            <a href="/reports">报告</a>
            <a href="/api/stats">API</a>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-number" id="total-events">-</div>
                <div class="stat-label">今日事件数</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="window-count">-</div>
                <div class="stat-label">窗口切换</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="browser-count">-</div>
                <div class="stat-label">浏览器事件</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="file-count">-</div>
                <div class="stat-label">文件操作</div>
            </div>
        </div>

        <div class="section">
            <h2>最近活动</h2>
            <ul class="timeline" id="timeline">
                <li>加载中...</li>
            </ul>
        </div>

        <div class="section">
            <h2>报告列表</h2>
            <ul class="report-list" id="reports">
                <li>加载中...</li>
            </ul>
        </div>
    </div>

    <script>
        // 加载统计数据
        fetch('/api/stats')
            .then(r => r.json())
            .then(data => {
                document.getElementById('total-events').textContent = data.total || 0;
                document.getElementById('window-count').textContent = data.window || 0;
                document.getElementById('browser-count').textContent = data.browser || 0;
                document.getElementById('file-count').textContent = data.file || 0;
            });

        // 加载最近活动
        fetch('/api/recent')
            .then(r => r.json())
            .then(data => {
                const timeline = document.getElementById('timeline');
                timeline.innerHTML = data.map(e =>
                    `<li><span class="time">${e.time}</span> ${e.desc}</li>`
                ).join('');
            });

        // 加载报告列表
        fetch('/api/reports')
            .then(r => r.json())
            .then(data => {
                const list = document.getElementById('reports');
                list.innerHTML = data.map(r =>
                    `<li><a href="/report/${r.path}">${r.name}</a></li>`
                ).join('');
            });
    </script>
</body>
</html>
"""

REPORT_HTML = """
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <title>{{ title }} - DailyLens</title>
    <style>
        body { font-family: -apple-system, sans-serif; max-width: 900px;
               margin: 0 auto; padding: 20px; background: #f5f5f5; }
        .content { background: white; padding: 30px; border-radius: 10px;
                   box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        pre { white-space: pre-wrap; word-wrap: break-word; }
        a { color: #3498db; }
    </style>
</head>
<body>
    <a href="/">&larr; 返回仪表盘</a>
    <div class="content">
        <pre>{{ content }}</pre>
    </div>
</body>
</html>
"""


class WebDashboard:
    """Web 仪表盘"""

    def __init__(self, config):
        self.config = config
        self._app = Flask(__name__)
        CORS(self._app)
        self._setup_routes()

    def _setup_routes(self) -> None:
        @self._app.route("/")
        def index():
            return render_template_string(DASHBOARD_HTML)

        @self._app.route("/reports")
        def reports_page():
            reports = self._list_reports()
            html = "<h1>DailyLens 报告</h1><ul>"
            for r in reports:
                html += f'<li><a href="/report/{r["path"]}">{r["name"]}</a></li>'
            html += "</ul>"
            return html

        @self._app.route("/report/<path:filepath>")
        def view_report(filepath):
            try:
                file_path = self.config.memory_path / filepath
                if file_path.exists():
                    content = file_path.read_text(encoding="utf-8")
                    return render_template_string(REPORT_HTML, title=filepath, content=content)
                return "报告不存在", 404
            except Exception as e:
                return f"错误: {e}", 500

        @self._app.route("/api/stats")
        def api_stats():
            try:
                stats = db.get_daily_stats(self.config.db_path)
                return jsonify({
                    "total": sum(stats.values()),
                    "window": stats.get("window", 0),
                    "browser": stats.get("browser", 0),
                    "file": stats.get("file", 0),
                    "input": stats.get("input", 0),
                })
            except Exception as e:
                return jsonify({"error": str(e)}), 500

        @self._app.route("/api/recent")
        def api_recent():
            try:
                today = date.today().isoformat()
                events = db.query_events(
                    self.config.db_path,
                    f"{today}T00:00:00",
                    f"{today}T23:59:59",
                    limit=50,
                )
                result = []
                for e in events:
                    ts = e.get("timestamp", "")
                    time_str = ts[11:16] if len(ts) > 16 else ts
                    title = e.get("title", "")
                    app = e.get("application", "")
                    result.append({"time": time_str, "desc": f"{app}: {title}"})
                return jsonify(result)
            except Exception as e:
                return jsonify({"error": str(e)}), 500

        @self._app.route("/api/reports")
        def api_reports():
            return jsonify(self._list_reports())

    def _list_reports(self) -> list[dict]:
        """列出所有报告文件"""
        reports = []
        memory_path = self.config.memory_path
        if not memory_path.exists():
            return reports

        for report_type in ["daily", "weekly", "monthly", "yearly"]:
            type_dir = memory_path / report_type
            if not type_dir.exists():
                continue
            for md_file in sorted(type_dir.rglob("*.md"), reverse=True):
                relative = md_file.relative_to(memory_path)
                reports.append({
                    "name": f"[{report_type}] {md_file.stem}",
                    "path": str(relative).replace("\\", "/"),
                })

        return reports[:50]  # 最多返回 50 个

    def _run(self, port: int = 51828) -> None:
        """运行 Web 仪表盘"""
        logger.info(f"Web 仪表盘启动于 http://127.0.0.1:{port}")
        try:
            from werkzeug.serving import make_server
            self._srv = make_server("127.0.0.1", port, self._app, threaded=True)
            self._srv.serve_forever()
        except Exception as e:
            logger.error(f"Web 仪表盘异常退出: {e}")

    def start(self, port: int = 51828) -> None:
        """在后台线程启动 Web 仪表盘"""
        self._thread = threading.Thread(target=self._run, args=(port,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """停止 Web 仪表盘"""
        if hasattr(self, "_srv"):
            try:
                self._srv.shutdown()
            except Exception:
                pass
