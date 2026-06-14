"""SQLite 数据库模块。

管理投递记录、搜索历史、每日统计的存储与查询。
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class Database:
    """SQLite 数据库管理器。

    负责建表、CRUD 操作和去重查询。
    """

    def __init__(self, db_path: str = "data/applied_jobs.db") -> None:
        """初始化数据库。

        Args:
            db_path: SQLite 数据库文件路径。
        """
        self._db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        """创建数据表（如不存在）。"""
        cursor = self._conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applied_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                company TEXT NOT NULL,
                position TEXT NOT NULL,
                salary TEXT,
                greeting TEXT,
                status TEXT DEFAULT 'applied',
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                city TEXT NOT NULL,
                result_count INTEGER DEFAULT 0,
                searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                date TEXT PRIMARY KEY,
                apply_count INTEGER DEFAULT 0,
                browse_count INTEGER DEFAULT 0,
                captcha_count INTEGER DEFAULT 0,
                error_count INTEGER DEFAULT 0
            )
        """)

        self._conn.commit()
        logger.debug("数据库表已初始化: %s", self._db_path)

    def is_applied(self, job_id: str) -> bool:
        """检查职位是否已投递。

        Args:
            job_id: 职位 ID。

        Returns:
            True 表示已投递。
        """
        cursor = self._conn.cursor()
        cursor.execute("SELECT 1 FROM applied_jobs WHERE job_id = ?", (job_id,))
        return cursor.fetchone() is not None

    def record_apply(
        self,
        job_id: str,
        company: str,
        position: str,
        salary: str = "",
        greeting: str = "",
        status: str = "applied",
    ) -> None:
        """记录一次投递。

        Args:
            job_id: 职位 ID。
            company: 公司名称。
            position: 岗位名称。
            salary: 薪资文本。
            greeting: 发送的招呼语。
            status: 投递状态。
        """
        try:
            cursor = self._conn.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO applied_jobs
                   (job_id, company, position, salary, greeting, status, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (job_id, company, position, salary, greeting, status, datetime.now().isoformat()),
            )
            self._conn.commit()

            # 更新每日统计
            self._increment_daily_stat("apply_count")
            logger.debug("投递记录已保存: %s @ %s", position, company)

        except sqlite3.Error as e:
            logger.error("保存投递记录失败: %s", e)

    def record_search(self, keyword: str, city: str, result_count: int) -> None:
        """记录一次搜索。

        Args:
            keyword: 搜索关键词。
            city: 城市。
            result_count: 结果数量。
        """
        try:
            cursor = self._conn.cursor()
            cursor.execute(
                "INSERT INTO search_history (keyword, city, result_count) VALUES (?, ?, ?)",
                (keyword, city, result_count),
            )
            self._conn.commit()
        except sqlite3.Error as e:
            logger.error("保存搜索记录失败: %s", e)

    def increment_captcha(self) -> None:
        """验证码计数 +1。"""
        self._increment_daily_stat("captcha_count")

    def increment_browse(self) -> None:
        """浏览计数 +1。"""
        self._increment_daily_stat("browse_count")

    def increment_error(self) -> None:
        """错误计数 +1。"""
        self._increment_daily_stat("error_count")

    def get_today_stats(self) -> dict[str, int]:
        """获取今日统计数据。

        Returns:
            包含 apply_count, browse_count, captcha_count, error_count 的字典。
        """
        today = datetime.now().strftime("%Y-%m-%d")
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM daily_stats WHERE date = ?", (today,))
        row = cursor.fetchone()

        if row:
            return {
                "apply_count": row["apply_count"],
                "browse_count": row["browse_count"],
                "captcha_count": row["captcha_count"],
                "error_count": row["error_count"],
            }
        return {"apply_count": 0, "browse_count": 0, "captcha_count": 0, "error_count": 0}

    def get_all_applied(self) -> list[dict[str, str]]:
        """获取所有投递记录。

        Returns:
            投递记录列表。
        """
        cursor = self._conn.cursor()
        cursor.execute("SELECT * FROM applied_jobs ORDER BY applied_at DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def get_apply_count_today(self) -> int:
        """获取今日投递数。

        Returns:
            今日投递数。
        """
        stats = self.get_today_stats()
        return stats["apply_count"]

    def _increment_daily_stat(self, field: str) -> None:
        """递增每日统计字段。"""
        today = datetime.now().strftime("%Y-%m-%d")
        try:
            cursor = self._conn.cursor()
            cursor.execute(
                f"""INSERT INTO daily_stats (date, {field})
                    VALUES (?, 1)
                    ON CONFLICT(date) DO UPDATE SET {field} = {field} + 1""",
                (today,),
            )
            self._conn.commit()
        except sqlite3.Error as e:
            logger.error("更新每日统计失败: %s", e)

    def close(self) -> None:
        """关闭数据库连接。"""
        self._conn.close()
        logger.debug("数据库连接已关闭")
