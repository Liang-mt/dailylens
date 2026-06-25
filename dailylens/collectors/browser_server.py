"""浏览器事件接收服务：Flask HTTP 端点，接收浏览器扩展 POST（增强版）"""

from __future__ import annotations

import logging
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS

from .base import BaseCollector
from .. import db, constants

logger = logging.getLogger(__name__)


class BrowserServer(BaseCollector):
    """运行本地 Flask 服务，接收浏览器扩展发来的 URL 访问事件和页面元数据"""

    def __init__(self, db_path: Path, config):
        super().__init__(db_path, config)
        self._app = Flask(__name__)
        CORS(self._app, origins=["chrome-extension://*", "moz-extension://*"])
        self._setup_routes()

    def _setup_routes(self) -> None:
        @self._app.route("/api/v1/browser-event", methods=["POST"])
        def browser_event():
            data = request.get_json(silent=True)
            if not data or "url" not in data:
                return jsonify({"error": "missing url"}), 400

            # 构建丰富的元数据
            metadata = {
                "site_name": data.get("site_name", ""),
                "site_category": data.get("site_category", "浏览"),
                "platform": data.get("platform", ""),
                "action": data.get("action", "浏览网页"),
            }

            # 页面元数据（B站视频标题、UP主等）
            page_meta = data.get("page_metadata", {})
            if page_meta:
                metadata["page"] = page_meta

            # 从页面元数据中提取关键信息作为 title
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

            logger.debug(
                f"[{metadata['platform']}] {metadata['action']}: {title}"
                + (f" | {page_meta.get('up_name', '')}" if page_meta.get("up_name") else "")
            )
            return jsonify({"status": "ok"}), 200

        @self._app.route("/api/v1/health", methods=["GET"])
        def health():
            return jsonify({"status": "running"}), 200

    def _run(self) -> None:
        port = self.config.port
        logger.info(f"BrowserServer 启动于 http://127.0.0.1:{port}")
        self._app.run(host="127.0.0.1", port=port, threaded=True, use_reloader=False)

    def stop(self) -> None:
        self._stop_event.set()
        logger.info("BrowserServer 已停止")
