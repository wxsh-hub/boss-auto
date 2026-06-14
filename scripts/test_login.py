"""测试登录流程 - 验证完整扫码流程。"""

import asyncio
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


async def test() -> None:
    from src.config import load_config, load_selectors
    from src.browser.manager import BrowserManager

    config = load_config()
    selectors = load_selectors()
    login_sel = selectors.get("login", {})

    browser = BrowserManager(config.browser)
    page = await browser.launch()

    print("Navigating...", flush=True)
    await page.goto("https://www.zhipin.com", wait_until="commit", timeout=30000)

    for i in range(20):
        await asyncio.sleep(0.5)
        url = page.url
        if url != "about:blank" and "zhipin" in url.lower():
            print(f"Page loaded: {url}", flush=True)
            break

    # Immediately check login
    login_btn = page.locator(".header-login-btn")
    if await login_btn.count() > 0 and await login_btn.first.is_visible():
        print("Clicking login button...", flush=True)
        await login_btn.first.click()
        await asyncio.sleep(3)

        # Check sign-scan container (the whole scan-login panel)
        sign_scan = page.locator(".sign-scan")
        ss_count = await sign_scan.count()
        print(f".sign-scan count: {ss_count}", flush=True)
        if ss_count > 0:
            ss_visible = await sign_scan.first.is_visible()
            print(f".sign-scan visible: {ss_visible}", flush=True)

        # Check .qrcode-box (the container, not img)
        qr_box = page.locator(".qrcode-box")
        qb_count = await qr_box.count()
        print(f".qrcode-box count: {qb_count}", flush=True)
        if qb_count > 0:
            qb_visible = await qr_box.first.is_visible()
            print(f".qrcode-box visible: {qb_visible}", flush=True)

        # Check .qrcodeimg-box
        qr_img_box = page.locator(".qrcodeimg-box")
        qib_count = await qr_img_box.count()
        print(f".qrcodeimg-box count: {qib_count}", flush=True)
        for i in range(min(qib_count, 3)):
            el = qr_img_box.nth(i)
            visible = await el.is_visible()
            w = await el.evaluate("el => el.offsetWidth")
            h = await el.evaluate("el => el.offsetHeight")
            cls = await el.evaluate("el => el.className")
            print(f"  [{i}] visible={visible} size={w}x{h} class='{cls}'", flush=True)

        # Wait for user to scan QR code
        print("\n=== 请用 Boss直聘 App 扫描二维码登录 ===", flush=True)
        print("等待中（最多 120 秒）...", flush=True)

        for i in range(120):
            await asyncio.sleep(1)
            # Check if login succeeded
            nav = page.locator(".user-nav")
            if await nav.count() > 0:
                text = await nav.first.inner_text()
                if "登录" not in text:
                    print(f"\n登录成功！用户导航: {text[:50]}", flush=True)
                    break
            if i % 10 == 0:
                print(f"  [{i}s] 仍在等待扫码...", flush=True)
        else:
            print("\n扫码超时", flush=True)

    await browser.close()


if __name__ == "__main__":
    asyncio.run(test())
