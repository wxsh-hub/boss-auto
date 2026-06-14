"""重试机制模块。

提供指数退避的重试装饰器和上下文管理器。
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


async def retry_async(
    func: Callable[..., Any],
    *args: Any,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
    **kwargs: Any,
) -> Any:
    """异步重试函数，使用指数退避策略。

    Args:
        func: 要重试的异步函数。
        *args: 传递给函数的位置参数。
        max_retries: 最大重试次数。
        base_delay: 基础延迟秒数。
        max_delay: 最大延迟秒数。
        exceptions: 需要重试的异常类型。
        **kwargs: 传递给函数的关键字参数。

    Returns:
        函数的返回值。

    Raises:
        Exception: 超过最大重试次数后抛出最后一个异常。
    """
    last_exception: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return await func(*args, **kwargs)
        except exceptions as e:
            last_exception = e
            if attempt < max_retries:
                delay = min(base_delay * (2 ** attempt), max_delay)
                logger.warning(
                    "操作失败，%d 秒后重试（第 %d/%d 次）: %s",
                    delay,
                    attempt + 1,
                    max_retries,
                    e,
                )
                await asyncio.sleep(delay)
            else:
                logger.error("操作失败，已达最大重试次数: %s", e)

    raise last_exception  # type: ignore[misc]
