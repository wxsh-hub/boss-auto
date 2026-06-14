"""自定义异常模块。

定义项目中所有自定义异常，提供统一的错误类型体系。
"""

from __future__ import annotations


class BossBotError(Exception):
    """项目基础异常类。"""


class ConfigError(BossBotError):
    """配置相关错误。"""


class ConfigFileNotFoundError(ConfigError):
    """配置文件不存在。"""


class ConfigValidationError(ConfigError):
    """配置验证失败。"""


class BrowserError(BossBotError):
    """浏览器相关错误。"""


class BrowserLaunchError(BrowserError):
    """浏览器启动失败。"""


class PageStructureError(BrowserError):
    """页面结构变更导致选择器失效。"""


class LoginError(BossBotError):
    """登录相关错误。"""


class LoginTimeoutError(LoginError):
    """登录超时（二维码过期等）。"""


class SessionExpiredError(LoginError):
    """会话过期，需要重新登录。"""


class CaptchaError(BossBotError):
    """验证码相关错误。"""


class CaptchaDetectedError(CaptchaError):
    """检测到验证码，需要人工处理。"""


class SalaryParseError(BossBotError):
    """薪资文本解析失败。"""


class SearchError(BossBotError):
    """职位搜索相关错误。"""


class ApplyError(BossBotError):
    """投递相关错误。"""


class DailyLimitReachedError(ApplyError):
    """已达到每日投递上限。"""


class StorageError(BossBotError):
    """数据存储相关错误。"""
