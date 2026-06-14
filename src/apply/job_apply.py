"""自动投递模块。"""

from __future__ import annotations

import logging
import time

from DrissionPage import ChromiumPage

from src.apply.greeting import GreetingManager
from src.search.filters import JobInfo
from src.storage.database import Database
from src.utils.captcha import check_captcha

logger = logging.getLogger(__name__)


class JobApplier:
    """自动投递职位。"""

    def __init__(
        self,
        selectors: dict[str, str],
        greeting: GreetingManager,
        db: Database,
        captcha_selector: str = "",
    ) -> None:
        self._sel = selectors
        self._greeting = greeting
        self._db = db
        self._captcha_selector = captcha_selector

    def apply(self, page: ChromiumPage, job: JobInfo) -> bool:
        """投递一个职位。"""
        if self._db.is_applied(job.job_id):
            logger.info("已投递过，跳过: %s @ %s", job.title, job.company)
            return False

        try:
            logger.info("打开职位详情: %s @ %s", job.title, job.company)
            page.get(job.url)
            time.sleep(3)

            check_captcha(page, self._captcha_selector)

            chat_sel = self._sel.get("chat_button", ".btn-startchat")
            chat_btn = page.ele(chat_sel, timeout=5)
            if not chat_btn:
                logger.warning("未找到'立即沟通'按钮: %s @ %s", job.title, job.company)
                return False

            chat_btn.click()
            time.sleep(2)

            check_captcha(page, self._captcha_selector)

            boss_name = job.boss_name
            if not boss_name:
                boss_el = page.ele(self._sel.get("boss_name", ".boss-name"), timeout=2)
                boss_name = boss_el.text.strip() if boss_el else ""

            greeting_text = self._greeting.render(
                position=job.title,
                company=job.company,
                boss_name=boss_name,
            )

            sent = self._send_greeting(page, greeting_text)
            if not sent:
                logger.warning("招呼语发送失败: %s @ %s", job.title, job.company)
                return False

            self._db.record_apply(
                job_id=job.job_id,
                company=job.company,
                position=job.title,
                salary=job.salary_text,
                greeting=greeting_text,
            )

            logger.info("投递成功: %s @ %s", job.title, job.company)
            return True

        except Exception as e:
            logger.error("投递出错: %s @ %s - %s", job.title, job.company, e)
            return False

    def _send_greeting(self, page: ChromiumPage, text: str) -> bool:
        """在聊天窗口发送招呼语。"""
        try:
            input_sel = self._sel.get("chat_input", ".chat-conversation .input-area textarea")
            input_box = page.ele(input_sel, timeout=5)
            if not input_box:
                logger.warning("聊天输入框未找到")
                return False

            input_box.click()
            time.sleep(0.5)
            input_box.clear()
            input_box.input(text)
            time.sleep(0.5)

            send_sel = self._sel.get("send_button", ".chat-conversation .send-btn")
            send_btn = page.ele(send_sel, timeout=3)
            if send_btn:
                send_btn.click()
            else:
                input_box.input("\n")

            time.sleep(0.5)
            logger.debug("招呼语已发送: '%s'", text[:30])
            return True

        except Exception as e:
            logger.warning("发送招呼语出错: %s", e)
            return False
