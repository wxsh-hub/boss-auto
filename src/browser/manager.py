"""浏览器生命周期管理模块。

使用 DrissionPage 控制 Chrome 浏览器，绕过反爬检测。
"""

from __future__ import annotations

import contextlib
import logging

from DrissionPage import ChromiumOptions, ChromiumPage

from src.config import BrowserConfig
from src.exceptions import BrowserLaunchError

logger = logging.getLogger(__name__)


class BrowserManager:
    """管理 DrissionPage 浏览器的生命周期。"""

    def __init__(self, config: BrowserConfig) -> None:
        self._config = config
        self._page: ChromiumPage | None = None

    def launch(self) -> ChromiumPage:
        """启动浏览器并返回页面对象。"""
        try:
            co = ChromiumOptions()
            co.set_argument("--start-maximized")
            co.set_argument("--disable-infobars")

            self._page = ChromiumPage(co)
            logger.info("浏览器启动成功")
            return self._page

        except Exception as e:
            raise BrowserLaunchError(f"浏览器启动失败: {e}") from e

    @property
    def page(self) -> ChromiumPage:
        if self._page is None:
            raise RuntimeError("浏览器尚未启动，请先调用 launch()")
        return self._page

    def close(self) -> None:
        """关闭浏览器。"""
        if self._page is not None:
            with contextlib.suppress(Exception):
                self._page.quit()
            self._page = None
            logger.info("浏览器已关闭")
