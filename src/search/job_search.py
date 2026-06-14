"""职位搜索模块。

使用 DrissionPage 在 Boss直聘上执行职位搜索。
"""

from __future__ import annotations

import logging
import time
from urllib.parse import quote

from DrissionPage import ChromiumPage

from src.search.filters import JobInfo, SalaryParser
from src.utils.captcha import check_captcha

logger = logging.getLogger(__name__)

SEARCH_URL = "https://www.zhipin.com/web/geek/job?query={query}&city={city}"

CITY_CODES: dict[str, str] = {
    "全国": "100010000",
    "北京": "101010100",
    "上海": "101020100",
    "广州": "101280100",
    "深圳": "101280600",
    "杭州": "101210100",
    "成都": "101270100",
    "南京": "101190100",
    "武汉": "101200100",
    "西安": "101110100",
    "苏州": "101190400",
    "长沙": "101250100",
    "天津": "101030100",
    "重庆": "101040100",
    "厦门": "101230200",
    "青岛": "101120200",
    "郑州": "101180100",
    "合肥": "101220100",
    "宁波": "101210400",
    "东莞": "101281600",
    "佛山": "101280800",
    "珠海": "101280700",
}


class JobSearcher:
    """在 Boss直聘上执行职位搜索。"""

    def __init__(
        self,
        selectors: dict[str, str],
        salary_parser: SalaryParser | None = None,
    ) -> None:
        self._sel = selectors
        self._salary_parser = salary_parser or SalaryParser()

    def search(
        self,
        page: ChromiumPage,
        keyword: str,
        city: str,
        max_pages: int = 3,
    ) -> list[JobInfo]:
        """搜索指定关键词和城市的职位。"""
        city_code = CITY_CODES.get(city, CITY_CODES["全国"])
        url = SEARCH_URL.format(query=quote(keyword), city=city_code)

        logger.info("开始搜索: keyword='%s', city='%s'", keyword, city)
        page.get(url)
        time.sleep(3)

        all_jobs: list[JobInfo] = []

        for page_num in range(1, max_pages + 1):
            logger.info("解析第 %d 页结果", page_num)
            jobs = self._parse_job_list(page)
            all_jobs.extend(jobs)
            logger.info("第 %d 页解析到 %d 个职位", page_num, len(jobs))

            check_captcha(page, self._sel.get("captcha_container", ""))

            if page_num < max_pages:
                if not self._go_next_page(page):
                    logger.info("没有更多页面了")
                    break
                time.sleep(2)

        logger.info("搜索完成: keyword='%s', 共 %d 个职位", keyword, len(all_jobs))
        return all_jobs

    def _parse_job_list(self, page: ChromiumPage) -> list[JobInfo]:
        """解析当前页面的职位列表。"""
        jobs: list[JobInfo] = []
        card_sel = self._sel.get("job_card", ".job-card-wrapper")
        cards = page.eles(card_sel)

        for card in cards:
            try:
                title_el = card.ele(self._sel.get("job_name", ".job-name"), timeout=2)
                company_el = card.ele(self._sel.get("company_name", ".company-name"), timeout=2)
                salary_el = card.ele(self._sel.get("salary", ".salary"), timeout=2)
                link_el = card.ele(self._sel.get("job_link", ".job-card-left a"), timeout=2)

                title = title_el.text.strip() if title_el else ""
                company = company_el.text.strip() if company_el else ""
                salary_text = salary_el.text.strip() if salary_el else ""
                href = link_el.attr("href") if link_el else ""

                job_id = self._extract_job_id(href)
                salary = self._salary_parser.parse(salary_text)

                boss_el = card.ele(self._sel.get("boss_name", ".boss-name"), timeout=1)
                boss_name = boss_el.text.strip() if boss_el else ""

                job = JobInfo(
                    job_id=job_id,
                    title=title,
                    company=company,
                    salary_text=salary_text,
                    salary=salary,
                    boss_name=boss_name,
                    url=f"https://www.zhipin.com{href}" if href.startswith("/") else href,
                )
                jobs.append(job)

            except Exception as e:
                logger.warning("解析职位卡片出错: %s", e)

        return jobs

    def _go_next_page(self, page: ChromiumPage) -> bool:
        """点击下一页。"""
        try:
            next_sel = self._sel.get("next_page", ".ui-icon-arrow-right")
            next_btn = page.ele(next_sel, timeout=2)
            if not next_btn:
                return False

            parent = next_btn.parent()
            cls = parent.attr("class") or ""
            if "disabled" in cls:
                return False

            next_btn.click()
            time.sleep(1)
            return True
        except Exception:
            return False

    @staticmethod
    def _extract_job_id(href: str) -> str:
        parts = href.rstrip("/").split("/")
        if parts:
            return parts[-1].replace(".html", "")
        return href
