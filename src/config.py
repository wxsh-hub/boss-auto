"""配置加载与验证模块。

使用 Pydantic 验证 YAML 配置文件，提供类型安全的配置访问。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from src.exceptions import ConfigFileNotFoundError, ConfigValidationError


class BrowserConfig(BaseModel):
    """浏览器配置。"""

    headless: bool = False
    slow_mo: int = Field(default=100, ge=0)
    viewport_width: int = Field(default=1920, gt=0)
    viewport_height: int = Field(default=1080, gt=0)
    user_data_dir: str = "data/browser_context"


class SearchConfig(BaseModel):
    """搜索条件配置。"""

    keywords: list[str] = Field(..., min_length=1)
    cities: list[str] = Field(..., min_length=1)
    salary_min: int = Field(default=0, ge=0)
    salary_max: int = Field(default=0, ge=0)
    include_salary_negotiable: bool = True
    experience: str | None = None
    education: str | None = None
    job_type: str | None = None
    company_size_min: int | None = None
    company_size_max: int | None = None
    funding_stages: list[str] | None = None
    exclude_keywords: list[str] = Field(default_factory=list)
    exclude_companies: list[str] = Field(default_factory=list)


class ApplyConfig(BaseModel):
    """投递策略配置。"""

    my_name: str = ""
    experience: str = ""
    max_daily: int = Field(default=50, gt=0)
    interval_min: int = Field(default=15, gt=0)
    interval_max: int = Field(default=45, gt=0)
    page_stay_min: int = Field(default=3, gt=0)
    page_stay_max: int = Field(default=8, gt=0)
    rest_after: int = Field(default=10, gt=0)
    rest_duration_min: int = Field(default=5, gt=0)
    rest_duration_max: int = Field(default=15, gt=0)
    greeting_templates: list[str] = Field(..., min_length=1)


class AppConfig(BaseModel):
    """应用总配置。"""

    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    search: SearchConfig
    apply: ApplyConfig


def load_config(config_path: str | Path = "config/config.yaml") -> AppConfig:
    """加载并验证配置文件。

    Args:
        config_path: 配置文件路径。

    Returns:
        验证通过的配置对象。

    Raises:
        ConfigFileNotFoundError: 配置文件不存在。
        ConfigValidationError: 配置验证失败。
    """
    path = Path(config_path)

    if not path.exists():
        raise ConfigFileNotFoundError(
            f"配置文件不存在: {path}，请从 config.example.yaml 复制并修改"
        )

    try:
        with open(path, encoding="utf-8") as f:
            raw: dict[str, Any] = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise ConfigValidationError(f"配置文件 YAML 解析失败: {e}") from e

    try:
        return AppConfig.model_validate(raw)
    except ValidationError as e:
        raise ConfigValidationError(f"配置验证失败:\n{e}") from e


def load_selectors(selectors_path: str | Path = "config/selectors.yaml") -> dict[str, Any]:
    """加载页面选择器配置。

    Args:
        selectors_path: 选择器配置文件路径。

    Returns:
        选择器字典。

    Raises:
        ConfigFileNotFoundError: 选择器文件不存在。
    """
    path = Path(selectors_path)

    if not path.exists():
        raise ConfigFileNotFoundError(f"选择器文件不存在: {path}")

    try:
        with open(path, encoding="utf-8") as f:
            result: dict[str, Any] = yaml.safe_load(f) or {}
            return result
    except yaml.YAMLError as e:
        raise ConfigValidationError(f"选择器文件 YAML 解析失败: {e}") from e
