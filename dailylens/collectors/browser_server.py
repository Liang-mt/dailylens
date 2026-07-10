"""浏览器事件接收服务：Flask HTTP 端点（带优雅停止）"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS

from .base import BaseCollector
from .. import db, constants

logger = logging.getLogger(__name__)


class BrowserServer(BaseCollector):
    """运行本地 Flask 服务，接收浏览器扩展发来的 URL 访问事件"""

    def __init__(self, db_path: Path, config):
        super().__init__(db_path, config)
        self._app = Flask(__name__)
        CORS(self._app, origins=["chrome-extension://*", "moz-extension://*"])
        self._server_thread = None
        self._setup_routes()

    def _setup_routes(self) -> None:
        @self._app.route("/api/v1/browser-event", methods=["POST"])
        def browser_event():
            data = request.get_json(silent=True)
            if not data or "url" not in data:
                return jsonify({"error": "missing url"}), 400

            metadata = {
                "site_name": data.get("site_name", ""),
                "site_category": data.get("site_category", "浏览"),
                "platform": data.get("platform", ""),
                "action": data.get("action", "浏览网页"),
            }
            page_meta = data.get("page_metadata", {})
            if page_meta:
                metadata["page"] = page_meta

            title = data.get("title", "")
            if page_meta.get("video_title"):
                title = page_meta["video_title"]
            elif page_meta.get("h1"):
                title = page_meta["h1"]

            db.insert_event(
                db_path=self.db_path,
                event_type=constants.EVENT_BROWSER,
                application=data.get("platform", "browser"),
                title=title,
                url=data.get("url"),
                metadata=metadata,
            )
            return jsonify({"status": "ok"}), 200

        @self._app.route("/api/v1/health", methods=["GET"])
        def health():
            return jsonify({"status": "running"}), 200

    def _run(self) -> None:
        port = self.config.port
        logger.info(f"BrowserServer 启动于 http://127.0.0.1:{port}")

        # 使用 werkzeug 的 make_server 以支持优雅停止
        from werkzeug.serving import make_server
        try:
            self._srv = make_server("127.0.0.1", port, self._app, threaded=True)
            self._srv.serve_forever()
        except OSError as e:
            logger.error(f"BrowserServer 端口 {port} 被占用: {e}")
        except Exception as e:
            logger.error(f"BrowserServer 异常退出: {e}")

    def stop(self) -> None:
        """优雅关闭 Flask 服务器"""
        self._stop_event.set()
        if hasattr(self, "_srv"):
            try:
                self._srv.shutdown()
            except Exception:
                pass
        logger.info("BrowserServer 已停止")
