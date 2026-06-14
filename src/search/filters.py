"""职位筛选与薪资解析模块。

解析 Boss直聘的各种薪资格式为标准化月薪范围，
并根据配置条件筛选职位。
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# 每月平均工作天数
WORK_DAYS_PER_MONTH = 21.75
# 每日工作小时数
WORK_HOURS_PER_DAY = 8


@dataclass(frozen=True)
class SalaryResult:
    """薪资解析结果。"""

    min_monthly: int = 0
    max_monthly: int = 0
    is_negotiable: bool = False
    months_per_year: int = 12

    @property
    def range_text(self) -> str:
        """返回可读的薪资范围文本。"""
        if self.is_negotiable:
            return "面议"
        if self.min_monthly == 0 and self.max_monthly == 0:
            return "未知"
        return f"{self.min_monthly}-{self.max_monthly}元/月"


class SalaryParser:
    """解析 Boss直聘薪资文本为标准化月薪范围。

    支持的格式：
    - X-YK（如 15-25K）
    - X-YK·N薪（如 15-25K·13薪）
    - 面议
    - X-Y元/天（日薪，换算为月薪）
    - X-Y万/年（年薪，换算为月薪）
    - X-Y元/时（时薪，换算为月薪）
    """

    # 薪资格式正则表达式
    _PATTERNS: list[tuple[str, str]] = [
        # X-YK·N薪 或 X-YK（月薪，最常见）
        (r"(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)K(?:·(\d+)薪)?", "monthly_k"),
        # X-Y万/年（年薪）
        (r"(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)万/年", "yearly_wan"),
        # X-Y元/天（日薪）
        (r"(\d+)-(\d+)元/天", "daily"),
        # X-Y元/时（时薪）
        (r"(\d+)-(\d+)元/时", "hourly"),
    ]

    def parse(self, text: str) -> SalaryResult:
        """解析薪资文本。

        Args:
            text: 原始薪资文本。

        Returns:
            SalaryResult 包含最低/最高月薪、是否面议、N薪信息。
        """
        text = text.strip()

        # 面议
        if text == "面议":
            return SalaryResult(is_negotiable=True)

        # 尝试每种格式
        for pattern, fmt in self._PATTERNS:
            match = re.search(pattern, text)
            if match:
                return self._parse_match(match, fmt)

        # 无法解析
        logger.warning("薪资格式无法解析: '%s'，返回默认值", text)
        return SalaryResult()

    def _parse_match(self, match: re.Match[str], fmt: str) -> SalaryResult:
        """根据格式解析匹配结果。"""
        groups = match.groups()

        if fmt == "monthly_k":
            low = float(groups[0]) * 1000
            high = float(groups[1]) * 1000
            months = int(groups[2]) if groups[2] else 12
            return SalaryResult(
                min_monthly=int(low),
                max_monthly=int(high),
                months_per_year=months,
            )

        if fmt == "yearly_wan":
            low = float(groups[0]) * 10000 / 12
            high = float(groups[1]) * 10000 / 12
            return SalaryResult(min_monthly=int(low), max_monthly=int(high))

        if fmt == "daily":
            low = int(groups[0]) * WORK_DAYS_PER_MONTH
            high = int(groups[1]) * WORK_DAYS_PER_MONTH
            return SalaryResult(min_monthly=int(low), max_monthly=int(high))

        if fmt == "hourly":
            low = int(groups[0]) * WORK_HOURS_PER_DAY * WORK_DAYS_PER_MONTH
            high = int(groups[1]) * WORK_HOURS_PER_DAY * WORK_DAYS_PER_MONTH
            return SalaryResult(min_monthly=int(low), max_monthly=int(high))

        return SalaryResult()


@dataclass(frozen=True)
class JobInfo:
    """职位信息。"""

    job_id: str
    title: str
    company: str
    salary_text: str
    salary: SalaryResult = field(default_factory=SalaryResult)
    boss_name: str = ""
    url: str = ""


class JobFilter:
    """根据配置条件筛选职位。"""

    def __init__(
        self,
        salary_min: int = 0,
        salary_max: int = 0,
        include_negotiable: bool = True,
        exclude_keywords: list[str] | None = None,
        exclude_companies: list[str] | None = None,
    ) -> None:
        """初始化筛选器。

        Args:
            salary_min: 最低薪资要求（元/月）。
            salary_max: 最高薪资要求（元/月），0 表示不限。
            include_negotiable: 是否包含面议岗位。
            exclude_keywords: 排除的关键词列表。
            exclude_companies: 排除的公司列表。
        """
        self._salary_min = salary_min
        self._salary_max = salary_max
        self._include_negotiable = include_negotiable
        self._exclude_keywords = [kw.lower() for kw in (exclude_keywords or [])]
        self._exclude_companies = [c.lower() for c in (exclude_companies or [])]

    def should_apply(self, job: JobInfo) -> tuple[bool, str]:
        """判断是否应该投递该职位。

        Args:
            job: 职位信息。

        Returns:
            (是否投递, 原因说明)。
        """
        # 面议检查
        if job.salary.is_negotiable:
            if not self._include_negotiable:
                return False, "面议岗位已排除"
            return True, "面议岗位（已允许）"

        # 薪资范围检查
        if self._salary_min > 0 and job.salary.max_monthly < self._salary_min:
            return False, f"薪资 {job.salary.range_text} 低于下限 {self._salary_min}"

        if self._salary_max > 0 and job.salary.min_monthly > self._salary_max:
            return False, f"薪资 {job.salary.range_text} 超过上限 {self._salary_max}"

        # 排除关键词检查
        title_lower = job.title.lower()
        for kw in self._exclude_keywords:
            if kw in title_lower:
                return False, f"标题包含排除关键词: {kw}"

        # 排除公司检查
        company_lower = job.company.lower()
        for company in self._exclude_companies:
            if company in company_lower:
                return False, f"公司名包含排除关键词: {company}"

        return True, "符合条件"
