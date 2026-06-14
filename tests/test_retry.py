"""重试机制模块的单元测试。"""

from __future__ import annotations

import pytest

from src.utils.retry import retry_async


class TestRetryAsync:
    """retry_async 函数的测试。"""

    @pytest.mark.asyncio
    async def test_success_on_first_try(self) -> None:
        """首次成功时应直接返回结果。"""
        call_count = 0

        async def success_func() -> str:
            nonlocal call_count
            call_count += 1
            return "ok"

        result = await retry_async(success_func, max_retries=3, base_delay=0.01)
        assert result == "ok"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_success_after_retries(self) -> None:
        """重试后成功应返回结果。"""
        call_count = 0

        async def fail_then_succeed() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("not yet")
            return "ok"

        result = await retry_async(
            fail_then_succeed,
            max_retries=3,
            base_delay=0.01,
            exceptions=(ValueError,),
        )
        assert result == "ok"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_exceed_max_retries(self) -> None:
        """超过最大重试次数应抛出最后一个异常。"""

        async def always_fail() -> None:
            raise ValueError("always fails")

        with pytest.raises(ValueError, match="always fails"):
            await retry_async(
                always_fail,
                max_retries=2,
                base_delay=0.01,
                exceptions=(ValueError,),
            )

    @pytest.mark.asyncio
    async def test_non_matching_exception_not_retried(self) -> None:
        """不在 exceptions 中的异常不应重试。"""

        async def raise_type_error() -> None:
            raise TypeError("wrong type")

        with pytest.raises(TypeError):
            await retry_async(
                raise_type_error,
                max_retries=3,
                base_delay=0.01,
                exceptions=(ValueError,),
            )

    @pytest.mark.asyncio
    async def test_with_arguments(self) -> None:
        """应正确传递函数参数。"""

        async def add(a: int, b: int) -> int:
            return a + b

        result = await retry_async(add, 3, 4, max_retries=1, base_delay=0.01)
        assert result == 7

    @pytest.mark.asyncio
    async def test_with_keyword_arguments(self) -> None:
        """应正确传递关键字参数。"""

        async def greet(name: str, greeting: str = "Hello") -> str:
            return f"{greeting}, {name}!"

        result = await retry_async(
            greet, "World", greeting="Hi", max_retries=1, base_delay=0.01
        )
        assert result == "Hi, World!"
