# Boss直聘自动求职机器人 — 项目计划书

> 创建日期：2026-06-14
> 技术栈：Python 3.12 + Playwright
> 运行方式：本地手动运行

---

## 一、项目概述

### 1.1 目标

开发一个 Boss直聘自动求职机器人，能够：
1. 自动登录 Boss直聘（扫码登录，保持会话）
2. 根据配置的求职条件自动搜索职位
3. 筛选符合要求的岗位
4. 自动发送招呼语完成投递
5. 记录投递历史，避免重复投递

### 1.2 技术可行性

**结论：技术上可行，但存在中高风险。**

| 风险 | 等级 | 说明 |
|------|------|------|
| 账号封禁 | 高 | Boss直聘有行为风控，需保守频率 |
| 验证码 | 高 | 投递操作易触发滑块验证 |
| 页面结构变更 | 中 | React SPA，class 名为哈希值 |
| 网络不稳定 | 中 | 需要重试机制 |

---

## 二、实现目标与验收标准

### 2.1 核心目标（Must Have）

| 编号 | 目标 | 验收标准 |
|------|------|----------|
| G-01 | 自动登录 | 扫码登录成功，重启后会话保持 |
| G-02 | 职位搜索 | 根据关键词、城市、薪资范围搜索职位 |
| G-03 | 职位筛选 | 薪资解析准确率 > 95%，支持排除关键词 |
| G-04 | 自动投递 | 点击"立即沟通"并发送招呼语 |
| G-05 | 去重投递 | 已投递岗位不会重复投递（SQLite 记录） |
| G-06 | 验证码处理 | 检测到验证码后暂停，等用户手动完成 |
| G-07 | 日志记录 | 所有操作有日志，支持导出投递记录 |

### 2.2 扩展目标（Nice to Have）

| 编号 | 目标 | 说明 |
|------|------|------|
| G-08 | 每日统计 | 投递数、成功率、验证码次数、耗时 |
| G-09 | 配置热加载 | 运行时修改配置无需重启 |
| G-10 | 数据导出 | 导出为 CSV / Excel 格式 |
| G-11 | 优雅退出 | Ctrl+C 中断时保存状态、清理资源 |

---

## 三、项目结构

```
boss/
├── PROJECT.md                   # 本文件 — 项目计划书
├── CODING_STANDARDS.md          # 代码规范
├── requirements.txt             # Python 依赖
├── pyproject.toml               # 项目元数据
├── run.py                       # 启动入口
│
├── config/
│   ├── config.yaml              # 主配置（搜索条件、投递策略、频率控制）
│   ├── config.example.yaml      # 配置示例（提交到 Git）
│   └── selectors.yaml           # 页面元素选择器（页面变更时只改这里）
│
├── src/
│   ├── __init__.py
│   ├── app.py                   # 应用主流程编排
│   ├── config.py                # 配置加载与验证（Pydantic）
│   ├── exceptions.py            # 自定义异常（PageStructureError、SalaryParseError 等）
│   │
│   ├── browser/
│   │   ├── __init__.py
│   │   ├── manager.py           # 浏览器生命周期（启动、关闭、持久化）
│   │   ├── stealth.py           # 反检测（navigator.webdriver、Canvas 指纹）
│   │   └── human.py             # 人类行为模拟（随机延迟、鼠标轨迹、滚动）
│   │
│   ├── auth/
│   │   ├── __init__.py
│   │   └── login.py             # 扫码登录、会话管理、登录状态检测
│   │
│   ├── search/
│   │   ├── __init__.py
│   │   ├── job_search.py        # 搜索流程（URL 构造、翻页、结果解析）
│   │   └── filters.py           # 筛选逻辑（薪资解析、关键词匹配）
│   │
│   ├── apply/
│   │   ├── __init__.py
│   │   ├── job_apply.py         # 投递流程（详情页 -> 沟通 -> 发送）
│   │   └── greeting.py          # 招呼语模板管理
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py          # SQLite 数据库（建表、CRUD、去重）
│   │   └── export.py            # 数据导出（CSV / Excel）
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py            # 日志系统（文件 + 控制台，结构化输出）
│       ├── retry.py             # 重试机制（指数退避）
│       └── captcha.py           # 验证码检测与暂停
│
├── data/                        # 运行时数据（不提交 Git，目录结构由程序启动时自动创建）
│   ├── .gitkeep                 # 确保空目录被 Git 跟踪
│   ├── browser_context/         # 浏览器持久化数据
│   ├── applied_jobs.db          # SQLite 数据库
│   └── logs/                    # 日志文件
│
├── tests/
│   ├── __init__.py
│   ├── test_config.py           # 配置加载测试
│   ├── test_filters.py          # 薪资解析、筛选逻辑测试
│   ├── test_storage.py          # 数据库 CRUD 测试
│   ├── test_greeting.py         # 招呼语模板测试
│   └── test_retry.py            # 重试机制测试
│
└── .gitignore
```

---

## 四、代码规范

### 4.1 Python 版本与类型

- **Python 版本**：3.12
- **类型注解**：所有函数必须有完整的参数和返回值类型注解
- **使用 `from __future__ import annotations`** 延迟注解求值

```python
from __future__ import annotations

def parse_salary(text: str) -> tuple[int, int]:
    """解析薪资文本，返回 (最低, 最高) 元/月。"""
    ...
```

### 4.2 格式化与检查工具

| 工具 | 用途 | 配置 |
|------|------|------|
| **Ruff** | Linter + Formatter（替代 flake8 + black + isort） | `pyproject.toml` |
| **mypy** | 静态类型检查 | `strict` 模式 |

```toml
# pyproject.toml — 完整配置

[project]
name = "boss-auto-apply"
version = "0.1.0"
description = "Boss直聘自动求职机器人"
requires-python = ">=3.12"
dependencies = [
    "playwright>=1.40.0",
    "playwright-stealth>=1.0.0",
    "pyyaml>=6.0",
    "pydantic>=2.0",
    "rich>=13.0",
    "openpyxl>=3.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "ruff>=0.1.0",
    "mypy>=1.5",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "UP", "B", "A", "SIM", "TCH"]

[tool.mypy]
python_version = "3.12"
strict = true

[tool.pytest.ini_options]
asyncio_mode = "auto"          # 所有 async test 自动使用 asyncio
```

### 4.3 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 模块/文件名 | snake_case | `job_search.py`, `human.py` |
| 类名 | PascalCase | `BrowserManager`, `JobFilter` |
| 函数/方法 | snake_case | `parse_salary()`, `send_greeting()` |
| 常量 | UPPER_SNAKE_CASE | `MAX_DAILY_APPLY = 50` |
| 私有成员 | 单下划线前缀 | `_internal_method()` |
| 配置字段 | snake_case | `salary_min`, `max_daily` |

### 4.4 文件组织

- **每个文件不超过 300 行**，超过则拆分
- **每个类不超过 150 行**
- **每个函数不超过 40 行**
- **单一职责**：一个模块只做一件事

### 4.5 错误处理

```python
# ✅ 正确：捕获具体异常，提供上下文
try:
    element = page.locator(".job-card")
    await element.click()
except TimeoutError:
    logger.warning("职位卡片未找到，可能页面结构已变更")
    raise PageStructureError("职位卡片选择器失效，请更新 selectors.yaml")

# ❌ 错误：裸 except 吞掉异常
try:
    element.click()
except:
    pass
```

规则：
- **禁止裸 `except`** — 必须捕获具体异常类型
- **禁止静默吞掉异常** — 至少要记录日志
- **异常要提供上下文** — 说明发生了什么、可能的原因、怎么修复

### 4.6 异步编程

- 所有 Playwright 操作使用 `async/await`
- 使用 `asyncio.gather()` 并行执行无依赖的异步操作
- 使用 `asyncio.Semaphore` 控制并发数
- **注意：** 多个关键词搜索之间需要间隔，避免触发频率限制，因此用顺序执行更安全

```python
async def search_jobs(page: Page, keywords: list[str]) -> list[Job]:
    """搜索职位列表。顺序搜索，关键词之间加随机间隔。"""
    results: list[Job] = []
    for keyword in keywords:
        jobs = await _search_single_keyword(page, keyword)
        results.extend(jobs)
        await asyncio.sleep(random.uniform(2, 5))
    return results
```

### 4.7 配置管理

- 使用 **YAML** 文件存储配置
- 使用 **Pydantic** 做配置验证
- 敏感信息（如 Cookie）不写入配置文件，由浏览器上下文管理

```python
from pydantic import BaseModel, Field

class SearchConfig(BaseModel):
    keywords: list[str] = Field(..., min_length=1)
    cities: list[str] = Field(..., min_length=1)
    salary_min: int = Field(ge=0)
    salary_max: int = Field(ge=0)
    exclude_keywords: list[str] = Field(default_factory=list)
```

### 4.8 日志规范

```python
import logging

logger = logging.getLogger(__name__)

# ✅ 正确：结构化、有上下文
logger.info("搜索完成", extra={"keyword": "Python", "city": "北京", "count": 42})
logger.warning("薪资解析失败，跳过该职位", extra={"raw_text": "面议", "job_id": "123"})

# ❌ 错误：信息不足
logger.info("done")
logger.warning("error")
```

### 4.9 注释与文档

- **模块级**：文件顶部用 docstring 说明模块用途
- **类级**：每个类必须有 docstring
- **函数级**：公共函数必须有 docstring（Google 风格）
- **行内注释**：解释"为什么"，而非"做什么"

```python
class SalaryParser:
    """解析 Boss直聘的薪资文本为标准化的数值范围。"""

    def parse(self, text: str) -> tuple[int, int]:
        """解析薪资文本。

        Args:
            text: 原始薪资文本，如 "15-25K"、"面议"、"15-25K·13薪"

        Returns:
            (最低月薪, 最高月薪)，单位元。面议返回 (0, 0)。

        Raises:
            SalaryParseError: 无法识别的薪资格式。
        """
```

### 4.10 Git 提交规范

```
<type>: <description>

类型（type）：
  feat     — 新功能
  fix      — 修复
  refactor — 重构
  docs     — 文档
  test     — 测试
  chore    — 杂项（依赖更新、配置调整）
  perf     — 性能优化

示例：
  feat: 实现职位搜索模块
  fix: 修复薪资解析对"面议"的处理
  refactor: 提取人类行为模拟为独立模块
  docs: 更新项目计划书和代码规范
```

---

## 五、技术方案摘要

### 5.1 登录方案

```
首次运行 → 打开浏览器 → 用户扫码 → 检测登录成功 → 保存 storage_state
后续运行 → 加载 storage_state → 检查登录状态 → 过期则重新扫码
```

**边界情况处理：**

| 场景 | 处理方式 |
|------|----------|
| 二维码过期（约 60 秒） | 自动刷新二维码，重新等待，最多重试 3 次 |
| 网络超时 | 指数退避重试，最多 5 次后报错退出 |
| 登录后弹出"完善简历"弹窗 | 检测弹窗并关闭（selectors.yaml 中配置选择器） |
| 登录后弹出广告/活动弹窗 | 检测并关闭 |
| Cookie 部分失效（如需要重新验证手机号） | 检测异常页面，触发重新登录流程 |

### 5.2 频率控制

| 参数 | 值 | 说明 |
|------|----|------|
| 操作间隔 | 15-45 秒 | 正态分布随机 |
| 页面停留 | 3-8 秒 | 模拟阅读 |
| 每日上限 | 50 次 | 可配置 |
| 连续投递休息 | 10 次后休息 5-15 分钟 | 防止行为异常 |
| 验证码触发 | 暂停 + 提示音 | 等待人工处理 |

### 5.3 元素定位策略

```
优先级：
1. data-testid / data-v-* 属性（最稳定）
2. ARIA role + text 组合（语义化）
3. CSS 选择器（fallback）
4. XPath（最后手段）

所有选择器集中定义在 config/selectors.yaml
页面变更时只改配置，不改代码
```

### 5.4 数据存储

```
SQLite 单文件数据库：data/applied_jobs.db

表结构：
- applied_jobs: 职位ID、公司、岗位、薪资、投递时间、状态
- search_history: 搜索条件、结果数、时间
- daily_stats: 投递数、浏览数、验证码次数
```

---

## 六、技术决策与待确认项

> 以下是对关键技术问题和功能细节的决策记录。

### 6.1 反检测策略

**决策：使用 `playwright-stealth` 库为主，必要时手动补充。**

| 方案 | 优点 | 缺点 |
|------|------|------|
| `playwright-stealth` 库 | 开箱即用、社区维护、覆盖常见检测点 | 可能不够全面，更新滞后 |
| 手动注入 JS | 完全可控、可针对性绕过 | 维护成本高、需要持续跟踪反爬技术 |

**实施策略：**
1. 优先使用 `playwright-stealth` 库，一行代码搞定大部分检测
2. 如果发现某个检测点未覆盖（如特定的 Canvas 指纹检测），再手动注入补充
3. `stealth.py` 封装为统一接口，底层方案可替换

```python
# src/browser/stealth.py
from playwright_stealth import stealth_async

async def apply_stealth(page: Page) -> None:
    """应用反检测策略。"""
    await stealth_async(page)
    # 如需补充，在此处添加手动注入
```

新增依赖：
```txt
playwright-stealth>=1.0.0
```

### 6.1.1 运行模式

**决策：默认 headed（有界面）模式，配置中可选 headless。**

| 场景 | 模式 | 原因 |
|------|------|------|
| 首次登录 | **必须 headed** | 需要扫码 |
| 日常运行 | **建议 headed** | 遇到验证码方便人工处理 |
| CI / 定时任务 | headless | 无法弹出浏览器窗口（但验证码会阻塞） |

```yaml
browser:
  headless: false  # 默认 headed
```

### 6.2 薪资解析

**决策：覆盖所有常见格式，无法解析的跳过（不排除）。**

Boss直聘上实际出现的薪资格式：

| 格式 | 示例 | 解析结果 |
|------|------|----------|
| X-YK | 15-25K | (15000, 25000) |
| X-YK·N薪 | 15-25K·13薪 | (15000, 25000)，记录13薪 |
| X-YK·N薪 | 15-25K·15薪 | (15000, 25000)，记录15薪 |
| 面议 | 面议 | (0, 0)，标记为面议 |
| X-Y元/天 | 100-200元/天 | (100×21.75, 200×21.75) → 月薪换算 |
| X-Y万/年 | 20-30万/年 | (200000÷12, 300000÷12) → 月薪换算 |
| X-Y元/时 | 50-80元/时 | (50×8×21.75, 80×8×21.75) → 月薪换算 |

**处理规则：**
- 匹配到格式 → 正常解析，返回标准化的月薪范围
- 匹配不到 → 记录警告日志，**不排除该职位**（保守策略，宁可多投不漏投）
- 面议 → 在筛选时可配置是否包含面议岗位

```python
# src/search/filters.py
class SalaryParser:
    """解析 Boss直聘薪资文本为标准化月薪范围。"""

    # 解析优先级：年薪 > 月薪 > 日薪 > 时薪 > 面议
    # 匹配失败 → 返回 None，不排除该职位
```

### 6.3 验证码处理

**决策：检测 → 提示音 → 控制台打印 → 等待 Enter。**

交互流程：

```
[机器人运行中...]
[检测到验证码弹窗]

🔔 ============================
🔔  检测到验证码！请在浏览器中手动完成验证。
🔔  完成后回到终端按 Enter 继续。
🔔 ============================

等待中...█  ← 光标在这里等你按 Enter

[用户在浏览器中手动完成验证码]
[用户回到终端按 Enter]
[机器人继续运行]
```

**实现细节：**
- 每次页面操作后检测验证码弹窗（检查特定 DOM 元素是否存在）
- 检测到后：播放系统提示音（跨平台兼容）
- 控制台用 `rich` 库打印醒目提示框
- `input()` 阻塞等待 Enter
- 记录验证码触发次数到日志，用于分析触发频率
- **验证码选择器是占位符**，实际选择器需要在 `selectors.yaml` 中配置，首次运行时手动确认

```python
# src/utils/captcha.py
import asyncio
import sys

async def check_captcha(page: Page, selector: str) -> bool:
    """检测页面是否出现验证码弹窗。

    Args:
        page: Playwright 页面对象
        selector: 验证码容器的 CSS 选择器，从 selectors.yaml 读取

    Returns:
        True 表示检测到验证码，需要人工处理
    """
    captcha = page.locator(selector)
    if await captcha.count() > 0:
        await _play_alert_sound()
        _print_captcha_warning()
        input("按 Enter 继续...")
        return True
    return False

async def _play_alert_sound() -> None:
    """播放提示音。使用 asyncio.to_thread 避免阻塞事件循环。"""
    if sys.platform == "win32":
        import winsound
        await asyncio.to_thread(winsound.Beep, 1000, 500)
    else:
        # macOS / Linux
        print("\a", end="", flush=True)
```

### 6.4 搜索条件粒度

**决策：支持 Boss 直聘的主要筛选项。**

`config.yaml` 搜索条件完整设计：

```yaml
search:
  # 基础条件（必填）
  keywords:
    - "Python开发"
    - "后端开发"
  cities:
    - "北京"
    - "上海"

  # 薪资范围
  salary_min: 15000
  salary_max: 30000
  include_salary_negotiable: true   # 是否包含"面议"岗位

  # 经验要求（可选）
  experience: "3-5年"               # 不限 / 应届 / 1-3年 / 3-5年 / 5-10年 / 10年以上

  # 学历要求（可选）
  education: "本科"                 # 不限 / 大专 / 本科 / 硕士 / 博士

  # 岗位类型（可选）
  job_type: "全职"                  # 全职 / 兼职 / 实习

  # 公司规模（可选）
  company_size_min: 100             # 最少人数
  company_size_max: null            # 最多人数（null = 不限）

  # 公司融资阶段（可选）
  funding_stages:                   # 不需要则注释掉
    - "已上市"
    - "D轮及以上"
    - "不需要融资"

  # 排除条件
  exclude_keywords:
    - "外包"
    - "驻场"
  exclude_companies:
    - "某外包公司"
```

**注意：** 以上筛选条件中，部分可以通过 URL 参数直接传给 Boss 直聘搜索接口，部分需要在结果页面中二次过滤。`filters.py` 需要同时处理两种情况。

浏览器配置段：

```yaml
browser:
  headless: false              # 是否无头模式（见 6.1.1）
  slow_mo: 100                 # 操作间隔（毫秒），调试时加大此值
  viewport_width: 1920
  viewport_height: 1080
  user_data_dir: "data/browser_context"  # 浏览器持久化数据目录
```

### 6.5 招呼语模板

**决策：支持多模板随机选择 + 变量替换。**

**模板变量：**

| 变量 | 说明 | 示例 |
|------|------|------|
| `{position}` | 岗位名称 | Python开发工程师 |
| `{company}` | 公司名称 | 某某科技有限公司 |
| `{boss_name}` | Boss 称呼 | 王经理 |
| `{my_name}` | 我的名字（配置中填写） | 张三 |
| `{experience}` | 我的工作年限 | 5年 |

**配置示例：**

```yaml
apply:
  my_name: "张三"
  experience: "5年"

  greeting_templates:
    - "您好，我对贵司的{position}岗位很感兴趣，我有{experience}相关经验，希望能有机会进一步了解。"
    - "您好{boss_name}，看到贵司在招{position}，我有相关经验，期待与您交流。"
    - "您好，我对{position}岗位非常感兴趣，期待您的回复。"
    - "您好，我是{my_name}，{experience}经验，对贵司{position}岗位很感兴趣，方便聊聊吗？"
```

**实现要点：**
- 每次投递从模板列表中**随机选一个**
- 用 `collections.defaultdict` 包装变量，缺失时自动填默认值，避免 `KeyError`
- 变量缺失时（如 boss 名字获取不到）用默认值替换，不报错
- 模板总长度不超过 Boss 直聘的字数限制（约 200 字）

```python
from collections import defaultdict

def render_greeting(template: str, variables: dict[str, str]) -> str:
    """渲染招呼语模板，变量缺失时用空字符串替代。"""
    safe_vars = defaultdict(lambda: "", variables)
    return template.format_map(safe_vars)
```

### 6.6 投递后状态跟踪

**决策：Phase 1 只记录"已投递"，后续版本再追踪状态。**

| 阶段 | 记录内容 |
|------|----------|
| **当前版本** | 职位ID、公司、岗位、薪资、投递时间、招呼语内容 |
| **后续版本** | 增加状态跟踪：已读、已回复、约面试（需要轮询检查聊天记录） |

**理由：**
- 状态跟踪需要频繁访问聊天页面，增加被检测风险
- 首要目标是"能跑起来"，状态跟踪是锦上添花
- 数据库设计时预留 `status` 字段，方便后续扩展

```sql
CREATE TABLE applied_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT UNIQUE NOT NULL,
    company TEXT NOT NULL,
    position TEXT NOT NULL,
    salary TEXT,
    greeting TEXT,
    status TEXT DEFAULT 'applied',  -- applied / viewed / replied / interview
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 6.7 目标平台

**决策：仅针对 Boss 直聘 Web 版（www.zhipin.com）。**

| 平台 | 支持情况 |
|------|----------|
| Web 版（www.zhipin.com） | ✅ 主要目标 |
| App 端 | ❌ 不涉及 |
| 小程序 | ❌ 不涉及 |

**理由：**
- Web 版可以通过 Playwright 直接操控浏览器，技术最成熟
- App 端需要模拟器 + Appium，复杂度高且效果差
- Web 版功能完整，和 App 端数据互通

### 6.8 开始实施的决策

**建议：按 Phase 1 → 2 → 3 → 4 → 5 顺序开发，每阶段完成并验证后再进入下一阶段。**

每个阶段的验证方式：

| 阶段 | 验证方式 |
|------|----------|
| Phase 1 | 运行程序 → 浏览器打开 → 扫码登录成功 → 关闭重启 → 仍然登录状态 |
| Phase 2 | 运行程序 → 自动搜索 → 终端打印符合条件的职位列表 |
| Phase 3 | 运行程序 → 自动投递 → Boss 直聘聊天窗口出现已发送的招呼语 |
| Phase 4 | 运行程序 → 投递完成后查看 SQLite 数据库 → 记录正确 |
| Phase 5 | Ctrl+C 中断 → 重新运行 → 状态正确恢复 |

---

## 七、实施阶段

| 阶段 | 内容 | 交付物 | 预计工时 |
|------|------|--------|----------|
| **Phase 1** | 基础框架（配置、浏览器、登录、日志） | 能启动浏览器并扫码登录 | 1-2 天 |
| **Phase 2** | 搜索与筛选（搜索、薪资解析、过滤） | 能自动搜索并输出符合条件的职位 | 1-2 天 |
| **Phase 3** | 自动投递（招呼语、投递流程、验证码） | 能自动投递并发送招呼语 | 2-3 天 |
| **Phase 4** | 数据持久化（SQLite、导出、统计） | 完整可运行的机器人 | 1 天 |
| **Phase 5** | 打磨（优雅退出、热加载、选择器维护） | 生产可用 | 1 天 |

**总计：约 6-9 天**

---

## 八、依赖清单

依赖已统一定义在 `pyproject.toml` 中（见第四章 4.2 节）。

```bash
# 安装运行依赖
pip install .

# 安装开发依赖（含测试、Lint、类型检查）
pip install .[dev]
```

---

## 九、使用方式

```bash
# 1. 安装依赖
pip install .
playwright install chromium

# 2. 编辑配置
cp config/config.example.yaml config/config.yaml
# 修改搜索条件、投递策略等

# 3. 运行
python run.py

# 首次运行会打开浏览器，手动扫码登录
# 之后自动搜索、筛选、投递
# 遇到验证码会暂停，手动完成后按回车继续
```
