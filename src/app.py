"""应用主流程编排模块。"""

from __future__ import annotations

import logging
import random
import time
from pathlib import Path
from typing import Any

from src.apply.greeting import GreetingManager
from src.apply.job_apply import JobApplier
from src.auth.login import LoginManager
from src.browser.manager import BrowserManager
from src.config import AppConfig, load_config, load_selectors
from src.search.filters import JobFilter, SalaryParser
from src.search.job_search import JobSearcher
from src.storage.database import Database
from src.storage.export import export_csv

logger = logging.getLogger(__name__)


class App:
    """应用主类。"""

    def __init__(self, config_path: str = "config/config.yaml") -> None:
        self._config_path = config_path
        self._config: AppConfig | None = None
        self._selectors: dict[str, Any] = {}
        self._browser: BrowserManager | None = None
        self._db: Database | None = None

    def run(self) -> None:
        """运行应用主流程。"""
        try:
            self._init_config()
            self._init_directories()

            # 启动浏览器
            self._browser = BrowserManager(self._config.browser)
            page = self._browser.launch()

            # 登录
            login = LoginManager(self._selectors.get("login", {}))
            login.ensure_logged_in(page)
            login.close_popups(page)
            logger.info("登录成功！")

            # 初始化各模块
            self._db = Database()
            salary_parser = SalaryParser()
            search_sel = {
                **self._selectors.get("search", {}),
                **self._selectors.get("search_results", {}),
            }
            detail_sel = self._selectors.get("detail", {})
            chat_sel = self._selectors.get("chat", {})
            captcha_sel = self._selectors.get("captcha", {}).get("container", "")

            searcher = JobSearcher(search_sel, salary_parser)
            job_filter = JobFilter(
                salary_min=self._config.search.salary_min,
                salary_max=self._config.search.salary_max,
                include_negotiable=self._config.search.include_salary_negotiable,
                exclude_keywords=self._config.search.exclude_keywords,
                exclude_companies=self._config.search.exclude_companies,
            )
            greeting = GreetingManager(
                templates=self._config.apply.greeting_templates,
                my_name=self._config.apply.my_name,
                experience=self._config.apply.experience,
            )
            applier = JobApplier(
                selectors={**detail_sel, **chat_sel},
                greeting=greeting,
                db=self._db,
                captcha_selector=captcha_sel,
            )

            # 执行搜索和投递
            logger.info("开始搜索和投递流程...")
            logger.info("搜索关键词: %s", self._config.search.keywords)
            logger.info("搜索城市: %s", self._config.search.cities)
            self._run_apply_loop(page, searcher, job_filter, applier)

        except KeyboardInterrupt:
            logger.info("收到中断信号，正在退出...")
        except Exception as e:
            logger.error("应用运行出错: %s", e, exc_info=True)
        finally:
            self._shutdown()

    def _run_apply_loop(
        self,
        page: Any,
        searcher: JobSearcher,
        job_filter: JobFilter,
        applier: JobApplier,
    ) -> None:
        """执行搜索和投递的主循环。"""
        config = self._config
        applied_count = 0
        consecutive_count = 0

        for keyword in config.search.keywords:
            for city in config.search.cities:
                logger.info("正在搜索: '%s' @ %s", keyword, city)

                if self._db.get_apply_count_today() >= config.apply.max_daily:
                    logger.info("已达到每日投递上限 (%d)，退出", config.apply.max_daily)
                    return

                try:
                    jobs = searcher.search(page, keyword, city, max_pages=3)
                except Exception as e:
                    logger.warning("搜索失败 (%s, %s): %s", keyword, city, e)
                    page.get("https://www.zhipin.com")
                    time.sleep(3)
                    continue

                self._db.record_search(keyword, city, len(jobs))

                for job in jobs:
                    should_apply, reason = job_filter.should_apply(job)
                    if not should_apply:
                        logger.debug("跳过: %s @ %s - %s", job.title, job.company, reason)
                        continue

                    logger.info("符合条件: %s @ %s (%s)", job.title, job.company, reason)

                    try:
                        success = applier.apply(page, job)
                    except Exception as e:
                        logger.warning("投递失败 (%s @ %s): %s", job.title, job.company, e)
                        self._db.increment_error()
                        continue

                    if success:
                        applied_count += 1
                        consecutive_count += 1
                        self._print_progress(applied_count, config.apply.max_daily)

                    delay = random.uniform(config.apply.interval_min, config.apply.interval_max)
                    logger.debug("等待 %.1f 秒", delay)
                    time.sleep(delay)

                    if consecutive_count >= config.apply.rest_after:
                        rest = random.uniform(
                            config.apply.rest_duration_min * 60,
                            config.apply.rest_duration_max * 60,
                        )
                        logger.info("连续投递 %d 次，休息 %.0f 秒", consecutive_count, rest)
                        time.sleep(rest)
                        consecutive_count = 0

        logger.info("投递流程完成，共投递 %d 个职位", applied_count)
        if self._db:
            export_csv(self._db)

    def _print_progress(self, current: int, total: int) -> None:
        stats = self._db.get_today_stats()
        logger.info(
            "进度: %d/%d | 今日投递: %d | 浏览: %d | 验证码: %d",
            current, total,
            stats["apply_count"], stats["browse_count"], stats["captcha_count"],
        )

    def _init_config(self) -> None:
        logger.info("加载配置文件: %s", self._config_path)
        self._config = load_config(self._config_path)
        selectors_path = Path(self._config_path).parent / "selectors.yaml"
        self._selectors = load_selectors(selectors_path)
        logger.info("配置加载完成")

    def _init_directories(self) -> None:
        for d in ["data/browser_context", "data/logs"]:
            Path(d).mkdir(parents=True, exist_ok=True)

    def _shutdown(self) -> None:
        if self._db is not None:
            export_csv(self._db)
            stats = self._db.get_today_stats()
            logger.info(
                "今日统计: 投递 %d | 浏览 %d | 验证码 %d | 错误 %d",
                stats["apply_count"], stats["browse_count"],
                stats["captcha_count"], stats["error_count"],
            )
            self._db.close()

        if self._browser is not None:
            self._browser.close()

        logger.info("应用已退出")
