"""
Diagnostic script — dumps the raw HTML from Bayt & GulfTalent
so we can identify the correct CSS selectors.
"""
import asyncio
import sys
import os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from playwright.async_api import async_playwright

URLS = {
    "bayt": "https://www.bayt.com/en/international/jobs/?query=PMO+Director&filters%5Bjb_location_continent_iso%5D%5B%5D=ME",
    "gulftalent": "https://www.gulftalent.com/jobs/search?query=PMO+Director",
}

async def dump(name: str, url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
            locale="en-US"
        )
        page = await ctx.new_page()
        print(f"\n[{name.upper()}] Loading {url} ...")
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # Save full HTML
        html = await page.content()
        out = f"debug_{name}.html"
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[{name.upper()}] Saved {len(html)} bytes -> {out}")

        # Print first 30 tag names that contain text resembling a job title
        els = await page.query_selector_all("h1, h2, h3, h4, a[href*='job'], li[class*='job'], article, [class*='job-']")
        print(f"[{name.upper()}] Found {len(els)} potential job elements. Showing first 10:")
        for el in els[:10]:
            tag = await el.evaluate("e => e.tagName")
            cls = await el.evaluate("e => e.className")
            txt = (await el.inner_text()).strip()[:80]
            print(f"  <{tag} class='{cls}'> {txt!r}")

        await browser.close()

async def main():
    for name, url in URLS.items():
        await dump(name, url)

asyncio.run(main())
