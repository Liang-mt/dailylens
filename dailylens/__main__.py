"""入口点：python -m dailylens"""

import sys
from pathlib import Path


def main():
    from .app import DailyLensApp

    # 支持可选的配置文件路径参数
    config_path = None
    if len(sys.argv) > 1:
        config_path = Path(sys.argv[1])

    app = DailyLensApp(config_path)
    app.run()


if __name__ == "__main__":
    main()
