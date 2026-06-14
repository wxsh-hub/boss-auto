"""Boss直聘自动求职机器人 — 启动入口。

使用方式：
    python run.py                          # 使用默认配置
    python run.py --config config/my.yaml  # 指定配置文件
"""

from __future__ import annotations

import argparse
import sys

from src.app import App
from src.utils.logger import setup_logger


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Boss直聘自动求职机器人")
    parser.add_argument(
        "--config",
        default="config/config.yaml",
        help="配置文件路径（默认: config/config.yaml）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logger()
    app = App(config_path=args.config)

    try:
        app.run()
    except KeyboardInterrupt:
        print("\n已退出。")
        sys.exit(0)


if __name__ == "__main__":
    main()
