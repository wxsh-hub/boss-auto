"""配置加载模块的单元测试。"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from src.config import AppConfig, load_config, load_selectors
from src.exceptions import ConfigFileNotFoundError, ConfigValidationError


@pytest.fixture
def valid_config_data() -> dict:
    """有效的配置数据。"""
    return {
        "search": {
            "keywords": ["Python开发"],
            "cities": ["北京"],
        },
        "apply": {
            "greeting_templates": ["你好"],
        },
    }


@pytest.fixture
def config_file(tmp_path: Path, valid_config_data: dict) -> Path:
    """创建临时配置文件。"""
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.dump(valid_config_data, allow_unicode=True), encoding="utf-8")
    return config_path


@pytest.fixture
def selectors_file(tmp_path: Path) -> Path:
    """创建临时选择器文件。"""
    selectors = {
        "login": {"qr_code": ".qrcode"},
        "search": {"job_card": ".job-card"},
    }
    path = tmp_path / "selectors.yaml"
    path.write_text(yaml.dump(selectors, allow_unicode=True), encoding="utf-8")
    return path


class TestLoadConfig:
    """load_config 函数的测试。"""

    def test_load_valid_config(self, config_file: Path) -> None:
        """加载有效配置应返回 AppConfig 对象。"""
        config = load_config(config_file)
        assert isinstance(config, AppConfig)
        assert config.search.keywords == ["Python开发"]
        assert config.search.cities == ["北京"]

    def test_config_file_not_found(self, tmp_path: Path) -> None:
        """配置文件不存在时应抛出 ConfigFileNotFoundError。"""
        with pytest.raises(ConfigFileNotFoundError):
            load_config(tmp_path / "nonexistent.yaml")

    def test_invalid_yaml(self, tmp_path: Path) -> None:
        """YAML 格式错误时应抛出 ConfigValidationError。"""
        config_path = tmp_path / "bad.yaml"
        config_path.write_text("{{invalid yaml", encoding="utf-8")
        with pytest.raises(ConfigValidationError):
            load_config(config_path)

    def test_missing_required_fields(self, tmp_path: Path) -> None:
        """缺少必填字段时应抛出 ConfigValidationError。"""
        config_path = tmp_path / "incomplete.yaml"
        config_path.write_text(yaml.dump({"browser": {}}), encoding="utf-8")
        with pytest.raises(ConfigValidationError):
            load_config(config_path)

    def test_default_values(self, config_file: Path) -> None:
        """未指定的可选字段应使用默认值。"""
        config = load_config(config_file)
        assert config.browser.headless is False
        assert config.browser.slow_mo == 100
        assert config.apply.max_daily == 50
        assert config.search.salary_min == 0

    def test_custom_values(self, tmp_path: Path) -> None:
        """自定义值应覆盖默认值。"""
        data = {
            "browser": {"headless": True, "slow_mo": 200},
            "search": {"keywords": ["Go"], "cities": ["上海"]},
            "apply": {
                "greeting_templates": ["模板1", "模板2"],
                "max_daily": 30,
            },
        }
        config_path = tmp_path / "custom.yaml"
        config_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        config = load_config(config_path)
        assert config.browser.headless is True
        assert config.browser.slow_mo == 200
        assert config.apply.max_daily == 30


class TestLoadSelectors:
    """load_selectors 函数的测试。"""

    def test_load_valid_selectors(self, selectors_file: Path) -> None:
        """加载有效选择器文件应返回字典。"""
        selectors = load_selectors(selectors_file)
        assert isinstance(selectors, dict)
        assert "login" in selectors
        assert selectors["login"]["qr_code"] == ".qrcode"

    def test_selectors_file_not_found(self, tmp_path: Path) -> None:
        """选择器文件不存在时应抛出 ConfigFileNotFoundError。"""
        with pytest.raises(ConfigFileNotFoundError):
            load_selectors(tmp_path / "nonexistent.yaml")
