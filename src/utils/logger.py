"""日志系统模块。

提供统一的日志配置，支持文件输出和控制台输出，使用结构化日志格式。
"""

from __future__ import annotations

import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

# 项目根目录的日志 logger
_logger: logging.Logger | None = None

# rich 控制台，用于美化输出
console = Console()


def setup_logger(
    log_dir: str = "data/logs",
    level: int = logging.INFO,
) -> logging.Logger:
    """初始化并返回项目的日志 logger。

    配置 root logger 以捕获所有模块的日志输出。

    Args:
        log_dir: 日志文件存放目录。
        level: 日志级别。

    Returns:
        配置好的 logger 实例。
    """
    global _logger
    if _logger is not None:
        return _logger

    # 配置 root logger，这样所有模块的日志都会被捕获
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()

    # 同时配置项目专用 logger
    logger = logging.getLogger("boss_bot")
    logger.setLevel(level)
    logger.handlers.clear()

    # 控制台处理器：使用 rich 美化
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_path=False,
        markup=True,
        rich_tracebacks=True,
    )
    rich_handler.setLevel(level)

    # 文件处理器：写入日志文件
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(
        log_path / "boss_bot.log",
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)

    # 将 handler 添加到 root logger，这样所有模块的日志都会被捕获
    root_logger.addHandler(rich_handler)
    root_logger.addHandler(file_handler)

    # 同时添加到项目专用 logger
    logger.addHandler(rich_handler)
    logger.addHandler(file_handler)

    _logger = logger
    return logger


def get_logger() -> logging.Logger:
    """获取项目的日志 logger。

    Returns:
        已初始化的 logger 实例。

    Raises:
        RuntimeError: 如果 logger 尚未初始化。
    """
    if _logger is None:
        raise RuntimeError("Logger 尚未初始化，请先调用 setup_logger()")
    return _logger
