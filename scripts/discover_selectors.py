"""探查 Boss直聘页面实际选择器。"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


async def main() -> None:
    """探查页面选择器。"""
    Path("data/logs").mkdir(parents=True, exist_ok=True)

    pw = await async_playwright().start()
    browser = await pw.chromium.launch(
        headless=False,
        args=["--disable-blink-features=AutomationControlled"],
    )
    context = await browser.new_context(
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        viewport={"width": 1920, "height": 1080},
    )
    page = await context.new_page()
    await page.add_init_script("Object.defineProperty(navigator, 'webdriver', { get: () => false });")

    # 注入一个脚本，在页面加载时立即捕获 HTML
    await page.add_init_script("""
        window.__captured_html = '';
        window.__capture_time = 0;
        const observer = new MutationObserver(() => {
            if (document.body && document.body.innerHTML.length > 100) {
                window.__captured_html = document.documentElement.outerHTML;
                window.__capture_time = Date.now();
            }
        });
        observer.observe(document.documentElement, { childList: true, subtree: true });
    """)

    print("=== 访问 Boss直聘 ===")
    await page.goto("https://www.zhipin.com", wait_until="commit", timeout=30000)

    # 等待重定向完成
    for i in range(20):
        await asyncio.sleep(0.5)
        url = page.url
        if "shantou" in url or "beijing" in url or "shanghai" in url:
            print(f"重定向完成: {url}")
            break

    # 立即截图
    await page.screenshot(path="data/logs/boss_homepage.png", full_page=True)
    print("截图已保存")

    # 获取捕获的 HTML
    captured = await page.evaluate("window.__captured_html")
    capture_time = await page.evaluate("window.__capture_time")
    print(f"捕获的 HTML 长度: {len(captured)}")
    print(f"捕获时间: {capture_time}")

    if captured:
        # 保存 HTML
        Path("data/logs/boss_html.html").write_text(captured, encoding="utf-8")
        print("HTML 已保存到 data/logs/boss_html.html")

        # 从 HTML 中提取关键信息
        import re

        # 查找 class 中包含 qrcode 的元素
        qr_classes = re.findall(r'class="[^"]*qr[^"]*"', captured)
        print(f"\n二维码相关 class: {qr_classes[:10]}")

        # 查找 class 中包含 login 的元素
        login_classes = re.findall(r'class="[^"]*login[^"]*"', captured)
        print(f"登录相关 class: {login_classes[:10]}")

        # 查找 class 中包含 sign 的元素
        sign_classes = re.findall(r'class="[^"]*sign[^"]*"', captured)
        print(f"签名/登录表单 class: {sign_classes[:10]}")

        # 查找 class 中包含 scan 的元素
        scan_classes = re.findall(r'class="[^"]*scan[^"]*"', captured)
        print(f"扫码相关 class: {scan_classes[:10]}")

        # 查找 class 中包含 dialog 的元素
        dialog_classes = re.findall(r'class="[^"]*dialog[^"]*"', captured)
        print(f"弹窗相关 class: {dialog_classes[:10]}")

        # 查找 input 元素
        inputs = re.findall(r'<input[^>]*>', captured)
        print(f"\n输入框: {inputs[:10]}")

        # 查找 button 元素
        buttons = re.findall(r'<button[^>]*>.*?</button>', captured, re.DOTALL)
        print(f"按钮: {[b[:80] for b in buttons[:10]]}")

    # 获取当前页面的 HTML
    current_html = await page.content()
    print(f"\n当前页面 HTML 长度: {len(current_html)}")
    if len(current_html) > 100:
        Path("data/logs/boss_current.html").write_text(current_html, encoding="utf-8")
        print("当前 HTML 已保存到 data/logs/boss_current.html")

    print("\n完成！浏览器将保持打开 30 秒供观察...")
    await asyncio.sleep(30)

    await context.close()
    await browser.close()
    await pw.stop()


if __name__ == "__main__":
    asyncio.run(main())
