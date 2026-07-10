"""SQLite 数据库层：schema、CRUD、线程安全连接（带连接恢复）"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, date
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_local = threading.local()
_db_path_global: Path | None = None


def get_connection(db_path: Path) -> sqlite3.Connection:
    """获取当前线程的数据库连接（线程本地存储，带自动重连）"""
    conn: sqlite3.Connection | None = getattr(_local, "conn", None)

    # 检查连接是否可用
    if conn is not None:
        try:
            conn.execute("SELECT 1")
            return conn
        except Exception:
            # 连接已失效，关闭并重建
            try:
                conn.close()
            except Exception:
                pass
            _local.conn = None

    # 创建新连接
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.row_factory = sqlite3.Row
    _local.conn = conn
    return conn


def close_connection() -> None:
    """关闭当前线程的数据库连接"""
    conn: sqlite3.Connection | None = getattr(_local, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
        _local.conn = None


def init_db(db_path: Path) -> None:
    """创建表结构（如不存在）"""
    global _db_path_global
    _db_path_global = db_path

    conn = get_connection(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f', 'now', 'localtime')),
            event_type  TEXT NOT NULL,
            application TEXT,
            title       TEXT,
            url         TEXT,
            file_path   TEXT,
            metadata    TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
        CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type);

        CREATE TABLE IF NOT EXISTS reports (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f', 'now', 'localtime')),
            report_type TEXT NOT NULL,
            period_key  TEXT NOT NULL,
            file_path   TEXT NOT NULL,
            model_used  TEXT,
            tokens_used INTEGER
        );
    """)
    conn.commit()


def insert_event(
    db_path: Path,
    event_type: str,
    application: str | None = None,
    title: str | None = None,
    url: str | None = None,
    file_path: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> int:
    """插入一条事件记录，返回事件 ID（带重试）"""
    meta_json = json.dumps(metadata, ensure_ascii=False) if metadata else None

    for attempt in range(3):
        try:
            conn = get_connection(db_path)
            cursor = conn.execute(
                """INSERT INTO events (event_type, application, title, url, file_path, metadata)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (event_type, application, title, url, file_path, meta_json),
            )
            conn.commit()
            return cursor.lastrowid  # type: ignore[return-value]
        except sqlite3.OperationalError as e:
            if "database is locked" in str(e) and attempt < 2:
                time.sleep(0.1 * (attempt + 1))
                continue
            logger.error(f"数据库写入失败: {e}")
            raise
        except Exception as e:
            logger.error(f"数据库写入失败: {e}")
            raise

    return -1


def query_events(
    db_path: Path,
    start: datetime | str,
    end: datetime | str,
    event_type: str | None = None,
    limit: int = 50000,
) -> list[dict[str, Any]]:
    """查询指定时间范围内的事件（带 limit 防止内存爆炸）"""
    conn = get_connection(db_path)
    start_str = start.isoformat() if isinstance(start, datetime) else start
    end_str = end.isoformat() if isinstance(end, datetime) else end

    if event_type:
        rows = conn.execute(
            "SELECT * FROM events WHERE timestamp >= ? AND timestamp < ? AND event_type = ? ORDER BY timestamp LIMIT ?",
            (start_str, end_str, event_type, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM events WHERE timestamp >= ? AND timestamp < ? ORDER BY timestamp LIMIT ?",
            (start_str, end_str, limit),
        ).fetchall()

    return [dict(row) for row in rows]


def cleanup_old_events(db_path: Path, keep_days: int = 30) -> int:
    """清理超过 N 天的旧事件，返回删除的行数"""
    from datetime import timedelta
    cutoff = (date.today() - timedelta(days=keep_days)).isoformat() + "T00:00:00"
    conn = get_connection(db_path)
    cursor = conn.execute("DELETE FROM events WHERE timestamp < ?", (cutoff,))
    deleted = cursor.rowcount
    conn.commit()
    if deleted > 0:
        logger.info(f"清理了 {deleted} 条超过 {keep_days} 天的旧事件")
    return deleted


def vacuum_db(db_path: Path) -> None:
    """压缩数据库文件（在清理大量数据后调用）"""
    conn = get_connection(db_path)
    conn.execute("VACUUM")
    logger.info("数据库已压缩")


def get_daily_stats(db_path: Path, target_date: date | None = None) -> dict[str, int]:
    """获取某天的事件统计"""
    if target_date is None:
        target_date = date.today()
    conn = get_connection(db_path)
    date_str = target_date.isoformat()
    rows = conn.execute(
        "SELECT event_type, COUNT(*) as cnt FROM events WHERE timestamp >= ? AND timestamp < ? GROUP BY event_type",
        (date_str + "T00:00:00", date_str + "T23:59:59"),
    ).fetchall()
    return {row["event_type"]: row["cnt"] for row in rows}


def insert_report(
    db_path: Path,
    report_type: str,
    period_key: str,
    file_path: str,
    model_used: str | None = None,
    tokens_used: int | None = None,
) -> int:
    """记录一次报告生成"""
    conn = get_connection(db_path)
    cursor = conn.execute(
        "INSERT INTO reports (report_type, period_key, file_path, model_used, tokens_used) VALUES (?, ?, ?, ?, ?)",
        (report_type, period_key, file_path, model_used, tokens_used),
    )
    conn.commit()
    return cursor.lastrowid  # type: ignore[return-value]
