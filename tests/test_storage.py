"""数据库存储模块的单元测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.storage.database import Database


@pytest.fixture
def db(tmp_path: Path) -> Database:
    """创建临时数据库。"""
    db_path = tmp_path / "test.db"
    return Database(str(db_path))


class TestDatabase:
    """Database 的测试。"""

    def test_record_and_check_applied(self, db: Database) -> None:
        """记录投递后应能查到。"""
        assert db.is_applied("job_001") is False
        db.record_apply("job_001", "公司A", "Python开发", "15-25K", "你好")
        assert db.is_applied("job_001") is True

    def test_dedup(self, db: Database) -> None:
        """同一职位 ID 不应重复记录。"""
        db.record_apply("job_001", "公司A", "Python开发")
        db.record_apply("job_001", "公司A", "Python开发")  # 重复
        records = db.get_all_applied()
        assert len(records) == 1

    def test_record_search(self, db: Database) -> None:
        """记录搜索历史。"""
        db.record_search("Python", "北京", 42)
        # 不抛异常即通过

    def test_daily_stats(self, db: Database) -> None:
        """每日统计递增。"""
        assert db.get_today_stats()["apply_count"] == 0
        db.record_apply("job_001", "公司A", "Python开发")
        assert db.get_today_stats()["apply_count"] == 1
        db.record_apply("job_002", "公司B", "Go开发")
        assert db.get_today_stats()["apply_count"] == 2

    def test_captcha_count(self, db: Database) -> None:
        """验证码计数。"""
        db.increment_captcha()
        db.increment_captcha()
        assert db.get_today_stats()["captcha_count"] == 2

    def test_get_apply_count_today(self, db: Database) -> None:
        """获取今日投递数。"""
        assert db.get_apply_count_today() == 0
        db.record_apply("job_001", "公司A", "Python开发")
        assert db.get_apply_count_today() == 1

    def test_get_all_applied_empty(self, db: Database) -> None:
        """空数据库返回空列表。"""
        assert db.get_all_applied() == []

    def test_get_all_applied_with_records(self, db: Database) -> None:
        """获取所有投递记录。"""
        db.record_apply("job_001", "公司A", "Python开发", "15-25K")
        db.record_apply("job_002", "公司B", "Go开发", "20-30K")
        records = db.get_all_applied()
        assert len(records) == 2
        job_ids = {r["job_id"] for r in records}
        assert job_ids == {"job_001", "job_002"}

    def test_close(self, db: Database) -> None:
        """关闭数据库不应抛异常。"""
        db.close()
