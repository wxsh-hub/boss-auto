"""招呼语模板管理模块。

支持多模板随机选择和变量替换。
"""

from __future__ import annotations

import logging
import random
from collections import defaultdict

logger = logging.getLogger(__name__)


class GreetingManager:
    """管理招呼语模板。"""

    # 默认值映射，变量缺失时使用
    _DEFAULTS: dict[str, str] = {
        "position": "贵司岗位",
        "company": "贵司",
        "boss_name": "",
        "my_name": "",
        "experience": "",
    }

    def __init__(
        self,
        templates: list[str],
        my_name: str = "",
        experience: str = "",
    ) -> None:
        """初始化招呼语管理器。

        Args:
            templates: 招呼语模板列表。
            my_name: 我的名字。
            experience: 我的工作年限。
        """
        self._templates = templates
        self._my_name = my_name
        self._experience = experience

    def render(
        self,
        position: str = "",
        company: str = "",
        boss_name: str = "",
    ) -> str:
        """随机选择模板并渲染。

        Args:
            position: 岗位名称。
            company: 公司名称。
            boss_name: Boss 称呼。

        Returns:
            渲染后的招呼语文本。
        """
        template = random.choice(self._templates)

        variables: dict[str, str] = {
            **self._DEFAULTS,
            "position": position,
            "company": company,
            "boss_name": boss_name,
            "my_name": self._my_name,
            "experience": self._experience,
        }

        safe_vars = defaultdict(lambda: "", variables)
        result = template.format_map(safe_vars)

        # 清理可能产生的多余标点
        result = _clean_punctuation(result)

        logger.debug("渲染招呼语: '%s'（变量: %s）", result[:50], variables)
        return result


def _clean_punctuation(text: str) -> str:
    """清理文本中连续的标点符号。

    Args:
        text: 原始文本。

    Returns:
        清理后的文本。
    """
    import re

    # 清理连续的中文标点
    text = re.sub(r"[，。、]{2,}", "，", text)
    # 清理句尾多余逗号
    text = text.rstrip("，") + "。" if text and not text.endswith("。") else text
    return text
