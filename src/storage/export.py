"""数据导出模块。

支持将投递记录导出为 CSV 和 Excel 格式。
"""

from __future__ import annotations

import csv
import logging
from pathlib import Path

from src.storage.database import Database

logger = logging.getLogger(__name__)


def export_csv(db: Database, output_path: str = "data/投递记录.csv") -> str:
    """导出投递记录为 CSV 文件。

    Args:
        db: 数据库实例。
        output_path: 输出文件路径。

    Returns:
        导出文件的路径。
    """
    records = db.get_all_applied()
    if not records:
        logger.warning("没有投递记录可导出")
        return ""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["job_id", "company", "position", "salary", "status", "greeting", "applied_at"]

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            # 只导出指定字段
            row = {k: record.get(k, "") for k in fieldnames}
            writer.writerow(row)

    logger.info("已导出 %d 条记录到 %s", len(records), output_path)
    return output_path


def export_excel(db: Database, output_path: str = "data/投递记录.xlsx") -> str:
    """导出投递记录为 Excel 文件。

    Args:
        db: 数据库实例。
        output_path: 输出文件路径。

    Returns:
        导出文件的路径。
    """
    try:
        import openpyxl
    except ImportError:
        logger.error("openpyxl 未安装，无法导出 Excel 格式")
        return ""

    records = db.get_all_applied()
    if not records:
        logger.warning("没有投递记录可导出")
        return ""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "投递记录"

    # 表头
    headers = ["职位ID", "公司", "岗位", "薪资", "状态", "招呼语", "投递时间"]
    ws.append(headers)

    # 数据
    for record in records:
        ws.append([
            record.get("job_id", ""),
            record.get("company", ""),
            record.get("position", ""),
            record.get("salary", ""),
            record.get("status", ""),
            record.get("greeting", ""),
            record.get("applied_at", ""),
        ])

    wb.save(output_path)
    logger.info("已导出 %d 条记录到 %s", len(records), output_path)
    return output_path
