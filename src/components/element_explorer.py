import asyncio
import json

DISCOVER_INTERACTIVE_JS = """() => {
    const isVisible = (el) => {
        const style = window.getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
            return false;
        }
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };

    const selector =
        'a[href], button, input:not([type="hidden"]), select, textarea, summary, ' +
        '[role="button"], [role="tab"], [role="menuitem"], [role="switch"], ' +
        '[tabindex]:not([tabindex="-1"]), details > summary';

    const seen = new Set();
    const results = [];

    document.body.querySelectorAll(selector).forEach((el) => {
        if (!isVisible(el)) return;
        const exportId = el.getAttribute('data-export-id');
        if (!exportId || seen.has(exportId)) return;
        seen.add(exportId);

        const text = (el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || '')
            .trim()
            .slice(0, 80);
        results.push({
            selector: `[data-export-id="${exportId}"]`,
            tag: el.tagName.toLowerCase(),
            text,
        });
    });

    return JSON.stringify(results);
}"""

CLICK_BY_SELECTOR_JS = """(selector) => {
    const el = document.querySelector(selector);
    if (!el) return 'missing';
    el.scrollIntoView({ block: 'center', inline: 'center' });
    el.click();
    return 'clicked';
}"""

GET_LOCATION_JS = """() => window.location.href"""


async def discover_interactive_elements(page) -> list[dict]:
    """发现当前页面中可见的可交互元素（按钮、链接、tab 等）。"""
    raw = await page.evaluate(DISCOVER_INTERACTIVE_JS)
    return json.loads(raw) if raw else []


async def click_element(page, selector: str) -> bool:
    """模拟点击指定选择器的元素。"""
    result = await page.evaluate(CLICK_BY_SELECTOR_JS, selector)
    return result == 'clicked'


async def wait_for_settle(page, delay: float = 0.6):
    """等待页面渲染/动画稳定。"""
    await asyncio.sleep(delay)


async def get_current_url(page) -> str:
    """获取当前页面 URL。"""
    return await page.evaluate(GET_LOCATION_JS)