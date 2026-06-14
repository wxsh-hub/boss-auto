"""验证码检测与处理模块。"""

from __future__ import annotations

import logging
import sys

from DrissionPage import ChromiumPage
from rich.panel import Panel

from src.utils.logger import console

logger = logging.getLogger(__name__)


def check_captcha(page: ChromiumPage, selector: str) -> bool:
    """检测页面是否出现验证码弹窗。

    Args:
        page: DrissionPage 页面对象。
        selector: 验证码容器的 CSS 选择器。

    Returns:
        True 表示检测到验证码，需要人工处理。
    """
    if not selector:
        return False

    captcha = page.ele(selector, timeout=1)
    if captcha:
        logger.warning("检测到验证码弹窗")
        _play_alert_sound()
        _print_captcha_warning()
        input("按 Enter 继续...")
        logger.info("用户已完成验证码，继续运行")
        return True
    return False


def _play_alert_sound() -> None:
    """播放提示音。"""
    if sys.platform == "win32":
        import winsound

        winsound.Beep(1000, 500)
    else:
        print("\a", end="", flush=True)


def _print_captcha_warning() -> None:
    """在控制台打印醒目的验证码警告。"""
    panel = Panel(
        "[bold yellow]检测到验证码！请在浏览器中手动完成验证。[/bold yellow]\n"
        "[yellow]完成后回到终端按 Enter 继续。[/yellow]",
        title="验证码",
        border_style="yellow",
    )
    console.print(panel)
