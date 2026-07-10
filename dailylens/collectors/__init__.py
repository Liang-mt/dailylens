"""数据采集器"""

from .base import BaseCollector
from .window_collector import WindowCollector
from .input_collector import InputCollector
from .file_collector import FileCollector
from .browser_server import BrowserServer
from .browser_history import BrowserHistoryCollector

__all__ = [
    "BaseCollector",
    "WindowCollector",
    "InputCollector",
    "FileCollector",
    "BrowserServer",
    "BrowserHistoryCollector",
]
