"""登录模块。

使用 DrissionPage 处理 Boss直聘的扫码登录。
"""

from __future__ import annotations

import logging
import time

from DrissionPage import ChromiumPage

from src.exceptions import LoginTimeoutError

logger = logging.getLogger(__name__)


class LoginManager:
    """管理 Boss直聘的登录流程。"""

    BOSS_URL = "https://www.zhipin.com"
    LOGIN_URL = "https://www.zhipin.com/web/user/"

    def __init__(self, selectors: dict[str, str]) -> None:
        self._sel = selectors

    def ensure_logged_in(self, page: ChromiumPage) -> bool:
        """确保用户已登录。"""
        # 先检查是否已登录
        logger.info("检查登录状态...")
        page.get(self.BOSS_URL)
        time.sleep(3)

        if self._is_logged_in(page):
            logger.info("会话有效，已跳过登录")
            return True

        # 未登录，打开扫码页面
        logger.info("未登录，打开扫码页面...")
        page.get(self.LOGIN_URL)
        time.sleep(3)

        logger.info("=" * 50)
        logger.info("请用 Boss直聘 App 扫描二维码登录")
        logger.info("最多等待 3 分钟")
        logger.info("=" * 50)

        # 等待用户扫码
        for i in range(180):
            time.sleep(1)

            # 检测方式1：URL 跳转（扫码成功后页面会跳转）
            url = page.url
            if "/web/user" not in url and "zhipin" in url.lower():
                logger.info("检测到页面跳转: %s", url)
                time.sleep(2)
                if self._is_logged_in(page):
                    logger.info("登录成功！")
                    return True

            # 检测方式2：页面上出现用户信息（头像、昵称等）
            if self._is_logged_in(page):
                logger.info("检测到登录状态，登录成功！")
                return True

            # 检测方式3：页面上出现"已扫描"提示
            try:
                body_text = page.ele("tag:body").text
                if "已扫描" in body_text or "确认登录" in body_text:
                    logger.info("检测到扫码确认，请在手机上确认登录...")
            except Exception:
                pass

            # 页面被清除时重新加载
            if url == "about:blank":
                logger.warning("页面被清除，重新加载登录页")
                page.get(self.LOGIN_URL)
                time.sleep(2)

            if i > 0 and i % 15 == 0:
                logger.info("等待扫码中... (%d秒)", i)

        raise LoginTimeoutError("扫码超时（3分钟）")

    def _is_logged_in(self, page: ChromiumPage) -> bool:
        """检测是否已登录。

        通过检查页面上的用户导航区域判断是否已登录。
        已登录时会显示用户头像和昵称，未登录时会显示"登录/注册"。
        """
        try:
            nav = page.ele(self._sel.get("login_success_indicator", ".user-nav"), timeout=3)
            if nav:
                text = nav.text
                # 未登录时 user-nav 包含"登录/注册"文字
                return not ("登录" in text and "注册" in text)
            return False
        except Exception:
            return False

    def close_popups(self, page: ChromiumPage) -> None:
        """关闭登录后可能出现的弹窗。"""
        for sel_key in ["resume_prompt", "ad_popup", "close_button"]:
            selector = self._sel.get(sel_key, "")
            if not selector:
                continue
            try:
                popup = page.ele(selector, timeout=2)
                if popup:
                    close_btn = popup.ele("tag:button@@class:close", timeout=1)
                    if close_btn:
                        close_btn.click()
                        logger.info("已关闭弹窗: %s", selector)
                        time.sleep(0.5)
            except Exception:
                continue
