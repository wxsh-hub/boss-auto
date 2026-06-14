"""薪资解析和职位筛选模块的单元测试。"""

from __future__ import annotations

from src.search.filters import JobFilter, JobInfo, SalaryParser, SalaryResult


class TestSalaryParser:
    """SalaryParser 的测试。"""

    def setup_method(self) -> None:
        self.parser = SalaryParser()

    def test_parse_monthly_k(self) -> None:
        """解析 X-YK 格式。"""
        result = self.parser.parse("15-25K")
        assert result.min_monthly == 15000
        assert result.max_monthly == 25000
        assert result.months_per_year == 12

    def test_parse_monthly_k_with_bonus(self) -> None:
        """解析 X-YK·N薪 格式。"""
        result = self.parser.parse("15-25K·13薪")
        assert result.min_monthly == 15000
        assert result.max_monthly == 25000
        assert result.months_per_year == 13

    def test_parse_monthly_k_15_bonus(self) -> None:
        """解析 X-YK·15薪 格式。"""
        result = self.parser.parse("20-30K·15薪")
        assert result.min_monthly == 20000
        assert result.max_monthly == 30000
        assert result.months_per_year == 15

    def test_parse_negotiable(self) -> None:
        """解析面议。"""
        result = self.parser.parse("面议")
        assert result.is_negotiable is True
        assert result.min_monthly == 0
        assert result.max_monthly == 0

    def test_parse_daily(self) -> None:
        """解析日薪格式。"""
        result = self.parser.parse("100-200元/天")
        expected_min = int(100 * 21.75)
        expected_max = int(200 * 21.75)
        assert result.min_monthly == expected_min
        assert result.max_monthly == expected_max

    def test_parse_yearly(self) -> None:
        """解析年薪格式。"""
        result = self.parser.parse("20-30万/年")
        expected_min = int(200000 / 12)
        expected_max = int(300000 / 12)
        assert result.min_monthly == expected_min
        assert result.max_monthly == expected_max

    def test_parse_hourly(self) -> None:
        """解析时薪格式。"""
        result = self.parser.parse("50-80元/时")
        expected_min = int(50 * 8 * 21.75)
        expected_max = int(80 * 8 * 21.75)
        assert result.min_monthly == expected_min
        assert result.max_monthly == expected_max

    def test_parse_unknown_format(self) -> None:
        """无法解析的格式返回默认值。"""
        result = self.parser.parse("未知格式")
        assert result.min_monthly == 0
        assert result.max_monthly == 0
        assert result.is_negotiable is False

    def test_parse_decimal_k(self) -> None:
        """解析小数 K 值。"""
        result = self.parser.parse("12.5-17.5K")
        assert result.min_monthly == 12500
        assert result.max_monthly == 17500


class TestSalaryResult:
    """SalaryResult 的测试。"""

    def test_range_text_normal(self) -> None:
        """正常薪资的 range_text。"""
        result = SalaryResult(min_monthly=15000, max_monthly=25000)
        assert result.range_text == "15000-25000元/月"

    def test_range_text_negotiable(self) -> None:
        """面议的 range_text。"""
        result = SalaryResult(is_negotiable=True)
        assert result.range_text == "面议"

    def test_range_text_unknown(self) -> None:
        """未知薪资的 range_text。"""
        result = SalaryResult()
        assert result.range_text == "未知"


class TestJobFilter:
    """JobFilter 的测试。"""

    def test_should_apply_within_range(self) -> None:
        """薪资在范围内应投递。"""
        f = JobFilter(salary_min=10000, salary_max=30000)
        job = JobInfo(
            job_id="1", title="Python开发", company="A公司",
            salary_text="15-25K", salary=SalaryResult(15000, 25000),
        )
        should, reason = f.should_apply(job)
        assert should is True

    def test_should_apply_below_min(self) -> None:
        """薪资低于下限应拒绝。"""
        f = JobFilter(salary_min=20000, salary_max=30000)
        job = JobInfo(
            job_id="1", title="Python开发", company="A公司",
            salary_text="10-15K", salary=SalaryResult(10000, 15000),
        )
        should, reason = f.should_apply(job)
        assert should is False
        assert "低于下限" in reason

    def test_should_apply_above_max(self) -> None:
        """薪资超过上限应拒绝。"""
        f = JobFilter(salary_min=10000, salary_max=20000)
        job = JobInfo(
            job_id="1", title="Python开发", company="A公司",
            salary_text="25-35K", salary=SalaryResult(25000, 35000),
        )
        should, reason = f.should_apply(job)
        assert should is False
        assert "超过上限" in reason

    def test_should_apply_negotiable_allowed(self) -> None:
        """面议岗位（允许）应投递。"""
        f = JobFilter(salary_min=10000, include_negotiable=True)
        job = JobInfo(
            job_id="1", title="Python开发", company="A公司",
            salary_text="面议", salary=SalaryResult(is_negotiable=True),
        )
        should, _ = f.should_apply(job)
        assert should is True

    def test_should_apply_negotiable_rejected(self) -> None:
        """面议岗位（不允许）应拒绝。"""
        f = JobFilter(include_negotiable=False)
        job = JobInfo(
            job_id="1", title="Python开发", company="A公司",
            salary_text="面议", salary=SalaryResult(is_negotiable=True),
        )
        should, reason = f.should_apply(job)
        assert should is False
        assert "面议" in reason

    def test_exclude_keyword_in_title(self) -> None:
        """标题包含排除关键词应拒绝。"""
        f = JobFilter(exclude_keywords=["外包", "驻场"])
        job = JobInfo(
            job_id="1", title="Python开发（外包）", company="A公司",
            salary_text="15-25K", salary=SalaryResult(15000, 25000),
        )
        should, reason = f.should_apply(job)
        assert should is False
        assert "外包" in reason

    def test_exclude_company(self) -> None:
        """公司名包含排除关键词应拒绝。"""
        f = JobFilter(exclude_companies=["某外包公司"])
        job = JobInfo(
            job_id="1", title="Python开发", company="某外包公司A",
            salary_text="15-25K", salary=SalaryResult(15000, 25000),
        )
        should, reason = f.should_apply(job)
        assert should is False
        assert "某外包公司" in reason

    def test_no_salary_limit(self) -> None:
        """不限薪资时应投递。"""
        f = JobFilter()
        job = JobInfo(
            job_id="1", title="Python开发", company="A公司",
            salary_text="5-8K", salary=SalaryResult(5000, 8000),
        )
        should, _ = f.should_apply(job)
        assert should is True
