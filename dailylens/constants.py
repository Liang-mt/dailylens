"""共享常量：事件类型、默认路径"""

from pathlib import Path

# 项目根目录（dailylens/ 的上一级）
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 事件类型
EVENT_WINDOW = "window"
EVENT_INPUT = "input"
EVENT_FILE = "file"
EVENT_BROWSER = "browser"

# 输入状态
INPUT_ACTIVE = "active"
INPUT_IDLE = "idle"

# 默认路径
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default.yaml"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "dailylens.db"
DEFAULT_MEMORY_PATH = PROJECT_ROOT / "memory"

# 浏览器服务默认端口
BROWSER_SERVER_PORT = 51827
