"""招呼语模板模块的单元测试。"""

from __future__ import annotations

from collections import defaultdict


def render_greeting(template: str, variables: dict[str, str]) -> str:
    """渲染招呼语模板，变量缺失时用空字符串替代。

    这是 greeting.py 中 render_greeting 函数的独立版本，用于单元测试。
    """
    safe_vars = defaultdict(lambda: "", variables)
    return template.format_map(safe_vars)


class TestRenderGreeting:
    """render_greeting 函数的测试。"""

    def test_basic_render(self) -> None:
        """基本变量替换应正常工作。"""
        template = "您好，我是{my_name}，对{position}岗位感兴趣"
        result = render_greeting(template, {"my_name": "张三", "position": "Python开发"})
        assert result == "您好，我是张三，对Python开发岗位感兴趣"

    def test_missing_variable_uses_empty(self) -> None:
        """缺失的变量应替换为空字符串。"""
        template = "您好{boss_name}，我是{my_name}"
        result = render_greeting(template, {"my_name": "张三"})
        assert result == "您好，我是张三"

    def test_all_variables(self) -> None:
        """所有变量都应正确替换。"""
        template = "{my_name} {experience} {position} {company} {boss_name}"
        variables = {
            "my_name": "张三",
            "experience": "5年",
            "position": "Python开发",
            "company": "某科技公司",
            "boss_name": "王经理",
        }
        result = render_greeting(template, variables)
        assert result == "张三 5年 Python开发 某科技公司 王经理"

    def test_empty_template(self) -> None:
        """空模板应返回空字符串。"""
        result = render_greeting("", {"my_name": "张三"})
        assert result == ""

    def test_no_variables(self) -> None:
        """没有变量的模板应原样返回。"""
        template = "您好，我对贵司岗位很感兴趣"
        result = render_greeting(template, {})
        assert result == template

    def test_multiple_same_variable(self) -> None:
        """同一变量出现多次应全部替换。"""
        template = "{position}和{position}都行"
        result = render_greeting(template, {"position": "Python"})
        assert result == "Python和Python都行"
